"""Fixture checks for bin/agent-workflow-stats (run: python3 -I tests/workflow_stats.py)."""

import json
import runpy
import sqlite3
import tempfile
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1] / "bin/agent-workflow-stats"
M = runpy.run_path(str(TOOL))


def build(path, extra=True):
    c = sqlite3.connect(path)
    c.executescript("""
    create table orchestration_v2_projection_threads(thread_id, created_at, payload_json, updated_at);
    create table orchestration_v2_projection_subagents(subagent_id, thread_id, child_thread_id, origin, status, started_at, completed_at, updated_at);
    create table orchestration_v2_projection_provider_turns(thread_id, payload_json);
    """)
    def th(i, created, parent=None, by="agent", deleted=None, rel="subagent"):
        c.execute("insert into orchestration_v2_projection_threads values(?,?,?,?)", (i, created, json.dumps(
            {"createdBy": by, "deletedAt": deleted, "lineage": {"parentThreadId": parent, "relationshipToParent": rel if parent else None}}), created))
    def sp(n, parent, child, status, s="2026-01-01T00:00:00.000Z", e="2026-01-01T00:01:40.000Z", origin="app_owned"):
        c.execute("insert into orchestration_v2_projection_subagents values(?,?,?,?,?,?,?,?)", (n, parent, child, origin, status, s, e, e))
    def tu(t, status, i, o):
        c.execute("insert into orchestration_v2_projection_provider_turns values(?,?)", (t, json.dumps({"turnTokenUsage": {
            "usageStatus": status, "inputTokens": i, "outputTokens": o, "cachedInputTokens": 0, "reasoningTokens": 0}})))
    if not extra:
        return c, th, sp
    th("r1", "2026-01-01T00:00:00.000Z")                       # spawns 2 children, one retried, one spawns a grandchild
    th("r2", "2026-01-02T00:00:00.000Z", by="user")            # zero delegation
    th("r3", "2026-02-01T00:00:00.000Z", deleted="x")          # one failed native child
    th("a", "2026-01-01T00:00:01.000Z", "r1"); th("b", "2026-01-01T00:00:02.000Z", "r1")
    th("g", "2026-01-01T00:00:03.000Z", "a"); th("n", "2026-02-01T00:00:01.000Z", "r3")
    sp(1, "r1", "a", "failed"); sp(2, "r1", "a", "completed"); sp(3, "r1", "b", "interrupted")
    sp(4, "a", "g", "completed"); sp(5, "r3", "n", "failed", origin="provider_native")
    th("o", "2026-01-03T00:00:00.000Z", "ghost"); sp(6, "ghost", "o", "completed")   # orphan: parent unknown
    tu("a", "complete", 10, 1); tu("a", "partial", 99, 99); tu("b", "complete", 5, 2)
    c.commit(); c.close()


class StatsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        cls.db = str(Path(cls.dir.name) / "s.sqlite")
        build(cls.db)

    def test_all(self):
        r = M["run"](self.db)
        self.assertEqual(r["roots"]["total"], 3)
        self.assertEqual(r["roots"]["with_direct_children"], {"n": 2, "of": 3, "pct": 66.7})
        self.assertEqual(r["roots"]["without_direct_children"], 1)
        self.assertEqual(r["direct_children"]["distinct"], 3)
        self.assertEqual(r["direct_children"]["with_grandchildren"], {"n": 1, "of": 3, "pct": 33.3})
        self.assertEqual(r["projection_records"]["total"], 5)          # orphan's spawn excluded
        self.assertEqual(r["projection_records"]["repeated"], 1)       # a spawned twice
        self.assertEqual(r["direct_children"]["completed_of_terminal"], {"n": 1, "of": 3, "pct": 33.3})  # a ok, b interrupted, n failed
        self.assertEqual(r["unresolved_children"], 1)
        t = r["tokens_direct_children_complete_turns_only"]
        self.assertEqual((t["input"], t["output"]), (15, 3))  # partial turn excluded
        self.assertEqual(t["turns_complete"]["of"], 3)
        self.assertEqual(r["duration_seconds_direct_children"]["median"], 100.0)

    def scenario(self, fn):
        path = str(Path(self.dir.name) / f"x{fn.__name__}{self.id()}.sqlite")
        c, th, sp = build(path, extra=False)
        fn(th, sp)
        c.commit(); c.close()
        return M["run"](path)

    def test_lineage_validation(self):
        def f(th, sp):
            th("r", "2026-01-01T00:00:00.000Z")
            th("fk", "2026-01-02T00:00:00.000Z", "r", rel="fork")          # standalone fork = root
            th("ok", "2026-01-02T00:00:01.000Z", "fk"); sp(1, "fk", "ok", "completed")
            th("x", "2026-01-02T00:00:02.000Z", "mid"); sp(2, "mid", "x", "completed")   # intermediate thread missing
            th("c1", "2026-01-02T00:00:03.000Z", "c2"); th("c2", "2026-01-02T00:00:04.000Z", "c1")
            sp(3, "c2", "c1", "completed"); sp(4, "c1", "c2", "completed")              # cycle
            th("m", "2026-01-02T00:00:05.000Z", "r"); sp(5, "fk", "m", "completed")     # record parent != lineage parent
            th("gx", "2026-01-02T00:00:06.000Z", "ok"); sp(6, "ok", "gx", "completed")
            th("hx", "2026-01-02T00:00:07.000Z", "gx"); sp(7, "gx", "hx", "completed")
            th("nolink", "2026-01-02T00:00:08.000Z", "ok")                              # no record for its own link
            th("deep", "2026-01-02T00:00:09.000Z", "nolink"); sp(8, "nolink", "deep", "completed")
        r = self.scenario(f)
        self.assertEqual(r["roots"]["total"], 2)                                         # r and fk
        self.assertEqual(r["direct_children"]["distinct"], 1)                            # ok only
        self.assertEqual(r["roots"]["with_direct_children"], {"n": 1, "of": 2, "pct": 50.0})
        self.assertEqual(r["direct_children"]["with_grandchildren"], {"n": 1, "of": 1, "pct": 100.0})
        self.assertEqual((r["grandchildren"]["distinct"], r["grandchildren"]["deeper_than_grandchild"]), (1, 1))
        self.assertEqual(r["unresolved_children"], 5)                                    # x, c1, c2, m, deep

    def test_percentiles(self):
        def f(th, sp):
            th("r", "2026-01-01T00:00:00.000Z")
            for i in range(10):  # durations 10..100 s
                th(f"c{i}", "2026-01-01T00:00:01.000Z", "r")
                sp(i, "r", f"c{i}", "completed", e=f"2026-01-01T00:{(i + 1) * 10 // 60:02d}:{(i + 1) * 10 % 60:02d}.000Z")
        d = self.scenario(f)["duration_seconds_direct_children"]
        self.assertEqual((d["median"], d["p90"]), (55.0, 90.0))

    def test_empty_cohort(self):
        path = str(Path(self.dir.name) / "empty.sqlite")
        c, _, _ = build(path, extra=False)
        c.commit(); c.close()
        r = M["run"](path)
        self.assertEqual(r["schema_version"], 1)
        self.assertEqual(r["roots"]["total"], 0)
        self.assertIsNone(r["duration_seconds_direct_children"]["p90"])
        self.assertIn("roots: 0", M["render"](r))
        self.assertNotIn("None", M["render"](r))
        self.assertEqual(M["main"](["--db", path]), 0)
        self.assertEqual(M["main"](["--db", path, "--json"]), 0)
        with self.assertRaises(M["Fault"]):
            M["run"](path, M["utc"]("2026-02-01"), M["utc"]("2026-01-01"))

    def test_window(self):
        r = M["run"](self.db, M["utc"]("2026-01-01"), M["utc"]("2026-02-01"))
        self.assertEqual(r["roots"]["total"], 2)
        self.assertEqual(r["direct_children"]["distinct"], 2)
        r = M["run"](self.db, M["utc"]("2026-02-01"))
        self.assertEqual((r["roots"]["total"], r["roots"]["deleted"]), (1, 1))

    def test_faults(self):
        for bad in ("nope", "2026-13-01"):
            with self.assertRaises(M["Fault"]):
                M["utc"](bad)
        with self.assertRaises(M["Fault"]):
            M["run"]("/nonexistent.sqlite")
        empty = str(Path(self.dir.name) / "e.sqlite")
        sqlite3.connect(empty).close()
        with self.assertRaises(M["Fault"]):
            M["run"](empty)
        self.assertEqual(M["main"](["--db", "/nonexistent.sqlite"]), 2)

    def test_render_and_read_only(self):
        self.assertIn("2/3 = 66.7%", M["render"](M["run"](self.db)))
        before = Path(self.db).read_bytes()
        M["main"](["--db", self.db, "--json"])
        self.assertEqual(before, Path(self.db).read_bytes())


if __name__ == "__main__":
    unittest.main()
