import copy, json, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from check_run import check

GOOD = json.loads((ROOT / "examples/synthetic_run.json").read_text(encoding="utf-8"))

class CheckRun(unittest.TestCase):
    def fails(self, change, fragment, seen=None):
        run = copy.deepcopy(GOOD)
        change(run, run["items"][0])
        errors, _ = check(run, seen)
        self.assertTrue(any(fragment in e for e in errors), errors)

    def test_example_passes(self):
        self.assertEqual(check(GOOD), ([], []))
    def test_missing_text(self):
        self.fails(lambda r, i: i.pop("text"), "text: missing")
    def test_empty_text(self):
        self.fails(lambda r, i: i.update(text="  "), "is empty")
    def test_unknown_field(self):
        self.fails(lambda r, i: i.update(note="x"), "unknown field")
    def test_bad_pillar(self):
        self.fails(lambda r, i: i.update(pillars=["P9"]), "not an allowed value")
    def test_outside_url(self):
        self.fails(lambda r, i: i.update(url="https://example.com/a"), "url must be")
    def test_no_time_zone(self):
        self.fails(lambda r, i: i.update(posted_at="2026-11-20T10:00:00"), "time zone")
    def test_outside_window(self):
        self.fails(lambda r, i: i.update(posted_at="2026-10-01T10:00:00Z"), "outside the window")
    def test_ist_boundary(self):
        run = copy.deepcopy(GOOD)
        run["items"][0]["posted_at"] = "2026-11-14T19:00:00Z"
        self.assertEqual(check(run)[0], [])
    def test_long_window(self):
        self.fails(lambda r, i: r.update(mode="daily"), "window must cover")
    def test_duplicate_in_run(self):
        self.fails(lambda r, i: r["items"].append(copy.deepcopy(i)), "duplicate")
    def test_duplicate_across_runs(self):
        self.fails(lambda r, i: None, "duplicate", {"100001": "old.json"})
    def test_l2_needs_flag(self):
        self.fails(lambda r, i: i.update(gap_or_flag=None), "L2 needs")
    def test_plain_c1_rejected(self):
        self.fails(lambda r, i: i.update(proposed_cost="C1", proposed_layer="L1", gap_or_flag=None), "C1 is kept")
    def test_flagged_c1_kept(self):
        run = copy.deepcopy(GOOD)
        run["items"][0]["proposed_cost"] = "C1"
        self.assertEqual(check(run)[0], [])
    def test_startup_rule(self):
        self.fails(lambda r, i: i.update(startup={"name": "X", "idex_selected": False}), "iDEX")
    def test_denominator_service(self):
        self.fails(lambda r, i: i.update(denominator_only=True), "denominator_only")
    def test_capped_batch_warns(self):
        run = copy.deepcopy(GOOD)
        run["batches"][0]["capped"] = True
        self.assertTrue(check(run)[1])

if __name__ == "__main__":
    unittest.main()
