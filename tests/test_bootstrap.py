import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from mia import bootstrap, config


class BootstrapTests(unittest.TestCase):
    def test_git_origin_pinned(self):
        for url in ["https://github.com/example/project.git", "file:///tmp/project"]:
            meta = {"url": url, "vcs_info": {"vcs": "git", "commit_id": "a" * 40}}
            with patch.object(bootstrap, "distribution") as dist:
                dist.return_value.read_text.return_value = json.dumps(meta)
                self.assertEqual(bootstrap.source(), "git+" + url + "@" + "a" * 40)

    def test_reject_unsafe_origins(self):
        with patch.object(bootstrap, "distribution") as dist:
            for url in ("https://user:token@host/a", "https://host/a?token=bad", "http://host/a"):
                meta = {"url": url, "vcs_info": {"vcs": "git", "commit_id": "a" * 40}}
                dist.return_value.read_text.return_value = json.dumps(meta)
                self.assertRaises(ValueError, bootstrap.source)

    def test_preview_has_no_side_effects(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(config, "HOME", Path(tmp)), \
                patch.object(bootstrap, "source", return_value="/example"), \
                patch.object(bootstrap.subprocess, "run") as run:
            self.assertEqual(bootstrap.setup("mia", "minimal")["mode"], "preview")
            run.assert_not_called()
            self.assertFalse(list(Path(tmp).iterdir()))

    def test_existing_tools_preserved(self):
        with patch.object(bootstrap.platform, "system", return_value="Darwin"), \
                patch.object(bootstrap.platform, "machine", return_value="arm64"), \
                patch.object(bootstrap.os, "getuid", return_value=501), \
                patch.object(bootstrap.shutil, "which", return_value="/opt/example"), \
                patch.object(bootstrap.subprocess, "run") as run:
            bootstrap.install_dependencies()
            run.assert_called_once_with(["git", "--version"], check=True)

    def test_packaged_launch_agent(self):
        self.assertIn("ProgramArguments", (config.ROOT / "service.sh").read_text())
