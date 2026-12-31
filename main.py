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

RULE_CLASSES = {"profit_25": ProfitRule, "daily_limit": DailyLimitRule}

class TasnimEngine:
    def __init__(self, rules_cfg):
        self.rules = [RULE_CLASSES[c["id"]](c) for c in rules_cfg
                      if c.get("enabled") and c["id"] in RULE_CLASSES]
    def decide(self, ctx):
        for r in self.rules:
            out = r.check(ctx)
            if out:
                return out
        return ("HOLD", 0, "no rule triggered")

def open_easytrader():
    try:
        from jnius import autoclass
        ctx = autoclass("org.kivy.android.PythonActivity").mActivity
        pm = ctx.getPackageManager()
        for pkg_name in ["ir.easytrader.orbis.m.twa", "com.easytrader.app", "ir.tgju.easytrader"]:
            intent = pm.getLaunchIntentForPackage(pkg_name)
            if intent:
                ctx.startActivity(intent)
                return "OPENED: " + pkg_name
        apps = pm.getInstalledApplications(0)
        for app in apps:
            label = str(pm.getApplicationLabel(app)).lower()
            pkg_name = str(app.packageName).lower()
            if "easytrader" in pkg_name or "easytrader" in label or "easy trader" in label:
                intent = pm.getLaunchIntentForPackage(app.packageName)
                if intent:
                    ctx.startActivity(intent)
                    return "OPENED: " + str(app.packageName)
        return "NOT FOUND - list checked"
    except Exception as e:
        return "OPEN FAILED: %s" % e

class TasnimUI(BoxLayout):
    def __init__(self, **kw):
        super().__init__(orientation="vertical", padding=16, spacing=12, **kw)
        self.running = False
        self.rules = load(RULES_FILE, DEFAULT_RULES)
        self.state = load(STATE_FILE, {"today_trades": {}})
        self.engine = TasnimEngine(self.rules)
        self.lbl = Label(text="TASNIM ROBOT\nSTOPPED", font_size=24, halign="center")
        self.log = Label(text="Rules: %d active" % len(self.rules), font_size=18)
        for txt, bg, fn in [
            ("START + OPEN EASYTRADER", (0.1, 0.6, 0.3, 1), self.start),
            ("OPEN EASYTRADER ONLY", (0.15, 0.35, 0.9, 1), lambda x: self.say(open_easytrader())),
            ("STOP", (0.85, 0.2, 0.2, 1), self.stop)]:
            b = Button(text=txt, font_size=20, background_color=bg)
            b.bind(on_press=fn)
            self.add_widget(b)
        self.add_widget(self.lbl)
        self.add_widget(self.log)
    def say(self, msg):
        self.log.text = msg
    def start(self, _):
        self.running = True
        self.lbl.text = "TASNIM ROBOT\nACTIVE"
        self.say(open_easytrader())
    def stop(self, _):
        self.running = False
        self.lbl.text = "TASNIM ROBOT\nSTOPPED"
        self.say("Stopped safely. EasyTrader untouched.")

class TasnimApp(App):
    def build(self):
        Window.clearcolor = (0.04, 0.07, 0.13, 1)
        if not os.path.exists(RULES_FILE):
            save(RULES_FILE, DEFAULT_RULES)
        return TasnimUI()

if __name__ == "__main__":
    TasnimApp().run()
