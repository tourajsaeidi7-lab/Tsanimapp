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
     "params": {"symbols": {}}},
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

class Rule:
    def __init__(self, cfg):
        self.cfg = cfg
    def check(self, ctx):
        return None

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

class TasnimEngine:
    def __init__(self, rules_cfg):
        self.rules = [RULE_CLASSES[c["id"]](c) for c in rules_cfg if c.get("enabled") and c["id"] in RULE_CLASSES]
    def decide(self, ctx):
        results = [r.check(ctx) for r in self.rules]
        for out in results:
            if out and out[0] == "BLOCK":
                return out
        for out in results:
            if out:
                return out
        return ("HOLD", 0, "no rule triggered")

TASNIM_DATA = [['\u0634\u0628\u0646\u062f\u0631', 15250.0, 21058.0, -27.6], ['\u0634\u062a\u0631\u0627\u0646', 8460.0, 11541.0, -26.7], ['\u062a\u0648\u0633\u0646', 26280.0, 30544.0, -14.0], ['\u0648\u0628\u0627\u0646\u06a9', 36690.0, 42467.0, -13.6], ['\u0634\u0628\u0631\u06cc\u0632', 86290.0, 98986.0, -12.8], ['\u0634\u067e\u0646\u0627', 17760.0, 18708.0, -5.1], ['\u0634\u0631\u0627\u0632', 130500.0, 126035.0, 3.5], ['\u0648\u0646\u0641\u062a', 16290.0, 15474.0, 5.3], ['\u0628\u062a\u0631\u0627\u0646\u0633', 7110.0, 6611.0, 7.5], ['\u0628\u0648\u0639\u0644\u06cc', 96050.0, 86325.0, 11.3], ['\u0648\u067e\u0627\u0631\u0633', 2187.0, 1862.0, 17.5], ['\u0641\u0648\u0644\u0627\u062f', 6690.0, 5539.0, 20.8], ['\u0648\u0628\u0635\u0627\u062f\u0631', 1442.0, 1161.0, 24.2], ['\u0648\u067e\u0627\u0633\u0627\u0631', 8330.0, 6227.0, 33.8], ['\u062e\u0631\u0627\u0633\u0627\u0646', 113580.0, 83323.0, 36.3], ['\u0627\u0633\u06cc\u0627\u062a\u06a9', 7790.0, 5535.0, 40.7], ['\u0634\u0627\u0631\u0627\u06a9', 64760.0, 45546.0, 42.2], ['\u0648\u0628\u0645\u0644\u062a', 2126.0, 1450.0, 46.6], ['\u067e\u0627\u0631\u0633', 6590.0, 4343.0, 51.7], ['\u0641\u0627\u0631\u0633', 19440.0, 12726.0, 52.8], ['\u067e\u0627\u0631\u0633\u0627\u0646', 60500.0, 35822.0, 68.9], ['\u06a9\u0686\u0627\u062f', 4940.0, 2912.0, 69.6], ['\u0645\u0628\u06cc\u0646', 27830.0, 15157.0, 83.6], ['\u06a9\u0627\u0648\u0647', 12010.0, 5755.0, 108.7], ['\u0641\u0645\u0644\u06cc', 34950.0, 16650.0, 109.9], ['\u0646\u0648\u0631\u06cc', 73960.0, 35041.0, 111.1], ['\u0634\u0633\u06cc\u0646\u0627', 13280.0, 5670.0, 134.2], ['\u062a\u0627\u067e\u06cc\u06a9\u0648', 70700.0, 29720.0, 137.9], ['\u062c\u0645', 124500.0, 49654.0, 150.7], ['\u0627\u0631\u0648\u0646\u062f', 114940.0, 41620.0, 176.2], ['\u06a9\u06af\u0644', 6040.0, 2091.0, 188.9], ['\u0641\u062e\u0648\u0632', 6000.0, 2038.0, 194.4], ['\u0648\u063a\u062f\u06cc\u0631', 38630.0, 12257.0, 215.2], ['\u0631\u0645\u067e\u0646\u0627', 27510.0, 8709.0, 215.9], ['\u0634\u0633\u062a\u0627', 5280.0, 1461.0, 261.5], ['\u0648\u062a\u062c\u0627\u0631\u062a', 1398.0, 328.0, 326.4], ['\u062f\u06cc', 2309.0, 481.0, 380.4], ['\u062e\u0648\u062f\u0631\u0648', 1217.0, 172.0, 609.6]]

def compute_orders(holdings, rules_cfg, buying_power=0, max_per_pct=40.0):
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
            if qty-sell_qty < 