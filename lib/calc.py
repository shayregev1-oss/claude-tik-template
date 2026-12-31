"""חישובים קבועים למערכת ההשקעות.

הקבועים למטה הם ערכי דוגמה. בהקמה Claude ממלא אותם לפי העמלות של בית ההשקעות שלך,
ואתה מאשר. אחר כך מוסיפים ל-test_calc.py את העסקאות הראשונות שאישרת. אל תחשב ידנית,
קרא לפונקציה. שינוי בכלל (עמלה, מרווח, מס) משנים כאן בלבד, ומריצים את test_calc.py.

שימוש משורת הפקודה (תמיד עם -I):
  python3 -I calc.py buy-us <qty> <price_usd> <rep_rate>        # עלות קנייה של מניה אמריקאית בשקלים
  python3 -I calc.py sell-us <qty> <price_usd> <rep_rate>       # תמורה נטו במכירה (לפני מס)
  python3 -I calc.py fee-il <amount_ils>                        # עמלת נייר ישראלי / קרן
  python3 -I calc.py pnl <cost_ils> <value_ils>                 # רווח/הפסד בשקלים ובאחוזים
  python3 -I calc.py reconcile <app_total> <broker_total>       # השוואת האפליקציה לצילום בית ההשקעות
  python3 -I calc.py tax <gain1> [gain2 ...]                    # מס רווח הון אחרי קיזוז הפסדים
"""
import json, sys

# ---- כללים: ערכי דוגמה, לעדכן בהקמה לפי בית ההשקעות שלך ----
US_FEE_PER_SHARE = 0.01      # $ למניה זרה
US_FEE_MIN = 8.0             # $ מינימום לעסקה בחו"ל
IL_FEE_RATE = 0.0009         # אחוז עמלה לנייר ישראלי (0.09%)
IL_FEE_MIN = 4.65            # ₪ מינימום לנייר ישראלי
FX_SPREAD_ILS = 0.021        # ₪ לדולר מעל השער היציג בהמרה (מרווח המרה)
CAPITAL_GAINS_TAX = 0.25     # מס רווח הון בישראל
RECONCILE_TOLERANCE = 0.005  # פער מעל 0.5% מול צילום בית ההשקעות: מפרקים ומתקנים
HIGH_COST_WARNING = 0.01     # אזהרה כשעמלה+מרווח מעל 1% מהעסקה


def r2(x):
    return round(x + 0.0, 2)


def fee_us(qty, price_usd=None):
    """עמלת קנייה/מכירה של מניה זרה בדולרים."""
    return max(US_FEE_PER_SHARE * qty, US_FEE_MIN)


def fee_il(amount_ils):
    """עמלת קנייה/מכירה של נייר ישראלי או קרן, בשקלים."""
    return max(IL_FEE_RATE * amount_ils, IL_FEE_MIN)


def fx_buy_rate(rep_rate, spread=FX_SPREAD_ILS):
    """השער בפועל כשממירים שקלים לדולרים (קנייה)."""
    return rep_rate + spread


def fx_sell_rate(rep_rate, spread=FX_SPREAD_ILS):
    """השער בפועל כשממירים דולרים לשקלים (אחרי מכירה)."""
    return rep_rate - spread


def buy_us(qty, price_usd, rep_rate):
    """עלות מלאה של קניית מניה אמריקאית, כולל עמלה ומרווח המרה."""
    gross = qty * price_usd
    fee = fee_us(qty)
    usd_total = gross + fee
    ils = usd_total * fx_buy_rate(rep_rate)
    spread_ils = usd_total * FX_SPREAD_ILS
    cost_pct = (fee * rep_rate + spread_ils) / (gross * rep_rate)
    return {"gross_usd": r2(gross), "fee_usd": r2(fee), "total_usd": r2(usd_total),
            "fx_rate": round(fx_buy_rate(rep_rate), 4), "total_ils": r2(ils),
            "fx_spread_ils": r2(spread_ils), "cost_pct": round(cost_pct * 100, 2),
            "warning": cost_pct > HIGH_COST_WARNING}


def sell_us(qty, price_usd, rep_rate):
    """תמורה נטו (לפני מס) ממכירת מניה אמריקאית, אחרי עמלה והמרה לשקלים."""
    gross = qty * price_usd
    fee = fee_us(qty)
    usd_net = gross - fee
    return {"gross_usd": r2(gross), "fee_usd": r2(fee), "net_usd": r2(usd_net),
            "fx_rate": round(fx_sell_rate(rep_rate), 4), "net_ils": r2(usd_net * fx_sell_rate(rep_rate))}


def buy_il(units, price_agorot):
    """קנייה של קרן/נייר ישראלי. המחיר באגורות, כמו בבורסה בתל אביב (למשל 105.41)."""
    gross = units * price_agorot / 100
    fee = fee_il(gross)
    return {"gross_ils": r2(gross), "fee_ils": r2(fee), "total_ils": r2(gross + fee)}


def value_us(qty, price_usd, rep_rate):
    """שווי אחזקה אמריקאית בשקלים לפי השער היציג (כמו שרוב בתי ההשקעות מציגים)."""
    return r2(qty * price_usd * rep_rate)


def value_il(units, price_agorot):
    return r2(units * price_agorot / 100)


def pnl(cost_ils, value_ils):
    gain = value_ils - cost_ils
    return {"gain_ils": r2(gain), "gain_pct": round(gain / cost_ils * 100, 2) if cost_ils else None}


def portfolio_return(positions):
    """positions: רשימת {"cost": ..., "value": ...}. תשואה משוקללת לפי עלות (קו "כל התיק")."""
    cost = sum(p["cost"] for p in positions)
    value = sum(p["value"] for p in positions)
    return pnl(cost, value) | {"cost_ils": r2(cost), "value_ils": r2(value)}


def tax_on_gains(gains, rate=CAPITAL_GAINS_TAX):
    """מס רווח הון אחרי קיזוז הפסדים באותה שנה. gains: רווח (או הפסד, שלילי) ריאלי לכל מכירה."""
    net = sum(gains)
    return {"net_gain": r2(net), "tax": r2(max(net, 0) * rate),
            "carry_forward_loss": r2(-net) if net < 0 else 0.0}


def reconcile(app_total, broker_total, tolerance=RECONCILE_TOLERANCE):
    """השוואת סכום החשבון באפליקציה מול השווי הכולל בצילום בית ההשקעות."""
    gap = app_total - broker_total
    pct = gap / broker_total if broker_total else 0.0
    return {"gap_ils": r2(gap), "gap_pct": round(pct * 100, 3), "ok": abs(pct) <= tolerance}


def cash_check(cash_now, planned):
    """planned: רשימת (תאריך, סכום) של קניות מתוכננות. מחזיר את התאריך הראשון שבו חסר מזומן."""
    left = cash_now
    for day, amount in sorted(planned):
        left -= amount
        if left < 0:
            return {"ok": False, "short_on": day, "missing_ils": r2(-left)}
    return {"ok": True, "left_ils": r2(left)}


def _main(argv):
    cmd, a = argv[0], [float(x) for x in argv[1:]]
    out = {"buy-us": lambda: buy_us(int(a[0]), a[1], a[2]),
           "sell-us": lambda: sell_us(int(a[0]), a[1], a[2]),
           "fee-il": lambda: {"fee_ils": r2(fee_il(a[0]))},
           "pnl": lambda: pnl(a[0], a[1]),
           "reconcile": lambda: reconcile(a[0], a[1]),
           "tax": lambda: tax_on_gains(a)}[cmd]()
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    _main(sys.argv[1:])
