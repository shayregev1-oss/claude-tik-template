"""בדיקות ל-calc.py. הרצה: python3 -I test_calc.py (חייב לעבור לפני כל שינוי בכללים).

בדיקות הדוגמה כאן בודקות את הנוסחאות עם הקבועים שבראש calc.py.
אחרי ההקמה: הוסף למחלקה ConfirmedTrades את העסקאות הראשונות שאישרת, עם הסכומים
המדויקים מאישור הביצוע, ושנה את בדיקות העמלות אם עדכנת את הקבועים."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import calc


class Fees(unittest.TestCase):
    def test_us_min_fee(self):
        self.assertEqual(calc.fee_us(10), calc.US_FEE_MIN)

    def test_us_fee_per_share_above_min(self):
        qty = int(calc.US_FEE_MIN / calc.US_FEE_PER_SHARE) * 2
        self.assertAlmostEqual(calc.fee_us(qty), qty * calc.US_FEE_PER_SHARE)

    def test_il_fee(self):
        self.assertEqual(calc.fee_il(100), calc.IL_FEE_MIN)
        big = calc.IL_FEE_MIN / calc.IL_FEE_RATE * 10
        self.assertAlmostEqual(calc.fee_il(big), big * calc.IL_FEE_RATE)


class Example(unittest.TestCase):
    def test_buy_us_adds_fee_and_spread(self):
        r = calc.buy_us(10, 100.0, 3.5)
        self.assertAlmostEqual(r["total_usd"], 1000 + calc.fee_us(10))
        self.assertAlmostEqual(r["total_ils"], r["total_usd"] * (3.5 + calc.FX_SPREAD_ILS), delta=0.05)

    def test_small_trade_warning(self):
        self.assertTrue(calc.buy_us(10, 100.0, 3.3)["warning"])
        self.assertFalse(calc.buy_us(100, 100.0, 3.3)["warning"])

    def test_value_il_agorot(self):
        self.assertAlmostEqual(calc.value_il(1000, 250.0), 2500.0)


class ConfirmedTrades(unittest.TestCase):
    """כאן מוסיפים את העסקאות שאישרת, למשל:
    def test_first_buy(self):
        r = calc.buy_us(QTY, PRICE_USD, REP_RATE)
        self.assertAlmostEqual(r["total_ils"], ILS_FROM_CONFIRMATION, delta=ILS_FROM_CONFIRMATION * 0.003)
    """


class Reconcile(unittest.TestCase):
    def test_small_gap_ok(self):
        self.assertTrue(calc.reconcile(100_000 * 1.002, 100_000)["ok"])

    def test_big_gap_detected(self):
        r = calc.reconcile(103_000, 100_000)
        self.assertFalse(r["ok"])
        self.assertAlmostEqual(r["gap_ils"], 3_000)


class Tax(unittest.TestCase):
    def test_loss_offset(self):
        self.assertAlmostEqual(calc.tax_on_gains([1000, -200])["tax"], 800 * calc.CAPITAL_GAINS_TAX)
        self.assertEqual(calc.tax_on_gains([-200])["tax"], 0)


class Portfolio(unittest.TestCase):
    def test_pnl(self):
        self.assertAlmostEqual(calc.pnl(100_000, 95_000)["gain_pct"], -5.0)

    def test_weighted_line(self):
        r = calc.portfolio_return([{"cost": 100, "value": 150}, {"cost": 300, "value": 270}])
        self.assertAlmostEqual(r["gain_pct"], 5.0)

    def test_cash_check(self):
        self.assertEqual(calc.cash_check(5000, [("2027-01-05", 3000), ("2027-01-12", 3000)])["short_on"], "2027-01-12")


if __name__ == "__main__":
    unittest.main(verbosity=1)
