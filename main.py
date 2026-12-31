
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
        Intent = autoclass("android.content.Intent")
        pkgs = ["ir.easytrader.orbis.m.twa", "com.easytrader.app", "ir.tgju.easytrader"]
        try:
            for app in pm.getInstalledApplications(0):
                p = str(app.packageName).lower()
                l = str(pm.getApplicationLabel(app)).lower()
                if "easy" in p or "easy" in l or "trader" in p or "mofid" in p:
                    if str(app.packageName) not in pkgs:
                        pkgs.append(str(app.packageName))
        except Exception:
            pass
        checked = []
        for pkg_name in pkgs:
            checked.append(pkg_name)
            try:
                intent = pm.getLaunchIntentForPackage(pkg_name)
            except Exception:
                intent = None
            if intent:
                ctx.startActivity(intent)
                return "OPENED: " + pkg_name
            try:
                i2 = Intent(Intent.ACTION_MAIN)
                i2.addCategory(Intent.CATEGORY_LAUNCHER)
                i2.setPackage(pkg_name)
                i2.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                ctx.startActivity(i2)
                return "OPENED VIA LIST: " + pkg_name
            except Exception:
                pass
        return "NOT FOUND. Checked: " + ", ".join(checked)
    except Exception as e:
        return "OPEN FAILED: %s" % e

from kivy.graphics import RoundedRectangle, Color

class RoundedButton(Button):
    def __init__(self, bg=(0.1,0.6,0.3,1), **kw):
        super().__init__(background_normal="", background_down="", border=(0,0,0,0),
                         font_size=20, bold=True, color=(1,1,1,1), **kw)
        self.bg = bg
        self._draw(bg)
        self.bind(size=self._redraw, pos=self._redraw)
    def _draw(self, col):
        with self.canvas.before:
            self._c = Color(*col)
            self._rr = RoundedRectangle(pos=(self.x+2,self.y+2), size=(max(self.width-4,1),max(self.height-4,1)), radius=[18])
    def _redraw(self, *a):
        self._rr.pos = (self.x+2, self.y+2)
        self._rr.size = (max(self.width-4,1), max(self.height-4,1))
    def on_press(self):
        self._c.rgba = (min(self.bg[0]+0.2,1), min(self.bg[1]+0.2,1), min(self.bg[2]+0.2,1), 1)
    def on_release(self):
        self._c.rgba = self.bg

class TasnimUI(BoxLayout):
    def __init__(self, **kw):
        super().__init__(orientation="vertical", padding=20, spacing=16, **kw)
        self.running = False
        self.rules = load(RULES_FILE, DEFAULT_RULES)
        self.state = load(STATE_FILE, {"today_trades": {}})
        self.engine = TasnimEngine(self.rules)
        title = Label(text="TASNIM ROBOT", font_size=32, bold=True, size_hint_y=None, height=48, color=(0.4,0.8,1,1))
        self.lbl = Label(text="STOPPED", font_size=26, bold=True, size_hint_y=None, height=42, color=(1,0.45,0.45,1))
        self.log = Label(text="Rules active: %d" % len(self.rules), font_size=16, size_hint_y=None, height=34, color=(0.85,0.9,1,1))
        self.add_widget(title); self.add_widget(self.lbl)
        for txt, bg, fn in [
            ("START ROBOT", (0.08,0.55,0.28,1), self.start),
            ("OPEN EASYTRADER", (0.10,0.32,0.85,1), lambda x: self.say(open_easytrader())),
            ("STOP ROBOT", (0.78,0.16,0.16,1), self.stop)]:
            b = RoundedButton(bg=bg, text=txt, size_hint_y=None, height=76)
            b.bind(on_press=fn)
            self.add_widget(b)
        self.add_widget(self.log)
        foot = Label(text="Profit >25% : max sell 75%  |  Per symbol/day: max 2 buy, 1 sell", font_size=13, size_hint_y=None, height=30, color=(0.6,0.7,0.85,1))
        self.add_widget(foot)
    def say(self, msg):
        self.log.text = msg
        self.log.font_size = 15 if len(msg) > 45 else 17
    def start(self, _):
        self.running = True
        self.lbl.text = "ACTIVE"
        self.lbl.color = (0.35,1,0.5,1)
        self.say(open_easytrader())
    def stop(self, _):
        self.running = False
        self.lbl.text = "STOPPED"
        self.lbl.color = (1,0.45,0.45,1)
        self.say("Stopped. EasyTrader left open.")

class TasnimApp(App):
    def build(self):
        Window.clearcolor = (0.04, 0.07, 0.13, 1)
        if not os.path.exists(RULES_FILE):
            save(RULES_FILE, DEFAULT_RULES)
        return TasnimUI()

if __name__ == "__main__":
    TasnimApp().run()
