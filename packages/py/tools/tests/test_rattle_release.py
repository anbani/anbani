import hashlib
import importlib.util
import io
import json
from pathlib import Path
import struct
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
SPEC = importlib.util.spec_from_file_location("rattle_release_helpers", Path(__file__).resolve().parents[1] / "release.py")
release = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = release
SPEC.loader.exec_module(release)


class RattleReleaseTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.version = "4.0.0-alpha.1"
        self.sha = "a" * 40
        self.context = release.Context(self.root, f"rattle-v{self.version}", "rattle", self.version, self.sha, [])
        self.names = release.rattle_asset_names(self.version)
        self.prefix = f"anbani-rattle-v{self.version}/"
        self.support = {"schema": 1, "status": "preview", "platform": "x86_64-v3-linux", "operations": ["core.classify"]}
        self.support["proof_claims"] = ["Classification follows the shared character classes."]
        self.golden = {"vectors": [{"id": "core.classify"}, {"id": "toolkit.numeric_value"}]}
        self.upstream = "b" * 40
        self.compiler_sha = "c" * 64
        self.toolchain = json.dumps({"upstream": {"commit": self.upstream}}).encode()
        self.toolchain_sha = hashlib.sha256(self.toolchain).hexdigest()
        self.compiler = {"schema": 1, "compiler_sha256": self.compiler_sha, "toolchain_lock_sha256": self.toolchain_sha,
                         "upstream_commit": self.upstream, "asset_sha256": "d" * 64, "qualification_run_id": "123456789",
                         "asset_url": f"https://github.com/anbani/anbani/releases/download/rattle-toolchain-{self.toolchain_sha}/rattle-compiler-x86_64-linux.tar.gz"}
        self.elf = bytearray(96)
        self.elf[:6] = b"\x7fELF\x02\x01"
        struct.pack_into("<H", self.elf, 18, 62)
        self.elf = bytes(self.elf)
        self.report = {
            "schema": 1, "version": self.version, "source_sha": self.sha,
            "platform": "x86_64-v3-linux", "fresh_proofs": True, "upstream_proof_cache": False, "upstream_commit": self.upstream,
            "compiler_sha256": self.compiler_sha, "toolchain_lock_sha256": self.toolchain_sha,
            "compiler_asset_sha256": self.compiler["asset_sha256"], "qualification_run_id": self.compiler["qualification_run_id"],
            "binary_sha256": hashlib.sha256(self.elf).hexdigest(), "fixture_count": 1,
            "operations": ["core.classify"], "claims": self.support["proof_claims"],
            "negative_proof_control": True, "checked_commands": list(release.RATTLE_CHECKED_COMMANDS),
            "assumptions": {"anbani_axioms": [], "foreign_dependencies": [],
                            "upstream_threat_model": f"https://github.com/anthropics/rattle/blob/{self.upstream}/rattle/docs/THREAT_MODEL.md"},
        }

    def archive(self, name, files):
        with tarfile.open(self.root / name, "w:gz") as out:
            for path, body in sorted(files.items()):
                data = body.encode() if isinstance(body, str) else body
                info = tarfile.TarInfo(self.prefix + path)
                info.size = len(data)
                info.mode = 0o755 if path == "anbani-rattle" else 0o644
                out.addfile(info, io.BytesIO(data))

    def payload(self):
        common = {"README.md": "Anbani", "LICENSE": "GPL", "NOTICE": "Sources", "support.json": json.dumps(self.support)}
        source = {**common, "MODULE.bazel": f'module(name = "anbani", version = "{self.version}")',
                  ".bazelversion": "9.3.1", "MODULE.bazel.lock": "{}", "toolchain.lock.json": self.toolchain,
                  "compiler.lock.json": json.dumps(self.compiler), "anbani/BUILD.bazel": "build",
                  "anbani/src/lib.rt": "code", "anbani/specs/Lib.antt": "spec", "anbani/proofs/Lib.antt": "proof",
                  "cli/BUILD.bazel": "build", "cli/src/main.rt": "code", "spec/golden.json": json.dumps(self.golden),
                  "examples/consumer/MODULE.bazel": "module"}
        if "extended_operations" in self.support:
            source["spec/golden-rs.json"] = json.dumps({"vectors": [{"id": "numbers.letters"}, {"id": "numbers.letters"}, {"id": "numbers.words"}]})
        if "art_operations" in self.support:
            source["spec/golden-art.json"] = json.dumps({"vectors": [{"id": "art.render"}]})
        self.archive(self.names["rattle-source"], source)
        self.archive(self.names["rattle-cli"], {**common, "anbani-rattle": self.elf, "rattle-LICENSE": "Apache", "rattle-NOTICE": "Notices"})
        (self.root / self.names["rattle-proof-report"]).write_text(json.dumps(self.report))

    def test_rattle_is_a_github_only_release_family(self):
        self.assertEqual(release.parse_tag(self.context.tag), ("rattle", self.version))
        self.assertEqual({item["registry"] for item in release.family_items(self.context)}, {"github"})
        self.assertEqual({item["package"] for item in release.family_items(self.context)}, set(self.names))

    def test_complete_payload_binds_proof_and_manifest(self):
        self.payload()
        manifest = release.create_manifest(self.context, self.root)
        self.assertEqual(len(manifest["files"]), 3)
        self.assertEqual(release.validate_manifest(self.context, self.root), manifest)
        result = release.verify_artifacts(self.context, self.root)
        self.assertTrue(result["ready_to_finalize"])

    def test_rehearsal_checks_preview_payload_without_a_remote_tag(self):
        script = Path(__file__).resolve().parents[1] / "rattle-build.py"
        spec = importlib.util.spec_from_file_location("rattle_rehearsal", script)
        pipeline = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(pipeline)
        repo = self.root / "checkout"
        (repo / "common").mkdir(parents=True)
        (repo / "common/versions.json").write_text(json.dumps({"families": {"rattle": self.version}}))
        out = self.root / "artifacts"
        out.mkdir()
        evidence = self.root / "evidence.json"
        self.payload()
        for name in self.names.values():
            (self.root / name).rename(out / name)

        def consumer(context, artifacts, report):
            pipeline.release.validate_manifest(context, artifacts)
            report.write_text(json.dumps({"schema": 1, "source_sha": self.sha, "version": self.version,
                "manifest_sha256": pipeline.release.digest(artifacts / pipeline.release.MANIFEST),
                "binary_conformance": True, "external_source": True, "negative_input": True}))

        with patch.object(pipeline, "ROOT", repo), patch.object(pipeline.release, "git", return_value=self.sha) as git, \
                patch.object(pipeline, "package_release") as pack, patch.object(pipeline, "consumer", side_effect=consumer):
            pipeline.rehearse_release(self.root / "cli", None, None, out, evidence)
        git.assert_called_once_with(repo, "rev-parse", "HEAD")
        self.assertEqual(pack.call_args.args[0].source_sha, self.sha)
        self.assertEqual(release.validate_manifest(self.context, out)["source_sha"], self.sha)
        self.assertTrue(json.loads(evidence.read_text())["external_source"])

    def test_public_payload_rejects_upstream_proof_cache(self):
        self.payload()
        self.report["upstream_proof_cache"] = True
        (self.root / self.names["rattle-proof-report"]).write_text(json.dumps(self.report))
        release.create_manifest(self.context, self.root)
        self.context.api = object()
        with self.assertRaisesRegex(release.ReleaseError, "uncached upstream proof"):
            release.validate_manifest(self.context, self.root)

    def test_proof_report_cannot_claim_different_binary(self):
        self.payload()
        self.report["binary_sha256"] = "d" * 64
        (self.root / self.names["rattle-proof-report"]).write_text(json.dumps(self.report))
        with self.assertRaisesRegex(release.ReleaseError, "packaged executable"):
            release.create_manifest(self.context, self.root)

    def test_proof_report_requires_negative_control_and_matching_claims(self):
        self.payload()
        self.report["negative_proof_control"] = False
        (self.root / self.names["rattle-proof-report"]).write_text(json.dumps(self.report))
        with self.assertRaisesRegex(release.ReleaseError, "negative proof control"):
            release.create_manifest(self.context, self.root)
        self.report["negative_proof_control"] = True
        self.report["claims"] = ["An unrelated claim."]
        (self.root / self.names["rattle-proof-report"]).write_text(json.dumps(self.report))
        with self.assertRaisesRegex(release.ReleaseError, "claims differ"):
            release.create_manifest(self.context, self.root)

    def test_extended_coverage_and_sweep_are_bound_to_the_report(self):
        self.support["extended_operations"] = ["numbers.letters"]
        self.support["art_operations"] = []
        self.report["extended_suites"] = {
            "golden-rs.json": {"operations": ["numbers.letters"], "fixture_count": 2, "available_fixture_count": 3},
            "golden-art.json": {"operations": [], "fixture_count": 0, "available_fixture_count": 1},
        }
        self.report["letter_sweep"] = {"pairs": 39998, "sha256": "d" * 64, "rust_source_sha": self.sha}
        self.payload()
        release.create_manifest(self.context, self.root)
        self.assertTrue(release.validate_manifest(self.context, self.root))
        consumer = {"schema": 1, "source_sha": self.sha, "version": self.version,
                    "manifest_sha256": release.digest(self.root / release.MANIFEST),
                    "binary_conformance": True, "external_source": True, "negative_input": True,
                    "letter_sweep": dict(self.report["letter_sweep"])}
        release.validate_rattle_consumer(self.context, self.root, consumer)
        consumer["letter_sweep"]["sha256"] = "e" * 64
        with self.assertRaisesRegex(release.ReleaseError, "sweep differs"):
            release.validate_rattle_consumer(self.context, self.root, consumer)

    def test_extended_coverage_rejects_unverified_operation_or_sweep(self):
        self.support["extended_operations"] = ["numbers.letters"]
        self.report["extended_suites"] = {
            "golden-rs.json": {"operations": ["numbers.letters"], "fixture_count": 1, "available_fixture_count": 3},
        }
        self.payload()
        with self.assertRaisesRegex(release.ReleaseError, "extended coverage differs"):
            release.create_manifest(self.context, self.root)
        self.report["extended_suites"]["golden-rs.json"]["fixture_count"] = 2
        self.payload()
        with self.assertRaisesRegex(release.ReleaseError, "every value"):
            release.create_manifest(self.context, self.root)

    def test_compiler_qualification_identity_is_bound_to_release_payload(self):
        self.payload()
        self.report["qualification_run_id"] = "987654321"
        (self.root / self.names["rattle-proof-report"]).write_text(json.dumps(self.report))
        with self.assertRaisesRegex(release.ReleaseError, "compiler lock mismatch"):
            release.create_manifest(self.context, self.root)
        with self.assertRaisesRegex(release.ReleaseError, "different toolchain release"):
            release.validate_rattle_compiler_lock({**self.compiler, "asset_url": "https://github.com/anbani/anbani/releases/download/other/compiler.tar.gz"},
                                                  self.toolchain_sha, self.upstream)

    def test_proof_report_requires_all_three_checked_targets(self):
        self.payload()
        for commands in (["bazel build --define checked=off //anbani:anbani"],
                         [*release.RATTLE_CHECKED_COMMANDS, "bazel build --output_groups=code"]):
            self.report["checked_commands"] = commands
            (self.root / self.names["rattle-proof-report"]).write_text(json.dumps(self.report))
            with self.assertRaisesRegex(release.ReleaseError, "complete checked"):
                release.create_manifest(self.context, self.root)

    def test_native_build_measurements_recheck_the_same_target_warm(self):
        script = Path(__file__).resolve().parents[1] / "rattle-build.py"
        spec = importlib.util.spec_from_file_location("rattle_build_metrics", script)
        pipeline = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(pipeline)
        measured = self.root / "metrics.json"
        def measure(invocation, metrics):
            metrics.update({"command": invocation, "seconds": 1.0, "sampled_compiler_rss_kib": 1024, "passed": True})
        with patch.object(pipeline.release, "git", return_value=self.sha), patch.object(pipeline, "measure_invocation", side_effect=measure) as run:
            pipeline.checked_build(self.compiler, measured)
            self.assertEqual([call.args[0] for call in run.call_args_list],
                             [release.RATTLE_CHECKED_COMMANDS[0], release.RATTLE_CHECKED_COMMANDS[0], release.RATTLE_CHECKED_COMMANDS[1]])
        report = json.loads(measured.read_text())
        self.assertEqual(report["source_sha"], self.sha)
        self.assertEqual(report["compiler_sha256"], self.compiler_sha)
        self.assertEqual(set(report["measurements"]), {"cold_build", "warm_build", "checked_tests"})

    def test_spell_pack_evidence_is_bound_to_the_pinned_assets(self):
        lock = {"schema": 1, "repository": "Anbani/anbani", "tag": "spell-ka-licensed-aaaaaaaaaaaa",
                "files": {name: "a" * 64 for name in ("spellcheck.bin", "spellcheck.meta.json", "spellcheck.freq.txt", "SOURCES.md")},
                "states": 12, "edges": 17, "words": 8, "topological_order": "targets-smaller-than-source"}
        report = {"tag": lock["tag"], "pack_sha256": "a" * 64, "states": 12, "edges": 17,
                  "membership_cases": 520, "corruption_rejections": 2}
        release.validate_rattle_spell_evidence(report, lock)
        with self.assertRaisesRegex(release.ReleaseError, "differs from"):
            release.validate_rattle_spell_evidence({**report, "membership_cases": 519}, lock)
        with self.assertRaisesRegex(release.ReleaseError, "does not identify"):
            release.validate_rattle_spell_evidence(report, {**lock, "tag": "spell-ka-licensed-bbbbbbbbbbbb"})

    def test_checked_module_lock_must_be_committed_and_unchanged(self):
        script = Path(__file__).resolve().parents[1] / "rattle-build.py"
        spec = importlib.util.spec_from_file_location("rattle_build_lock", script)
        pipeline = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(pipeline)
        package = self.root / "packages/rattle"
        package.mkdir(parents=True)
        with self.assertRaisesRegex(ValueError, "missing or uncommitted"):
            pipeline.verify_module_lock(self.root, package)
        (package / "MODULE.bazel.lock").write_text("{}")
        with patch.object(pipeline.release, "git", return_value=""):
            with self.assertRaisesRegex(ValueError, "missing or uncommitted"):
                pipeline.verify_module_lock(self.root, package)
        with patch.object(pipeline.release, "git", side_effect=["packages/rattle/MODULE.bazel.lock", " M packages/rattle/MODULE.bazel.lock"]):
            with self.assertRaisesRegex(ValueError, "changed"):
                pipeline.verify_module_lock(self.root, package)
        with patch.object(pipeline.release, "git", side_effect=["packages/rattle/MODULE.bazel.lock", ""]):
            pipeline.verify_module_lock(self.root, package)

    def test_bazel_configuration_cannot_skip_proofs_or_validations(self):
        script = Path(__file__).resolve().parents[1] / "rattle-build.py"
        spec = importlib.util.spec_from_file_location("rattle_build_policy", script)
        policy = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(policy)
        bazelrc = self.root / ".bazelrc"
        bazelrc.write_text("build --define checked=off\n")
        policy.check_proof_policy(self.root)
        for setting in ("build --output_groups=code", "build --norun_validations",
                        "build --run_validations=false", "try-import /tmp/override.bazelrc"):
            bazelrc.write_text(setting + "\n")
            with self.assertRaisesRegex(ValueError, "proof bypass"):
                policy.check_proof_policy(self.root)

    def test_public_preview_requires_the_full_alphabet_and_morse_slice(self):
        with self.assertRaisesRegex(release.ReleaseError, "preview requires"):
            release.require_rattle_preview({"core.classify", "toolkit.numeric_value"})
        release.require_rattle_preview({"core.classify", "core.convert", "core.interpret", "toolkit.numeric_value",
                                        "morse.encode", "morse.decode"})

    def test_stable_release_requires_all_shared_operations(self):
        with self.assertRaisesRegex(release.ReleaseError, "parity mismatch"):
            release.validate_rattle_support({**self.support, "status": "stable"}, self.golden, "4.0.0")
        all_support = {**self.support, "status": "stable", "operations": ["core.classify", "toolkit.numeric_value"]}
        self.assertEqual(release.validate_rattle_support(all_support, self.golden, "4.0.0"), set(all_support["operations"]))

    def test_consumer_evidence_must_match_stored_manifest(self):
        self.payload()
        release.create_manifest(self.context, self.root)
        report = {"schema": 1, "source_sha": self.sha, "version": self.version,
                  "manifest_sha256": release.digest(self.root / release.MANIFEST),
                  "binary_conformance": True, "external_source": True, "negative_input": True}
        release.validate_rattle_consumer(self.context, self.root, report)
        with self.assertRaisesRegex(release.ReleaseError, "different stored payloads"):
            release.validate_rattle_consumer(self.context, self.root, {**report, "manifest_sha256": "e" * 64})
        with self.assertRaisesRegex(release.ReleaseError, "incomplete"):
            release.validate_rattle_consumer(self.context, self.root, {**report, "external_source": False})


if __name__ == "__main__":
    unittest.main()
