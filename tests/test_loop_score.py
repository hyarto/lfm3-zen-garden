import unittest

import helpers  # noqa: F401  (sets sys.path)
import loop_score


def turn(zone="sand_court", kind="rake_sand", thought="", say="", rid="shizhou"):
    return {"resident_id": rid, "zone_id": zone, "action_type": kind, "action_detail": kind,
            "thought": thought, "say": say}


class LoopScoreTests(unittest.TestCase):
    def test_stuck_scores_high_and_fresh_scores_low(self):
        stuck = [turn(thought="The raked lines are perfect") for _ in range(8)]
        fresh = [turn(zone=f"z{i}", kind=f"k{i}", thought=w) for i, w in
                 enumerate(["kettle", "moon", "pebble", "lantern", "frog", "umbrella", "ledger", "moth"])]
        for t in fresh:
            t["action_detail"] = t["thought"]
        self.assertGreater(loop_score.score_events(stuck)["loop_score"], 0.95)
        self.assertLess(loop_score.score_events(fresh)["loop_score"], 0.1)

    def test_paraphrase_counts_as_same_topic(self):
        prev = [turn(say="The ninth koi is hiding under the bridge")] * 3
        got = loop_score.turn_score(turn(say="Under that bridge hides our ninth koi"), prev)
        self.assertGreater(got["topic"], 0.7)

    def test_replies_are_not_turns_and_short_history_is_ignored(self):
        self.assertEqual(loop_score.current_loop([turn()] * 3)["score"], 0.0)
        self.assertEqual(loop_score.own_turns([turn(kind="reply"), turn()]), [turn()])


if __name__ == "__main__":
    unittest.main()
