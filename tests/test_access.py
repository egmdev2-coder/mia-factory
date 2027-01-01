import json
from contextlib import closing
from http.client import HTTPConnection
from pathlib import Path
import tempfile
from threading import Thread
import unittest
from unittest.mock import patch

from mia import access, config, factory, web

HOST = "demo-node.ngrok-free.dev"
PROOF = "a" * 64
EMAIL = "tester@example.com"


class AccessTests(unittest.TestCase):
    def setUp(self):
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        home = Path(tmp)
        self.enterContext(patch.object(config, "HOME", home))
        self.enterContext(patch.object(factory, "HOME", home))
        self.enterContext(patch.object(Path, "home", return_value=home))
        config.init("mia", "minimal")
        self.root = access.folder()
        self.root.mkdir(mode=0o700)

    def test_policies(self):
        rules = access.policy(EMAIL, PROOF)["on_http_request"]
        self.assertEqual(rules[0]["actions"][0]["config"], {"provider": "google"})
        self.assertEqual(rules[1]["actions"][0]["type"], "deny")
        self.assertIn("!= 'tester@example.com'", rules[1]["expressions"][0])
        self.assertIn("== 'tester@example.com'", rules[2]["expressions"][0])
        self.assertEqual([a["type"] for a in rules[2]["actions"]], ["remove-headers", "add-headers"])
        for email in ("", "user@example.com' || true", "a@b.c\n"):
            self.assertRaises(ValueError, access.policy, email, PROOF)
        for host in ("bad.net", "x.ngrok-free.dev/path", "x.ngrok-free.app.example.org"):
            self.assertFalse(access.DOMAIN.fullmatch(host))

    def test_remote_and_local(self):
        with web.server(0) as srv:
            thread = Thread(target=srv.serve_forever, daemon=True)
            thread.start()
            try:
                def request(path="/", method="GET", **headers):
                    with closing(HTTPConnection("127.0.0.1", srv.server_port)) as conn:
                        conn.request(method, path, headers=headers)
                        r = conn.getresponse()
                        return r.status, r.read().decode()
                headers = {"Host":HOST, access.HEADER:PROOF}
                self.assertEqual(request(**headers)[0], 403)
                enabled = self.root / "enabled.json"
                access.write(enabled, json.dumps(dict(host=HOST, proof=PROOF)).encode())
                self.assertEqual(enabled.stat().st_mode & 0o777, 0o600)
                self.assertEqual(request("/state", Host=HOST)[0], 403)
                self.assertEqual(request("/state", **{"X-Forwarded-For":"example"})[0], 403)
                self.assertEqual(request("/state", **headers)[0], 200)
                code, html = request(**headers)
                self.assertEqual(code, 200)
                self.assertNotIn(PROOF, html)
                headers["X-MIA"] = html.split("'X-MIA':'")[1].split("'")[0]
                self.assertEqual(request("/pause","POST", Origin="https://other.invalid", **headers)[0],403)
                self.assertEqual(request("/pause","POST", Origin="https://"+HOST, **headers)[0],200)
                self.assertTrue(json.loads(request("/state")[1])["paused"])
                enabled.unlink()
                self.assertEqual(request("/state", **headers)[0],403)
                self.assertEqual(request("/state")[0],200)
            finally:
                srv.shutdown()
                thread.join()

    def test_anonymous_probe(self):
        with patch.object(access.http.client, "HTTPSConnection") as factory:
            r = factory.return_value.getresponse.return_value
            r.status = 200
            r.getheader.return_value = "https://accounts.google.com/"
            self.assertFalse(access.probe(HOST))
            r.status = 302
            self.assertTrue(access.probe(HOST))
            r.getheader.return_value = "https://accounts.google.com.elsewhere.test/"
            self.assertFalse(access.probe(HOST))

    def test_onboard_rejects_auto(self):
        with patch("mia.console.prompt_ready"), patch.object(access.health, "gui", return_value=True), \
                patch.object(access.health, "dashboard_mode", return_value="auto"), \
                patch("mia.bootstrap.setup") as setup:
            self.assertRaises(ValueError, access.onboard)
            setup.assert_not_called()

    def test_onboard_requires_explicit_activation(self):
        with patch("mia.console.prompt_ready"), patch.object(access.health, "gui", return_value=True), \
                patch.object(access.health, "dashboard_mode", return_value="monitor"), \
                patch.object(access.health, "capture", return_value="loaded"), \
                patch.object(access.shutil, "which", return_value="/opt/bin/ngrok"), \
                patch.object(access.subprocess, "run") as run, patch.object(access, "access") as command, \
                patch("mia.console.ask", side_effect=["INSTALLA", "annulla"]), \
                patch.object(access, "configure", return_value="saved"), \
                patch("mia.bootstrap.setup", return_value={"source":"test", "bin":"/bin/mia"}):
            self.assertEqual(access.onboard(), "saved")
            run.assert_called_once_with(["/bin/mia", "service", "monitor"], check=True)
            command.assert_not_called()

    def test_service_lifecycle(self):
        access.write(self.root / "agent.yml", b"private-token")
        access.write(self.root / "settings.json", json.dumps(dict(host=HOST, email=EMAIL)).encode())
        def simulate(*args):
            return None if "print" in args else "OK"
        with patch.object(access.platform, "system", return_value="Darwin"), \
                patch.object(access.os, "getuid", return_value=501), \
                patch.object(access.health, "gui", return_value=True), \
                patch.object(access.shutil, "which", return_value="/opt/bin/ngrok"), \
                patch.object(access.health, "capture", side_effect=simulate), \
                patch.object(access.health, "dashboard_mode", return_value="monitor"), \
                patch.object(access.subprocess, "run") as run, patch.object(access.time, "sleep"), \
                patch.object(access, "probe", return_value=False) as probe:
            self.assertRaises(RuntimeError, access.access, "start")
            self.assertIsNone(access.gateway())
            probe.return_value = True
            access.access("start")
            self.assertEqual(access.gateway()["host"], HOST)
            plist = Path.home() / "Library/LaunchAgents/local.mia.ngrok.plist"
            self.assertNotIn("private-token", plist.read_text() + str(run.call_args_list))
            self.assertIn("--inspect=false", plist.read_text())
            self.assertRaises(ValueError, access.access, "start")
            access.access("stop")
            self.assertFalse(plist.exists())
            self.assertIsNone(access.gateway())
