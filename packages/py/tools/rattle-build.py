#!/usr/bin/env python3
"""Build, pack and exercise the GitHub-only Rattle release artifacts."""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
from urllib.parse import quote

from processes import install_signal_handlers, run as run_process
from repo_paths import REPO_ROOT
from rattle_conformance import supports_vector
import release

ROOT = REPO_ROOT
PACKAGE = ROOT / "packages/rattle"
UPSTREAM = ROOT / ".rattle-upstream/rattle"
BAZEL_JOBS = 1


def command(arguments, *, cwd, timeout=3600):
    arguments = [str(arg) for arg in arguments]
    cache = os.environ.get("RATTLE_UPSTREAM_CACHE")
    if arguments[0] == "bazel":
        # Keep the enlarged library and test proof actions from competing
        # for memory on the qualified hosted runner.
        arguments.insert(2, f"--jobs={BAZEL_JOBS}")
        if cache and cwd == PACKAGE:
            arguments.insert(2, f"--disk_cache={cache}")
    return run_process(arguments, cwd=cwd, timeout=timeout, check=True, capture_output=False)


def compiler_info():
    lock = json.loads((PACKAGE / "toolchain.lock.json").read_text(encoding="utf-8"))
    compiler = json.loads((PACKAGE / "compiler.lock.json").read_text(encoding="utf-8"))
    release.validate_rattle_compiler_lock(compiler, release.digest(PACKAGE / "toolchain.lock.json"), lock["upstream"]["commit"])
    if release.digest(UPSTREAM / "build/rattle") != compiler["compiler_sha256"]:
        raise ValueError("Rattle compiler differs from the qualified digest")
    if release.digest(PACKAGE / "toolchain.lock.json") != compiler["toolchain_lock_sha256"]:
        raise ValueError("Rattle compiler belongs to a different toolchain lock")
    if release.git(UPSTREAM.parent, "rev-parse", "HEAD") != lock["upstream"]["commit"]:
        raise ValueError("Rattle compiler source differs from the pinned revision")
    return lock, compiler


def check_proof_policy(package=PACKAGE):
    for path in package.rglob(".bazelrc"):
        for line in path.read_text(encoding="utf-8").splitlines():
            options = line.split("#", 1)[0].strip()
            if re.search(r"(?:^|\s)(?:--output_groups|--unproved|--norun_validations|--run_validations=(?:false|0))(?:[=\s]|$)", options) or re.match(r"(?:try-)?import\b", options):
                raise ValueError(f"proof bypass in Bazel configuration {path}")
    for directory in (package / "anbani", package / "cli", package / "examples"):
        for path in (*directory.rglob("BUILD.bazel"), *directory.rglob("*.bzl")):
            text = path.read_text(encoding="utf-8")
            if re.search(r"\b(?:proved\s*=\s*False|proves_on_build\s*=\s*False|unproved(?:_tests)?\s*=|axioms\s*=|cc_deps\s*=|rust_deps\s*=)", text):
                raise ValueError(f"proof bypass or foreign dependency in {path}")
        for path in directory.rglob("*.rt"):
            if re.search(r"#\s*\[\s*unproved\b|\bextern\s", path.read_text(encoding="utf-8")):
                raise ValueError(f"proof bypass or foreign declaration in {path}")
        for path in directory.rglob("*.antt"):
            if re.search(r"^\s*(?:pub\s+)?axiom\b", path.read_text(encoding="utf-8"), re.MULTILINE):
                raise ValueError(f"new axiom in {path}")


def conformance(cli, support, specs, *, cwd):
    command([sys.executable, ROOT / "packages/py/tools/rattle_conformance.py", "--cli", cli,
             "--support", support, "--spec-dir", specs], cwd=cwd, timeout=900)


