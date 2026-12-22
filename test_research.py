from dataclasses import replace
import unittest
from desk.base import Refusal,validate
from desk.lab import prepare,drawdown,verdict,walk
from research import RULES,synthetic


class TestResearch(unittest.TestCase):
    def test_peak_to_trough(self):
        self.assertEqual(drawdown([100,110,88,112]),20)

    def test_no_lookahead(self):
        bars=synthetic()[:100]
        before=prepare(bars,RULES)
        bars[81]=replace(bars[81],h=bars[81].h*2,c=bars[81].h*1.4)
        self.assertEqual(before[:82],prepare(bars,RULES)[:82])

    def test_order(self):
        with self.assertRaises(Refusal):
            validate(synthetic()[::-1])

    def test_walk(self):
        rows=walk(synthetic(),RULES,details=False)
        self.assertEqual(len(rows),7)
        self.assertTrue(all(row["train_through"] < row["start"] for row in rows))
        rows[0]["results"]["Rebound"]["passed"]=False
        self.assertFalse(verdict(rows)["cleared"])
