import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from mia import config, factory, org


def item(name):
    return dict(full_name="Sample/" + name, archived=name == "old", fork=name == "fork")


class Organization(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        home = Path(folder.name)
        self.enterContext(patch.object(config, "HOME", home))
        config.init("mia", "minimal")
        self.db = factory.database(home / "test.sqlite")
        self.addCleanup(self.db.close)
        self.c = config.read()
        self.c["organizations"] = {"sample": dict(client="Iv1.test", installation=55)}
        self.items = [item(".github"), item("fork"), item("old")]
        self.install = dict(id=55, account=dict(login="Sample", type="Organization"),
                            repository_selection="all", permissions={**org.READ, "metadata": "read"})
        self.request = self.enterContext(patch.object(org, "request", side_effect=self.api))
        self.jwt = self.enterContext(patch.object(org, "jwt", return_value="APP_SECRET"))

    def api(self, token, path, body=None):
        if path == "orgs/sample/installation":
            self.assertEqual(token, "APP_SECRET")
            return self.install
        if path == "app/installations/55/access_tokens":
            self.assertEqual(body, {"permissions": org.READ})
            return dict(token="SESSION_SECRET", permissions=org.READ)
        self.assertEqual(token, "SESSION_SECRET")
        self.assertIsNone(body)
        if path.startswith("installation/repositories?"):
            n = (int(path.split("page=")[-1]) - 1) * 100
            return dict(total_count=len(self.items), repositories=self.items[n:n+100])
        if "actions/runs" in path:
            return dict(workflow_runs=[])
        self.assertIn("/issues?", path)
        return [dict(number=9, title="Example", updated_at="ts",
                     labels=[dict(name="mia:ready"), dict(name="mia:qa")]),
                dict(number=10, pull_request={})]

    def test_inventory_pages_and_scope(self):
        self.items.extend(item(str(i)) for i in range(101))
        self.assertEqual(len(org.inventory("sample", "SESSION_SECRET")), 104)
        self.items.append(item("fork"))
        self.assertRaises(ValueError, org.inventory, "sample", "SESSION_SECRET")
        self.items[-1]["full_name"] = "elsewhere/fork"
        self.assertRaises(ValueError, org.inventory, "sample", "SESSION_SECRET")
        self.assertRaises(ValueError, org.key_path, "../sample")

    def test_registration(self):
        url = org.registration("sample")
        self.assertIn("public=false", url)
        self.assertIn("webhook_active=false", url)
        self.assertIn("pull_requests=read", url)
        self.assertNotIn("write", url)

    def test_new_removed_and_never_eligible(self):
        with patch.object(factory, "dispatch") as send:
            for _ in range(2):
                factory.tick(self.db, self.c)
            state = factory.report(self.db, self.c)
            self.assertNotIn("SECRET", json.dumps(state))
            self.assertEqual(state["organizations"]["sample"]["monitored"], 3)
            self.assertTrue(state["repos"]["sample/old"]["archived"])
            self.assertTrue(state["repos"]["sample/fork"]["fork"])
            self.assertEqual(state["repos"]["sample/.github"]["issues"][0]["state"], "backlog")
            self.assertEqual(state["repos"]["sample/.github"]["pulls"], [10])
            self.items = [item("new")]
            factory.tick(self.db, self.c)
            self.assertEqual(list(factory.report(self.db, self.c)["repos"]), ["sample/new"])
            send.assert_not_called()
        self.assertRaises(ValueError, factory.dispatch, self.db, self.c, "sample/new", 9, True)

    def test_no_partial_or_elevated_install(self):
        orig = self.install
        for changes in (dict(id=56), dict(repository_selection="selected"), dict(suspended_at="today"),
                        dict(permissions={**org.READ, "contents":"read"}),
                        dict(permissions={**org.READ, "issues":"write"})):
            self.install = {**orig, **changes}
            self.assertRaises(ValueError, org.login, "sample", "Iv1.test", 55)

    def test_outage_and_partial(self):
        with patch.object(org, "scan", side_effect=[OSError(), {}, {}]):
            self.assertEqual(factory.sync(self.db, self.c), ["sample/.github"])
        self.assertEqual(org.report(self.db, self.c)[0]["sample"]["failures"], 1)
        with patch.object(org, "login", side_effect=OSError()), patch("mia.github.api") as fallback:
            self.assertEqual(factory.sync(self.db, self.c), ["sample"])
            self.assertEqual(factory.report(self.db, self.c)["repos"], {})
            fallback.assert_not_called()

    def test_missing_actions_preserves_issues(self):
        def partial(token, path, body=None):
            if "actions/runs" in path:
                raise RuntimeError("HTTP 403")
            return self.api(token, path, body)
        self.request.side_effect = partial
        self.assertEqual(len(factory.sync(self.db, self.c)), 3)
        info = factory.report(self.db, self.c)["repos"]["sample/fork"]
        self.assertIn("Actions", info["error"])
        self.assertEqual(len(info["issues"]), 1)

    def test_explicit_target_wins(self):
        self.c["targets"]["sample/old"] = {}
        with patch("mia.github.scan", return_value=dict(issues=[])):
            factory.sync(self.db, self.c)
        state = factory.report(self.db, self.c)
        self.assertEqual(state["organizations"]["sample"]["monitored"], 2)
        self.assertNotIn("monitor", state["repos"]["sample/old"])

    def test_local_connect_disconnect(self):
        with patch("mia.console.prompt_ready"), patch("mia.console.ask", side_effect=["Iv1.test", "SALVA", "SALVA"]):
            org.manage(self.db, config.read(), "connect", "Sample")
            self.assertEqual(config.read(), self.c)
            factory.sync(self.db, self.c)
            self.assertNotIn("SECRET", (config.HOME / "config.json").read_text())
            org.manage(self.db, config.read(), "disconnect", "Sample")
        self.assertFalse(config.read()["organizations"])
        self.assertFalse(self.db.execute("SELECT * FROM inventory").fetchall())

    def test_local_signing_and_private_key_mode(self):
        key = org.key_path("sample")
        key.parent.mkdir(mode=0o700)
        subprocess.run(["/usr/bin/openssl", "genrsa", "-out", str(key), "2048"],
                       check=True, capture_output=True)
        key.chmod(0o600)
        self.assertEqual(len(signer("sample", "Iv1.test").split(".")), 3)
        key.chmod(0o644)
        self.assertRaises(ValueError, signer, "sample", "Iv1.test")


signer = org.jwt
