"""Release packaging tests use isolated fixtures, never phone data."""

import io
import json
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))
from phone_release import DOCS, build, frontend_fingerprint  # noqa: E402
from verify_phone_release import verify  # noqa: E402


class PhoneReleaseTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.root = Path(self.directory.name)
        required = [
            "backend/app/main.py",
            "backend/migrations/env.py",
            "backend/pyproject.toml",
            "backend/alembic.ini",
            "backend/requirements.lock",
            "frontend/dist-phone/index.html",
            "frontend/dist-phone/assets/index-abcd.js",
            "deploy/termux/install.sh",
            "deploy/termux/start-api.sh",
            "deploy/termux/production.env.example",
            "deploy/nginx/phonenas-phone.conf",
            "scripts/verify_phone_release.py",
        ]
        required += ["docs/" + name for name in DOCS]
        for name in required:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("connected release fixture\n")
        manifest = self.root / "frontend/dist-phone/.vite/manifest.json"
        manifest.parent.mkdir()
        manifest.write_text(
            json.dumps(
                {
                    "index.html": {
                        "isEntry": True,
                        "src": "index.html",
                        "file": "assets/index-abcd.js",
                    }
                }
            )
        )

        (manifest.parent / "source.sha256").write_text(
            frontend_fingerprint(self.root) + "\n"
        )

    def test_rejects_stale_build(self):
        (self.root / "frontend/index.html").write_text("changed input")
        with self.assertRaises(ValueError):
            self.release()

    def tearDown(self):
        self.directory.cleanup()

    def release(self, output="out"):
        return build(self.root, self.root / output, "a" * 40)

    def test_allowlist_excludes_local_secrets_databases_demo_and_tests(self):
        for name in [
            "backend/.env",
            "backend/phonenas.db",
            "backend/tests/test_fake.py",
            "frontend/src/preview/Demo.tsx",
            ".git/config",
        ]:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("never ship")
        (self.root / "frontend/dist-phone/.vite/source.sha256").write_text(
            frontend_fingerprint(self.root) + "\n"
        )
        archive = self.release()
        manifest = verify(archive)
        self.assertFalse(manifest["phoneValidated"])
        self.assertFalse(
            any(
                "preview" in n
                or "test_fake" in n
                or n.endswith(".env")
                or n.endswith(".db")
                for n in manifest["files"]
            )
        )
        self.assertTrue(archive.with_suffix(".gz.sha256").is_file())

    def test_reproducible_and_refuses_overwrite(self):
        first = self.release()
        second = self.release("other")
        self.assertEqual(first.read_bytes(), second.read_bytes())
        with self.assertRaises(FileExistsError):
            self.release()

    def test_rejects_worker_maps_preview_and_markers(self):
        for name in ["sw.js", "preview.html", "assets/index.js.map"]:
            path = self.root / "frontend/dist-phone" / name
            path.write_text("bad")
            with self.assertRaises(ValueError):
                self.release()
            path.unlink()
        (self.root / "frontend/dist-phone/assets/index-abcd.js").write_text("demo-app")
        with self.assertRaises(ValueError):
            self.release()

    def test_rejects_symlink_input(self):
        path = self.root / "backend/app/main.py"
        path.unlink()
        path.symlink_to(self.root / "backend/pyproject.toml")
        with self.assertRaises(ValueError):
            self.release()

    def test_rejects_tampering_or_extra_file_in_directory(self):
        archive = self.release()
        # Fixture extraction only after verification; never arbitrary external archives.
        verify(archive)
        with tarfile.open(archive) as tar:
            for member in tar:
                destination = self.root / "extracted" / member.name
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(tar.extractfile(member).read())
        target = next((self.root / "extracted").iterdir())
        verify(target)
        (target / "backend/app/main.py").write_text("tampered")
        with self.assertRaises(ValueError):
            verify(target)

    def test_rejects_traversal_and_duplicate_archive_members(self):
        for names in [["root/../escape"], ["root/RELEASE.json", "root/RELEASE.json"]]:
            path = self.root / "unsafe.tar.gz"
            with tarfile.open(path, "w:gz") as tar:
                for name in names:
                    member = tarfile.TarInfo(name)
                    member.size = 2
                    tar.addfile(member, io.BytesIO(b"{}"))
            with self.assertRaises(ValueError):
                verify(path)


if __name__ == "__main__":
    unittest.main()
