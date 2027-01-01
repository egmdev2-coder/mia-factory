import os

import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from http.client import HTTPConnection
from pathlib import Path
from unittest.mock import patch

from mia import config, factory as f, github as gh, web

REPO = "example/app"
ITEM = dict(number=4, title="Example", state="open", labels=[{"name":"mia:ready"}, {"name":"mia:qa"}],
            assignees=[{"login":"owner"}], updated_at="ts")


class TestMIA(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)
        p = patch.object(config, "HOME", self.path)
        p.start()
        self.addCleanup(p.stop)
        config.init("mia", "data-platform")
        config.register(config.read(), REPO, "owner", ["qa", "backend"])
        self.c = config.read()
        self.t = config.target(self.c, REPO)
        self.db = f.database(self.path / "queue.sqlite")
        self.addCleanup(self.db.close)
        api = patch.object(gh, "api", side_effect=self.api)
        self.api_mock = api.start()
        self.addCleanup(api.stop)
        self.assertEqual(f.sync(self.db, self.c), [])
        proc = patch.object(f, "run", return_value={})
        self.run = proc.start()
        self.addCleanup(proc.stop)

    def api(self, path, pages=False):
        if "blocked_by" in path:
            return []
        if "/actions/runs" in path:
            return {"workflow_runs":[]}
        return [ITEM] if pages else ITEM

    def send(self):
        return f.dispatch(self.db, self.c, REPO, 4, True)

    def test_inventory(self):
        for role, (node, agent, *skills) in config.CAT["roles"].items():
            self.assertIn(node, self.c["nodes"])
            self.assertIn(agent, ("claude-code", "codex", "agy"))
            self.assertTrue(skills and all(config.CAT["skills"][s] for s in skills))
        config.init("mia", "data-platform")
        self.assertIn(REPO, config.read()["targets"])
        self.assertRaises(ValueError, config.init, "jeeg", "minimal")
        for repo in ["https://evil", "../repo", "a/b/..", "x/y;id", "--flag/x"]:
            self.assertRaises(ValueError, config.repo_id, repo)

    def test_mcp_scope(self):
        self.assertRaises(ValueError, config.mcp, self.c, "backend", ["supabase"], "claude")
        self.assertRaises(ValueError, config.mcp, self.c, "docs", ["crawl4ai"], "claude")
        self.assertIn("sse", config.mcp(self.c, "crawler", ["crawl4ai"], "claude"))
        self.assertRaises(ValueError, config.mcp, self.c, "crawler", ["crawl4ai"], "codex")

    def test_labels(self):
        self.assertEqual(gh.eligible(self.t, ITEM), "qa")
        for patch_item in (dict(assignees=[]), dict(state="closed"), dict(pull_request={}),
                           dict(labels=ITEM["labels"]+[{"name":"mia:backend"}]), dict(labels=[])):
            self.assertIsNone(gh.eligible(self.t, dict(ITEM, **patch_item)))

    def test_no_dispatch_during_preview(self):
        args = f.dispatch(self.db, self.c, REPO, 4)["plan"]
        self.assertIn("JEEG", args)
        self.assertIn("agy", args)
        self.run.assert_not_called()
        self.assertNotIn("--host", f.command(self.c, REPO, 4, "backend")[2])

    def test_offline_never_falls_back(self):
        self.run.side_effect = RuntimeError("offline")
        self.assertRaises(RuntimeError, self.send)
        self.assertEqual(self.run.call_count, 1)
        self.assertFalse(f.report(self.db, self.c)["jobs"])

    def test_dependency_changes(self):
        self.api_mock.side_effect = [ITEM, [{"state":"open"}]]
        self.assertRaises(ValueError, self.send)
        self.run.assert_not_called()

    def test_refresh_failure(self):
        self.api_mock.side_effect = RuntimeError()
        self.assertEqual(f.sync(self.db, self.c), [REPO])
        self.assertRaises(ValueError, self.send)

    def test_queue_paused(self):
        f.switch(self.db, True)
        f.tick(self.db, self.c)
        self.assertRaises(ValueError, self.send)
        self.run.assert_not_called()

    def test_requeue_handoff(self):
        self.send()
        self.assertRaises(ValueError, self.send)
        f.resolve(self.db, REPO, 4, "requeue", "proof in PR 42")
        self.assertIn("proof in PR 42", " ".join(f.dispatch(self.db, self.c, REPO, 4)["plan"]))
        self.send()
        f.resolve(self.db, REPO, 4, "done", "closed")
        self.assertRaises(ValueError, self.send)

    def test_concurrent_dispatch(self):
        def attempt(_):
            with closing(f.database(self.path / "queue.sqlite")) as db:
                try:
                    return bool(f.dispatch(db, self.c, REPO, 4, True))
                except ValueError:
                    return False
        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(sum(pool.map(attempt, range(2))), 1)
        self.assertEqual(sum(x.args[1] == "spawn" for x in self.run.call_args_list), 1)

    def test_lost_receipt(self):
        self.run.side_effect = [{}, RuntimeError("timeout")]
        self.assertRaises(RuntimeError, self.send)
        self.assertEqual(f.report(self.db, self.c)["jobs"][0]["state"], "uncertain")
        self.run.side_effect = None
        self.assertRaises(ValueError, self.send)

    def test_ci(self):
        path = ".github/workflows/test.yml"
        self.t["ci"] = {path: "a"*40}
        row = dict(event="pull_request", status="completed", conclusion="failure", run_attempt=1,
                   head_repository={"full_name":REPO}, path=path, head_sha="abc", pull_requests=[{"number":7}])
        pr = dict(state="open", head={"sha":"abc"}, base={"sha":"def"})
        for changes in (dict(event="push"), dict(run_attempt=2), dict(path=".github/workflows/deploy.yml"),
                        dict(head_repository=None), dict(conclusion="success")):
            self.api_mock.side_effect = [dict(row, **changes)]
            self.assertRaises(ValueError, gh.retry, self.c, REPO, 8, True)
        self.api_mock.side_effect = [row, pr, {"sha":"z"*40}]
        self.assertRaises(ValueError, gh.retry, self.c, REPO, 8, True)
        with patch.object(gh, "run") as call, patch.dict(os.environ, MIA_CI_TOKEN="fixture"):
            self.api_mock.side_effect = [row, pr, {"sha":"a"*40}, {"sha":"a"*40}]*2
            gh.retry(self.c, REPO, 8, False)
            call.assert_not_called()
            gh.retry(self.c, REPO, 8, True)
            self.assertTrue(call.call_args.args[-1].endswith("/rerun-failed-jobs"))

    def test_web(self):
        with patch.object(f, "HOME", self.path), web.server(0) as srv:
            thread = threading.Thread(target=srv.serve_forever, daemon=True)
            thread.start()
            try:
                def request(method, url, headers):
                    with closing(HTTPConnection("127.0.0.1", srv.server_port)) as conn:
                        conn.request(method, url, headers=headers)
                        result = conn.getresponse()
                        return result.status, result.read()
                self.assertEqual(request("GET", "/", {"Host":"bad.host"})[0], 403)
                self.assertEqual(request("GET", "/state", {})[0], 200)
                self.assertEqual(request("POST", "/pause", {})[0], 403)
                html = request("GET", "/", {})[1].decode()
                key = html.split("'X-MIA':'")[1].split("'")[0]
                headers = {"X-MIA":key, "Origin":f"http://127.0.0.1:{srv.server_port}"}
                self.assertEqual(request("POST", "/pause", headers)[0], 200)
                self.assertTrue(f.paused(self.db))
            finally:
                srv.shutdown()
                thread.join()

    def test_merge_requires_exact_sha(self):
        sha = "a"*40
        closed = dict(state="closed", state_reason="completed")
        events = [dict(event="closed", commit_id=sha)]
        pr = dict(merged_at="ts", merge_commit_sha=sha, number=17,
                  base={"repo":{"full_name":REPO}})
        self.api_mock.side_effect = [closed, events, [dict(pr, merge_commit_sha="b"*40)]]
        self.assertIsNone(gh.merged_evidence(REPO, 4))
        self.api_mock.side_effect = [closed, events, [pr]]
        self.assertIn("PR #17", gh.merged_evidence(REPO, 4))

    def test_closed_issue_does_not_mean_merged(self):
        self.send()
        self.api_mock.side_effect = [[], {"workflow_runs":[]}, {"state":"closed","state_reason":"not_planned"}]
        self.assertEqual(f.sync(self.db, self.c), [])
        self.assertEqual(f.report(self.db, self.c)["jobs"][0]["state"], "sent")

    def test_automatic_cycle(self):
        f.tick(self.db, self.c)
        f.tick(self.db, self.c)
        self.assertEqual(sum(call.args[1] == "spawn" for call in self.run.call_args_list), 1)
        self.api_mock.side_effect = [[], {"workflow_runs":[]}]
        with patch.object(gh, "merged_evidence", return_value="PR #10 merged"):
            self.assertEqual(f.sync(self.db, self.c), [])
        self.assertEqual(f.report(self.db, self.c)["jobs"][0]["state"], "done")