def negative_proof_control():
    # Create an isolated Bazel package containing a valid contract and then
    # contradict that contract, retaining the same compiler and proof action.
    with tempfile.TemporaryDirectory(prefix="proof_control_", dir=PACKAGE) as directory:
        work = Path(directory)
        (work / "src").mkdir()
        (work / "proofs").mkdir()
        (work / "BUILD.bazel").write_text(
            'load("@rattle//bazel:rules.bzl", "rattle_library")\n'
            'rattle_library(name = "proof_control")\n', encoding="utf-8")
        (work / "proofs/Lib.antt").write_text(
            "pub from Rattle.core.specs.Lemmas.Auto use auto as default_tactic\n", encoding="utf-8")
        source = work / "src/lib.rt"
        program = ("#![targets(\"x86_64-linux\")]\n"
                   "#[total]\npub fn value() -> u32\n"
                   "    ensures { result ≡ 1 }\n"
                   "{ RET_VALUE }\n")
        target = f"//{work.name}:proof_control"
        args = ["bazel", "build", "--define", "checked=off", target]
        source.write_text(program.replace("RET_VALUE", "1"), encoding="utf-8")
        command(args, cwd=PACKAGE)
        source.write_text(program.replace("RET_VALUE", "2"), encoding="utf-8")
        result = run_process(args, cwd=PACKAGE, timeout=900, check=False, capture_output=True, text=True)
        if result.returncode == 0:
            raise ValueError("the proof gate accepted a false postcondition")
        diagnostic = result.stdout + result.stderr
        print(diagnostic)
        if not re.search(r"\b(?:proofs?|verdict|goal|theorem)\b", diagnostic, re.IGNORECASE) or "proof_control" not in diagnostic:
            raise ValueError("negative proof control failed without a recognizable proof diagnostic")


def compare_letter_sweep(actual: bytes, expected: bytes, source_sha: str):
    if len(actual.splitlines()) != 39998 or actual != expected:
        raise ValueError("Rattle letter numeral sweep differs from the exhaustive Rust reference")
    return {"pairs": 39998, "sha256": hashlib.sha256(actual).hexdigest(), "rust_source_sha": source_sha}


def letter_sweep(cli, support):
    if "numbers.letters" not in support.get("extended_operations", []):
        return None
    if sys.platform != "linux":
        raise ValueError("the Rattle/Rust conformance sweep requires the approved Linux build environment")
    reference = run_process(["cargo", "run", "--locked", "--quiet", "-p", "anbani-core",
                             "--example", "letters_conformance"], cwd=ROOT / "packages/rs",
                            timeout=1800, capture_output=True, check=True)
    executable = run_process([str(cli), "--letters-sweep"], cwd=PACKAGE,
                             timeout=900, capture_output=True, check=True)
    return compare_letter_sweep(executable.stdout, reference.stdout, release.git(ROOT, "rev-parse", "HEAD"))


def check_spell_pack(cli, package):
    lock_path = package / "spell-pack.lock.json"
    if not lock_path.is_file():
        return None
    from rattle_spell_conformance import run
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    release.validate_rattle_spell_lock(lock)
    with tempfile.TemporaryDirectory(prefix="anbani-rattle-spell-") as directory:
        pack = Path(directory)
        for name in lock["files"]:
            url = f"https://github.com/anbani/anbani/releases/download/{quote(lock['tag'], safe='')}/{quote(name, safe='')}"
            status, _, payload = release.HTTP().request("GET", url, limit=16 * 1024 * 1024)
            if status != 200:
                raise ValueError(f"pinned spell asset returned HTTP {status}: {name}")
            (pack / name).write_bytes(payload)
        return run(pack, cli, lock)


def verify_module_lock(root=ROOT, package=PACKAGE):
    lock = package / "MODULE.bazel.lock"
    relative = lock.relative_to(root).as_posix()
    if not lock.is_file() or release.git(root, "ls-files", "--", relative) != relative:
        raise ValueError("Rattle module lock is missing or uncommitted; preserve the resolved lock from this CI run")
    if release.git(root, "status", "--porcelain", "--untracked-files=no", "--", relative):
        raise ValueError("Rattle module lock changed during the checked build")


def measure_invocation(invocation, metrics):
    # Sample only compiler/prover RSS on the dedicated hosted runner. Summing RSS
    # can include shared pages more than once; it is a sampled process estimate.
    stop = threading.Event()
    peak = [0]

    def sample():
        while not stop.is_set():
            try:
                process = subprocess.run(["ps", "-eo", "comm=,rss="], capture_output=True, text=True, timeout=5, check=True)
                rss = 0
                for line in process.stdout.splitlines():
                    fields = line.strip().rsplit(None, 1)
                    if len(fields) == 2 and Path(fields[0]).name in {"rattle", "antt"} and fields[1].isdigit():
                        rss += int(fields[1])
                peak[0] = max(peak[0], rss)
            except (OSError, subprocess.SubprocessError):
                pass
            stop.wait(1)

    sampler = threading.Thread(target=sample, daemon=True)
    started = time.monotonic()
    sampler.start()
    passed = False
    try:
        command(invocation.split(), cwd=PACKAGE)
        passed = True
    finally:
        elapsed = time.monotonic() - started
        stop.set()
        sampler.join(timeout=6)
        metrics.update({"command": invocation, "seconds": round(elapsed, 3),
                        "sampled_compiler_rss_kib": peak[0], "passed": passed})


