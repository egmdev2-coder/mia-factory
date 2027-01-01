import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from mia import bootstrap, config, health, web
from threading import Thread

READY = {"daemon": {"state": "ready"}, "installed": True, "loaded": True}
OFF = {"daemon": {"state": "stopped"}, "installed": False, "loaded": False}


class HealthTests(unittest.TestCase):
    def test_timeout_and_retry(self):
        with patch.object(subprocess, "run", side_effect=[
                subprocess.TimeoutExpired("claude", 10),
                subprocess.CompletedProcess([], 0, "2.1.352 (Claude Code)")]) as run, \
                patch.object(health.time, "sleep"):
            self.assertEqual(health.version("claude"), "2.1.352")
            self.assertEqual(run.call_count, 2)

    def test_malformed_service_output(self):
        for raw in (None, "[]", "not-json", '{"daemon":{}}'):
            with patch.object(health, "capture", return_value=raw):
                self.assertEqual(health.ao_state(), {})

    def test_private_data_kept_out_of_report(self):
        def simulate(*args):
            if args[1:3] == ("service", "status"):
                return json.dumps(dict(READY, private="PRIVATE"))
            if args[0] == "ao":
                return "ao version 0.16.3 commit efc71b570b2d built PRIVATE"
            return "1.2.3 PRIVATE"

        with patch.object(health, "capture", side_effect=simulate), \
                patch.object(health.platform, "system", return_value="Linux"), \
                patch.object(config, "read", return_value={"node": "jeeg"}), \
                patch.object(health, "dashboard_mode") as mode:
            result = health.report()
            self.assertNotIn("PRIVATE", json.dumps(result))
            self.assertIn({"check": "ao-daemon", "ok": True, "detail": "Pronto"}, result)
            mode.assert_not_called()

    def test_ready_service_preserved_and_uncertain_refused(self):
        with patch.object(subprocess, "run") as run:
            with patch.object(health, "ao_state", return_value=READY):
                health.install_ao()
            for state in ({}, dict(READY, installed=False), dict(OFF, loaded=True)):
                with patch.object(health, "ao_state", return_value=state):
                    self.assertRaises(ValueError, health.install_ao)
            run.assert_not_called()

    def test_install_checks_result(self):
        with patch.object(subprocess, "run") as run, \
                patch.object(health, "ao_state", side_effect=[OFF, READY, OFF, OFF]):
            health.install_ao()
            run.assert_called_once_with(["ao", "service", "install"], check=True, timeout=90)
            self.assertRaises(ValueError, health.install_ao)

    def test_ssh_without_gui(self):
        with patch.object(health.platform, "system", return_value="Darwin"), \
                patch.object(health.os, "getuid", return_value=501), \
                patch.object(health, "gui", return_value=False), patch.object(subprocess, "run") as run:
            for action in ("ao-install", "monitor", "auto"):
                self.assertRaisesRegex(ValueError, "desktop", bootstrap.service, action)
            run.assert_not_called()

    def test_brew_wrong_owner_no_install(self):
        with patch.object(health.platform, "system", return_value="Darwin"), \
                patch.object(health.platform, "machine", return_value="arm64"), \
                patch.object(health.os, "getuid", return_value=501), \
                patch.object(health.shutil, "which", side_effect=lambda n: None if n=="claude" else n), \
                patch.object(health, "brew_access", return_value=False), patch.object(subprocess, "run") as run:
            self.assertRaisesRegex(ValueError, "Homebrew", bootstrap.install_dependencies)
            run.assert_called_once_with(["git", "--version"], check=True)

    def test_real_dashboard_modes(self):
        import http.client
        connection = http.client.HTTPConnection
        with tempfile.TemporaryDirectory() as tmp, patch.object(config, "HOME", Path(tmp)), \
                patch.object(web.f, "HOME", Path(tmp)):
            config.init("mia", "minimal")
            server = web.server(0)
            self.addCleanup(server.server_close)
            Thread(target=server.serve_forever, daemon=True).start()
            self.addCleanup(server.shutdown)
            with patch.object(http.client, "HTTPConnection", side_effect=lambda h,p,timeout:
                              connection(h,server.server_port,timeout=timeout)):
                for expected in ("monitor", "auto"):
                    server.auto = expected == "auto"
                    self.assertEqual(health.dashboard_mode(), expected)
