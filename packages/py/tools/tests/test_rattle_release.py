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
        self.compiler = {"compiler_sha256": self.compiler_sha, "toolchain_lock_sha256": self.toolchain_sha}
        self.elf = bytearray(96)
        self.elf[:6] = b"\x7fELF\x02\x01"
        struct.pack_into("<H", self.elf, 18, 62)
        self.elf = bytes(self.elf)
        self.report = {
            "schema": 1, "version": self.version, "source_sha": self.sha,
            "platform": "x86_64-v3-linux", "fresh_proofs": True, "upstream_commit": self.upstream,
            "compiler_sha256": self.compiler_sha, "toolchain_lock_sha256": self.toolchain_sha,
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

    def test_proof_report_requires_all_three_checked_targets(self):
        self.payload()
        for commands in (["bazel build --define checked=off //anbani:anbani"],
                         [*release.RATTLE_CHECKED_COMMANDS, "bazel build --output_groups=code"]):
            self.report["checked_commands"] = commands
            (self.root / self.names["rattle-proof-report"]).write_text(json.dumps(self.report))
            with self.assertRaisesRegex(release.ReleaseError, "complete checked"):
                release.create_manifest(self.context, self.root)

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
