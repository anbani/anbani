#!/usr/bin/env python3
"""Run the declared Rattle CLI capabilities against the shared fixtures."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess

from conformance import load_fixtures, run
from repo_paths import REPO_ROOT


class DomainError(ValueError):
    """The executable rejected a request according to its operation contract."""


SUITE_FIELDS = {"golden.json": "operations", "golden-rs.json": "extended_operations", "golden-art.json": "art_operations"}


def supported_operations(support: dict) -> set[str]:
    return {operation for field in SUITE_FIELDS.values() for operation in support.get(field, [])}


def validate_conversion_scope(support: dict, operations: set[str]) -> None:
    scope = support.get("conversion_scope")
    if scope is not None and (scope != "non-morse" or support.get("status") != "preview"
            or not {"core.convert", "core.interpret"} <= operations
            or operations & {"morse.encode", "morse.decode"}):
        raise ValueError("non-Morse conversion scope requires an alphabet preview without Morse operations")


def supports_vector(support: dict, vector: dict) -> bool:
    if vector["id"] not in support["operations"]:
        return False
    if support.get("conversion_scope") == "non-morse" and vector["id"] in {"core.convert", "core.interpret"}:
        # Positional and bicameral conversion are qualified before the Morse codec.
        scripts = vector["args"][1:3] if vector["id"] == "core.convert" else vector["args"][1:2]
        return "kartvelian_morse" not in scripts
    return True


def select_fixtures(support: dict, fixtures: list) -> list:
    if support.get("schema") != 1 or support.get("status") not in {"preview", "stable"}:
        raise ValueError("invalid Rattle support schema or status")
    names = {name for name, _ in fixtures}
    for name, field in SUITE_FIELDS.items():
        if field in support and name not in names:
            raise ValueError(f"Rattle support declares absent fixture suite {name}")
    selected = []
    for name, data in fixtures:
        field = SUITE_FIELDS.get(name)
        if field is None:
            raise ValueError(f"unknown Rattle fixture suite {name}")
        operations = support.get(field, [])
        if not isinstance(operations, list) or any(type(op) is not str for op in operations) or (field == "operations" and not operations):
            raise ValueError(f"invalid Rattle {field} list")
        requested = set(operations)
        if len(requested) != len(operations):
            raise ValueError("Rattle support contains duplicate operation IDs")
        available = {vector["id"] for vector in data["vectors"]}
        if not requested <= available:
            raise ValueError(f"Rattle support declares unknown operations in {name}: {sorted(requested - available)}")
        if field == "operations" and support["status"] == "stable" and requested != available:
            raise ValueError(f"stable Rattle support is missing operations: {sorted(available - requested)}")
        if field == "operations":
            validate_conversion_scope(support, requested)
            chosen = [vector for vector in data["vectors"] if supports_vector(support, vector)]
        else:
            chosen = [vector for vector in data["vectors"] if vector["id"] in requested]
        selected.append((name, {**data, "vectors": chosen}))
        if requested:
            print(f"Rattle coverage {name}: {len(chosen)}/{len(data['vectors'])} vectors, {len(requested)}/{len(available)} operations")
    return selected


def command_arguments(operation: str, args: list) -> list[str]:
    if operation == "core.convert" and len(args) == 4 and isinstance(args[3], dict):
        result = [str(arg) for arg in args[:3]]
        valid = {"verse", "sentence_caps", "apostrophe_caps"}
        for key, enabled in args[3].items():
            if key not in valid or type(enabled) is not bool:
                result.append("--invalid-option")
            else:
                result.append("--" + ("" if enabled else "no-") + key.replace("_", "-"))
        return result
    if operation == "art.render" and len(args) == 2 and all(isinstance(arg, str) for arg in args):
        font, text = args
        return [text, font]
    if operation == "art.html" and len(args) == 2:
        text, spec = args
        return [text, "--gradient=" + spec if isinstance(spec, str) else "--no-gradient"]
    if operation == "morph.decline" and len(args) == 2:
        text, options = args
        if options is None:
            return [text]
        if not isinstance(options, dict):
            return [text, "--invalid-option"]
        flags = ["--" + ("" if options[key] else "no-") + key
                 for key in ("proper", "plural", "archaic") if type(options.get(key)) is bool]
        if isinstance(options.get("stem"), str):
            flags.append("--stem=" + options["stem"])
        return [text, *flags]
    return [arg if isinstance(arg, str) else json.dumps(arg, ensure_ascii=False, separators=(",", ":")) for arg in args]


def call_cli(executable: Path, operation: str, args: list):
    arguments = command_arguments(operation, args)
    if arguments and isinstance(args[0], str):
        command = [str(executable), "call-stdin", operation, *arguments[1:]]
        stdin = arguments[0]
    else:
        command = [str(executable), "call", operation, *arguments]
        stdin = ""
    process = subprocess.run(command, input=stdin, capture_output=True,
                             encoding="utf-8", timeout=60, check=False)
    if process.returncode == 2:
        raise DomainError(process.stderr.strip() or "operation rejected")
    if process.returncode != 0:
        raise RuntimeError(f"Rattle CLI failed with status {process.returncode}: {process.stderr.strip()}")
    return json.loads(process.stdout)


def verify_capabilities(executable: Path, support: dict) -> None:
    result = subprocess.run([str(executable), "capabilities"], input="", capture_output=True,
                            encoding="utf-8", timeout=60, check=False)
    if result.returncode != 0:
        raise ValueError("Rattle CLI capabilities command failed")
    operations = json.loads(result.stdout)
    if not isinstance(operations, list) or any(type(op) is not str for op in operations):
        raise ValueError("Rattle CLI capabilities is not a list of operation IDs")
    if len(set(operations)) != len(operations) or set(operations) != supported_operations(support):
        raise ValueError("Rattle executable capabilities differ from the support manifest")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cli", type=Path, required=True)
    parser.add_argument("--support", type=Path, default=REPO_ROOT / "packages/rattle/support.json")
    parser.add_argument("--spec-dir", type=Path, default=REPO_ROOT / "common/spec")
    args = parser.parse_args()
    support = json.loads(args.support.read_text(encoding="utf-8"))
    try:
        suites = [name for name, field in SUITE_FIELDS.items() if field in support]
        fixtures = select_fixtures(support, load_fixtures(suites, args.spec_dir))
        executable = args.cli.resolve(strict=True)
        verify_capabilities(executable, support)
    except (OSError, ValueError) as error:
        parser.exit(2, f"Rattle conformance setup failed: {error}\n")
    return 0 if run("Rattle", lambda op, params: call_cli(executable, op, params), fixtures, DomainError) else 1


if __name__ == "__main__":
    raise SystemExit(main())