def checked_build(compiler, metrics_path=None):
    if metrics_path is None:
        for invocation in release.RATTLE_CHECKED_COMMANDS:
            command(invocation.split(), cwd=PACKAGE)
        return
    build, test = release.RATTLE_CHECKED_COMMANDS
    report = {"schema": 1, "source_sha": release.git(ROOT, "rev-parse", "HEAD"),
              "compiler_sha256": compiler["compiler_sha256"], "runner_cpu_count": os.cpu_count(),
              "runner_disk_free_bytes": shutil.disk_usage(PACKAGE).free, "bazel_jobs": BAZEL_JOBS, "measurements": {},
              "upstream_cache": bool(os.environ.get("RATTLE_UPSTREAM_CACHE")),
              "upstream_cache_restored": os.environ.get("RATTLE_UPSTREAM_CACHE_HIT") == "true"}
    meminfo = Path("/proc/meminfo")
    if meminfo.is_file():
        match = re.search(r"^MemTotal:\s+(\d+) kB$", meminfo.read_text(), re.MULTILINE)
        if match:
            report["runner_memory_kib"] = int(match.group(1))
    try:
        for label, invocation in (("cold_build", build), ("warm_build", build), ("checked_tests", test)):
            metrics = report["measurements"][label] = {}
            measure_invocation(invocation, metrics)
    finally:
        metrics_path.parent.mkdir(parents=True, exist_ok=True)
        metrics_path.write_bytes(release.json_bytes(report))


def check(metrics_path=None, *, rehearsal=None, evidence=None):
    _, compiler = compiler_info()
    check_proof_policy()
    checked_build(compiler, metrics_path)
    cli = PACKAGE / "bazel-bin/cli/anbani_rattle"
    support = json.loads((PACKAGE / "support.json").read_text(encoding="utf-8"))
    conformance(cli, PACKAGE / "support.json", ROOT / "common/spec", cwd=PACKAGE)
    sweep = letter_sweep(cli, support)
    spell_pack = check_spell_pack(cli, PACKAGE)
    negative_proof_control()
    verify_module_lock()
    if rehearsal is None:
        with tempfile.TemporaryDirectory(prefix="anbani-rattle-ci-consumer-") as directory:
            external_consumer(PACKAGE, Path(directory) / "consumer")
    else:
        rehearse_release(cli, sweep, spell_pack, rehearsal, evidence)
    return cli, sweep, spell_pack


