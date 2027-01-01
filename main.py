from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.core.window import Window
from kivy.utils import platform
import json, os, datetime

RULES_FILE = "tasnim_rules.json"
STATE_FILE = "tasnim_state.json"

DEFAULT_RULES = [
    {"id": "profit_25", "name": "Profit > 25%: max sell 75%", "enabled": True,
     "params": {"profit_pct": 25, "max_sell_pct": 75}},
    {"id": "daily_limit", "name": "Per symbol per day: max 2 buy, 1 sell", "enabled": True,
     "params": {"max_buy": 2, "max_sell": 1}},
    {"id": "no_sell_list", "name": "No-sell symbols list", "enabled": True,
     "params": {"symbols": []}},
    {"id": "no_buy_list", "name": "No-buy symbols list", "enabled": True,
     "params": {"symbols": []}},
    {"id": "min_holdings", "name": "Min portfolio qty per symbol: no sell below", "enabled": True,
     "params": {"symbols": {}}},  # example: {"SYMBOL": 1000}
]

def load(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default

def save(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)

# ===== Rule Engine: add unlimited rules here, core stays untouched =====
class Rule:
    def __init__(self, cfg):
        self.cfg = cfg
    def check(self, ctx):
        return None  # subclasses return ("BUY"/"SELL"/"HOLD", qty_pct, reason) or None

class ProfitRule(Rule):
    def check(self, ctx):
        p = self.cfg["params"]
        if ctx["profit_pct"] > p["profit_pct"]:
            return ("SELL", p["max_sell_pct"], "profit>25%: sell max 75%")
        return None

class DailyLimitRule(Rule):
    def check(self, ctx):
        p, today = self.cfg["params"], datetime.date.today().isoformat()
        t = ctx["today_trades"].get(ctx["symbol"], {})
        if t.get("date") != today:
            t = {"date": today, "buy": 0, "sell": 0}
        if ctx["side"] == "BUY" and t["buy"] >= p["max_buy"]:
            return ("BLOCK", 0, "daily buy limit reached")
        if ctx["side"] == "SELL" and t["sell"] >= p["max_sell"]:
            return ("BLOCK", 0, "daily sell limit reached")
        return None

class NoSellListRule(Rule):
    def check(self, ctx):
        if ctx.get("side") == "SELL" and ctx["symbol"] in self.cfg["params"].get("symbols", []):
            return ("BLOCK", 0, "symbol in NO-SELL list: %s" % ctx["symbol"])
        return None

class NoBuyListRule(Rule):
    def check(self, ctx):
        if ctx.get("side") == "BUY" and ctx["symbol"] in self.cfg["params"].get("symbols", []):
            return ("BLOCK", 0, "symbol in NO-BUY list: %s" % ctx["symbol"])
        return None

class MinHoldingsRule(Rule):
    def check(self, ctx):
        if ctx.get("side") != "SELL":
            return None
        mins = self.cfg["params"].get("symbols", {})
        if ctx["symbol"] not in mins:
            return None
        qty = ctx.get("holding_qty", 0)
        sell_qty = ctx.get("qty", 0)
        if qty - sell_qty < mins[ctx["symbol"]]:
            allowed = max(0, qty - mins[ctx["symbol"]])
            if sell_qty > allowed:
                return ("SELL", allowed, "min holdings for %s: keep at least %s" % (ctx["symbol"], mins[ctx["symbol"]]))
        return None

RULE_CLASSES = {"profit_25": ProfitRule, "daily_limit": DailyLimitRule, "no_sell_list": NoSellListRule, "no_buy_list": NoBuyListRule, "min_holdings": MinHoldingsRule}
# Future: add Dict entries like "rule_03": MyRule03 here — up to 20+ rules, no core change.

class TasnimEngine:
    def __init__(self, rules_cfg):
        self.rules = [RULE_CLASSES[c["id"]](c) for c in rules_cfg
                      if c.get("enabled") and c["id"] in RULE_CLASSES]
    def decide(self, ctx):
        results = [r.check(ctx) for r in self.rules]
        for out in results:  # BLOCK rules have absolute priority
            if out and out[0] == "BLOCK":
                return out
        for out in results:
            if out:
                return out
        return ("HOLD", 0, "no rule triggered")


# ===== REAL TASNIM DATA (TSETMC 1405-10-09): [symbol, price_rial, intrinsic_rial, gap_pct] =====
TASNIM_DATA = [['شبندر', 15250.0, 21058.0, -27.6], ['شتران', 8460.0, 11541.0, -26.7], ['توسن', 26280.0, 30544.0, -14.0], ['وبانک', 36690.0, 42467.0, -13.6], ['شبریز', 86290.0, 98986.0, -12.8], ['شپنا', 17760.0, 18708.0, -5.1], ['شراز', 130500.0, 126035.0, 3.5], ['ونفت', 16290.0, 15474.0, 5.3], ['بترانس', 7110.0, 6611.0, 7.5], ['بوعلی', 96050.0, 86325.0, 11.3], ['وپارس', 2187.0, 1862.0, 17.5], ['فولاد', 6690.0, 5539.0, 20.8], ['وبصادر', 1442.0, 1161.0, 24.2], ['وپاسار', 8330.0, 6227.0, 33.8], ['خراسان', 113580.0, 83323.0, 36.3], ['اسیاتک', 7790.0, 5535.0, 40.7], ['شاراک', 64760.0, 45546.0, 42.2], ['وبملت', 2126.0, 1450.0, 46.6], ['پارس', 6590.0, 4343.0, 51.7], ['فارس', 19440.0, 12726.0, 52.8], ['پارسان', 60500.0, 35822.0, 68.9], ['کچاد', 4940.0, 2912.0, 69.6], ['مبین', 27830.0, 15157.0, 83.6], ['کاوه', 12010.0, 5755.0, 108.7], ['فملی', 34950.0, 16650.0, 109.9], ['نوری', 73960.0, 35041.0, 111.1], ['شسینا', 13280.0, 5670.0, 134.2], ['تاپیکو', 70700.0, 29720.0, 137.9], ['جم', 124500.0, 49654.0, 150.7], ['اروند', 114940.0, 41620.0, 176.2], ['کگل', 6040.0, 2091.0, 188.9], ['فخوز', 6000.0, 2038.0, 194.4], ['وغدیر', 38630.0, 12257.0, 215.2], ['رمپنا', 27510.0, 8709.0, 215.9], ['شستا', 5280.0, 1461.0, 261.5], ['وتجارت', 1398.0, 328.0, 326.4], ['دی', 2309.0, 481.0, 380.4], ['خودرو', 1217.0, 172.0, 609.6]]

def compute_orders(holdings, rules_cfg, buying_power=0, max_per_pct=40.0):
    # Tasnim decision engine: entry when price <= -10% below intrinsic,
    # exit at intrinsic (or staged: profit>25% -> sell max 75%).
    # Proceeds from SELLs are freed first, then BUY budget = cash + sell proceeds.
    # Allocation maximises expected profit: weight proportional to upside to intrinsic,
    # capped per symbol, integer lots = floor(allocated / price).
    def params(rid):
        for r in rules_cfg:
            if r["id"] == rid: return r.get("params", {})
        return {}
    nobuy = set(params("no_buy_list").get("symbols", []))
    nosell = set(params("no_sell_list").get("symbols", []))
    minh = params("min_holdings").get("symbols", {})
    price_of = {d[0]: d for d in TASNIM_DATA}
    sells = []
    freed = 0.0
    for sym, (qty, buyprice) in holdings.items():
        if sym not in price_of: continue
        _, price, intrinsic, gap = price_of[sym]
        profit = (price-buyprice)/buyprice*100.0 if buyprice else 0.0
        if gap >= 20.0 and sym not in nosell:
            sell_qty = qty; note = ""
            if profit > 25.0:
                sell_qty = int(qty*0.75); note = "profit=%.1f%%>25:take75%%" % profit
            keep = minh.get(sym, 0)
            if qty-sell_qty < keep:
                sell_qty = max(0, qty-keep); note += " keepMin=%s" % keep
            if sell_qty > 0:
                freed += sell_qty*price
                sells.append((gap, "SELL %s | qty=%d | limit=%d | target(in)=%d | profit=%.1f%% %s" % (sym, sell_qty, price, intrinsic, profit, note)))
    budget = float(buying_power or 0) + freed
    cands = []
    for sym, price, intrinsic, gap in TASNIM_DATA:
        if gap <= -10.0 and sym not in nobuy:
            upside = (intrinsic-price)/price*100.0
            cands.append((upside, sym, price, intrinsic, gap))
    cands.sort(reverse=True)
    buys = []
