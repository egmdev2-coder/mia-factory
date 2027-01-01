from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from concurrent.futures import ThreadPoolExecutor

from mia import bootstrap, console, config, tracing


class GuidedSetup(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for ctx in (patch.object(config, "HOME", self.root),
                    patch.object(console, "prompt_ready"), redirect_stdout(StringIO())):
            self.enterContext(ctx)

    def test_index_origin(self):
        with patch.object(bootstrap, "distribution") as d:
            d.return_value.read_text.return_value = None
            d.return_value.version = "0.3.0"
            self.assertEqual(bootstrap.source(), "mia-jeeg==0.3.0")
            d.return_value.version = "0.3.0 --bad-flag"
            self.assertRaises(ValueError, bootstrap.source)

    def test_upgrade_does_not_replace_other_tools(self):
        old = self.root / "mia-factory" / "bin" / "mia"
        old.parent.mkdir(parents=True)
        old.write_text("legacy")
        entry = self.root / "mia"
        entry.symlink_to(old)
        with self.assertRaisesRegex(ValueError, "uv tool uninstall mia-factory"):
            bootstrap.check_bins(self.root, self.root)
        self.assertEqual(entry.read_text(), "legacy")
        entry.unlink()
        entry.write_text("other")
        self.assertRaises(ValueError, bootstrap.check_bins, self.root, self.root)
        self.assertEqual(entry.read_text(), "other")

    def test_preview_cancel_is_clean(self):
        with patch("builtins.input", side_effect=["", "", "2", ""]), \
                patch.object(bootstrap, "source", return_value="mia-jeeg==0.3.0"), \
                patch.object(bootstrap.subprocess, "run") as run:
            console.wizard()
            run.assert_not_called()
        self.assertEqual(list(self.root.iterdir()), [])

    def test_install_confirmation(self):
        with patch("builtins.input", side_effect=["2", "minimal", "cli", "INSTALLA"]), \
                patch.object(bootstrap, "setup", return_value=dict(source="demo", tools=[], bin="mia")) as run:
            console.wizard()
            run.assert_called_with("jeeg", "minimal", True, True)

    def test_menu_target_routes_capacity_and_cancel(self):
        config.init("mia", "minimal")
        for answers in [
            ["target", "example/app", "tester", "bad-role", "docs qa", "SALVA"],
            ["route", "qa", "mia", "my-model", "SALVA"],
            ["fleet", "0", "2", "3", "SALVA"],
            ["fleet", "8", "8", ""],
        ]:
            with patch("builtins.input", side_effect=answers):
                console.configure()
        c = config.read()
        self.assertEqual(c["targets"]["example/app"]["roles"], ["docs", "qa"])
        self.assertEqual(c["models"]["qa"], "my-model")
        self.assertEqual(c["routes"]["qa"], "mia")
        self.assertEqual(c["nodes"], {"mia":2, "jeeg":3})

    def test_worker_configuration_rejected(self):
        config.init("jeeg", "minimal")
        self.assertRaises(ValueError, console.configure)

    def test_trace_context_filter_and_redaction(self):
        err = StringIO()
        with redirect_stderr(err), self.assertRaises(RuntimeError):
            with tracing.operation("test", True):
                tracing.emit("safe", prompt="PRIVATE_TEXT", token="PRIVATE_KEY")
                with tracing.span("provider"):
                    raise RuntimeError("PRIVATE_EXCEPTION")
        with tracing.operation("unrelated"):
            tracing.emit("ok")
        items = list(tracing.tail(50, "error", None, False))
        self.assertEqual(len(items), 2)
        trace = items[0]["trace"]
        self.assertEqual(items[1]["trace"], trace)
        self.assertEqual(len(list(tracing.tail(50, "info", trace, False))), 5)
        self.assertNotIn("PRIVATE", tracing.log_path().read_text() + err.getvalue())
        self.assertEqual(tracing.log_path().stat().st_mode & 0o777, 0o600)

    def test_rotation_and_partial_records(self):
        with patch.object(tracing, "LIMIT", 200), patch.object(tracing, "KEEP", 2):
            for _ in range(6):
                with tracing.operation("sample"):
                    pass
            self.assertEqual(len(list(tracing.folder().glob("factory.jsonl*"))), 3)
            tracing.write("malformed\n")
            self.assertTrue(list(tracing.tail(5, "info", None, False)))

    def test_concurrent_traces(self):
        def task(n):
            with tracing.operation("worker", issue=n):
                tracing.emit("ready", issue=n)
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(task, range(16)))
        entries = [json.loads(s) for s in tracing.log_path().read_text().splitlines()]
        self.assertEqual(len(entries), 48)
        self.assertEqual(len({e["trace"] for e in entries}), 16)