def deterministic_archive(destination, prefix, files):
    with destination.open("wb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as compressed:
            with tarfile.open(fileobj=compressed, mode="w|") as archive:
                for relative, path in sorted(files.items()):
                    if not path.is_file() or path.is_symlink():
                        raise ValueError(f"release source is not a plain file: {path}")
                    entry = tarfile.TarInfo(f"{prefix}/{relative}")
                    entry.size = path.stat().st_size
                    entry.mode = 0o755 if path.stat().st_mode & 0o111 else 0o644
                    entry.mtime = 0
                    with path.open("rb") as stream:
                        archive.addfile(entry, stream)


def tracked_source_files():
    result = run_process(["git", "ls-files", "-z", "packages/rattle"], cwd=ROOT, check=True, capture_output=True, timeout=30)
    paths = result.stdout.split(b"\0")
    files = {}
    for raw in paths:
        if not raw:
            continue
        path = ROOT / raw.decode("utf-8")
        relative = path.relative_to(PACKAGE).as_posix()
        if not relative.startswith("qualification/"):
            files[relative] = path
    return files


def build(context, out):
    if os.environ.get("RATTLE_UPSTREAM_CACHE"):
        raise ValueError("tagged Rattle release must build without a dependency action cache")
    cli, sweep, spell_pack = check()
    package_release(context, out, cli, sweep, spell_pack)


def package_release(context, out, cli, sweep, spell_pack):
    if out.exists() and any(out.iterdir()):
        raise ValueError("Rattle release output directory must be empty")
    out.mkdir(parents=True, exist_ok=True)
    lock, compiler = compiler_info()
    support = json.loads((PACKAGE / "support.json").read_text(encoding="utf-8"))
    golden = json.loads((ROOT / "common/spec/golden.json").read_text(encoding="utf-8"))
    operations = release.validate_rattle_support(support, golden, context.version)
    extended = release.rattle_extended_coverage(
        support, lambda name: json.loads((ROOT / "common/spec" / name).read_text(encoding="utf-8")))
    if release.git(ROOT, "status", "--porcelain", "--untracked-files=no", "--", "packages/rattle"):
        raise ValueError("Rattle source changed during the release build")
    names = release.rattle_asset_names(context.version)
    prefix = f"anbani-rattle-v{context.version}"
    deterministic_archive(out / names["rattle-source"], prefix, tracked_source_files())
    with tempfile.TemporaryDirectory(prefix="anbani-rattle-bin-") as temporary:
        binary = Path(temporary) / "anbani-rattle"
        shutil.copyfile(cli, binary)
        binary.chmod(0o755)
        headers = release.run(ROOT, ["readelf", "--program-headers", str(binary)]).decode()
        dynamic = release.run(ROOT, ["readelf", "--dynamic", str(binary)]).decode()
        if "INTERP" in headers or "(NEEDED)" in dynamic:
            raise ValueError("Rattle release CLI must be self-contained")
        deterministic_archive(out / names["rattle-cli"], prefix, {
            "anbani-rattle": binary,
            "README.md": PACKAGE / "README.md", "support.json": PACKAGE / "support.json",
            "LICENSE": PACKAGE / "LICENSE", "NOTICE": PACKAGE / "NOTICE",
            "rattle-LICENSE": UPSTREAM.parent / "LICENSE", "rattle-NOTICE": UPSTREAM / "NOTICE",
        })
        report = {
            "schema": 1, "source_sha": context.source_sha, "version": context.version,
            "platform": "x86_64-v3-linux", "fresh_proofs": True, "upstream_commit": lock["upstream"]["commit"],
            "upstream_proof_cache": bool(os.environ.get("RATTLE_UPSTREAM_CACHE")), "bazel_jobs": BAZEL_JOBS,
            "compiler_sha256": compiler["compiler_sha256"], "toolchain_lock_sha256": compiler["toolchain_lock_sha256"],
            "compiler_asset_sha256": compiler["asset_sha256"], "qualification_run_id": compiler["qualification_run_id"],
            "binary_sha256": release.digest(binary), "operations": sorted(operations),
            "fixture_count": sum(supports_vector(support, vector) for vector in golden["vectors"]),
            "claims": support["proof_claims"],
            "negative_proof_control": True,
            "checked_commands": list(release.RATTLE_CHECKED_COMMANDS),
            "assumptions": {
                "anbani_axioms": [],
                "foreign_dependencies": [],
                "upstream_threat_model": (
                    "https://github.com/anthropics/rattle/blob/" + lock["upstream"]["commit"]
                    + "/rattle/docs/THREAT_MODEL.md"
                ),
            },
        }
        if "conversion_scope" in support:
            report["conversion_scope"] = support["conversion_scope"]
        if extended:
            report["extended_suites"] = extended
        if sweep is not None:
            report["letter_sweep"] = sweep
        if spell_pack is not None:
            report["spell_pack"] = spell_pack
        (out / names["rattle-proof-report"]).write_bytes(release.json_bytes(report))
    release.inspect_payloads(context, out)


def rehearse_release(cli, sweep, spell_pack, out, evidence):
    # Exercise the exact payload and consumer logic without creating a Git tag or release.
    version = json.loads((ROOT / "common/versions.json").read_text(encoding="utf-8"))["families"]["rattle"]
    tag = f"rattle-v{version}"
    if release.parse_tag(tag) != ("rattle", version):
        raise ValueError("invalid Rattle rehearsal version")
    context = release.Context(ROOT, tag, "rattle", version, release.git(ROOT, "rev-parse", "HEAD"), [])
    package_release(context, out, cli, sweep, spell_pack)
    release.create_manifest(context, out)
    consumer(context, out, evidence)
    release.validate_rattle_consumer(context, out, json.loads(evidence.read_text(encoding="utf-8")))


def extract(path, destination):
    release.archive_members(path)
    with tarfile.open(path, "r:gz") as archive:
        archive.extractall(destination, filter="data")


def external_consumer(source, destination):
    shutil.copytree(source / "examples/consumer", destination)
    module = (
        'module(name = "anbani_rattle_consumer")\n'
        'bazel_dep(name = "anbani")\n'
        'bazel_dep(name = "rattle")\n'
        f'local_path_override(module_name = "anbani", path = {json.dumps(str(source))})\n'
        f'local_path_override(module_name = "rattle", path = {json.dumps(str(UPSTREAM))})\n'
    )
    (destination / "MODULE.bazel").write_text(module, encoding="utf-8")
    command(["bazel", "build", "--define", "checked=off", ":consumer"], cwd=destination)
    command(["bazel", "run", "--define", "checked=off", ":consumer"], cwd=destination)


def consumer(context, artifacts, evidence):
    release.validate_manifest(context, artifacts)
    compiler_info()
    names = release.rattle_asset_names(context.version)
    prefix = f"anbani-rattle-v{context.version}"
    with tempfile.TemporaryDirectory(prefix="anbani-rattle-consumer-") as directory:
        work = Path(directory).resolve()
        source_dir, binary_dir = work / "source", work / "binary"
        source_dir.mkdir()
        binary_dir.mkdir()
        extract(artifacts / names["rattle-source"], source_dir)
        extract(artifacts / names["rattle-cli"], binary_dir)
        source = source_dir / prefix
        check_proof_policy(source)
        binary = binary_dir / prefix / "anbani-rattle"
        conformance(binary, source / "support.json", source / "spec", cwd=work)
        support = json.loads((source / "support.json").read_text(encoding="utf-8"))
        sweep = letter_sweep(binary, support)
        spell_pack = check_spell_pack(binary, source)
        result = run_process([str(binary), "call", "unknown-operation", "ა"], cwd=work, timeout=60, capture_output=True, check=False)
        if result.returncode != 2:
            raise ValueError("downloaded Rattle CLI did not reject an unsupported operation")
        invalid = subprocess.run([str(binary), "call-stdin", "core.classify"], input=b"\xff",
                                 cwd=work, timeout=60, capture_output=True, check=False)
        if invalid.returncode != 2:
            raise ValueError("downloaded Rattle CLI did not reject malformed UTF-8")
        external_consumer(source, work / "consumer")
    report = {"schema": 1, "source_sha": context.source_sha, "version": context.version,
              "manifest_sha256": release.digest(artifacts / release.MANIFEST),
              "binary_conformance": True, "external_source": True, "negative_input": True}
    if sweep is not None:
        report["letter_sweep"] = sweep
    if spell_pack is not None:
        report["spell_pack"] = spell_pack
    evidence.write_bytes(release.json_bytes(report))


def public_smoke(context):
    names = release.rattle_asset_names(context.version)
    with tempfile.TemporaryDirectory(prefix="anbani-rattle-public-") as directory:
        work = Path(directory).resolve()
        for name in (*names.values(), release.MANIFEST, release.CHECKSUMS):
            url = f"https://github.com/anbani/anbani/releases/download/{quote(context.tag, safe='')}/{quote(name, safe='')}"
            status, _, body = release.HTTP().request("GET", url, limit=release.MAX_DOWNLOAD)
            if status != 200:
                raise ValueError(f"public Rattle asset returned HTTP {status}: {name}")
            (work / name).write_bytes(body)
        release.validate_manifest(context, work)
        destination = work / "binary"
        destination.mkdir()
        extract(work / names["rattle-cli"], destination)
        binary = destination / f"anbani-rattle-v{context.version}" / "anbani-rattle"
        result = release.run(ROOT, [str(binary), "--version"]).decode().strip()
        if result != context.version:
            raise ValueError("public Rattle CLI version mismatch")
        classified = subprocess.run([str(binary), "call-stdin", "core.classify"], cwd=work, timeout=60,
                                    input="ანბანი", capture_output=True, check=True, encoding="utf-8")
        if json.loads(classified.stdout) != "mkhedruli":
            raise ValueError("public Rattle CLI classification mismatch")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("check", "build", "consumer", "public-smoke"))
    parser.add_argument("--tag")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--artifacts", type=Path)
    parser.add_argument("--evidence", type=Path)
    parser.add_argument("--metrics", type=Path)
    args = parser.parse_args()
    if args.command == "check":
        if (args.out is None) != (args.evidence is None):
            parser.error("--out and --evidence must be supplied together for a release rehearsal")
        check(args.metrics, rehearsal=args.out, evidence=args.evidence)
        return 0
    if not args.tag:
        parser.error("--tag is required")
    context = release.load_context(ROOT, args.tag, check_remote=False)
    if context.family != "rattle":
        parser.error("Rattle release tag required")
    if args.command == "build":
        if args.out is None:
            parser.error("--out is required")
        build(context, args.out.resolve())
    elif args.command == "consumer":
        if args.artifacts is None or args.evidence is None:
            parser.error("--artifacts and --evidence are required")
        consumer(context, args.artifacts.resolve(), args.evidence.resolve())
    else:
        public_smoke(context)
    return 0


if __name__ == "__main__":
    install_signal_handlers()
    try:
        raise SystemExit(main())
    except (OSError, ValueError, subprocess.SubprocessError, release.ReleaseError, tarfile.TarError) as error:
        print(f"Rattle build: {error}", file=sys.stderr)
        raise SystemExit(1)
