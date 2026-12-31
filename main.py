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

def open_easytrader():
    try:
        from jnius import autoclass
        ctx = autoclass("org.kivy.android.PythonActivity").mActivity
        pm = ctx.getPackageManager()
        Intent = autoclass("android.content.Intent")
        pkgs = ["ir.easytrader.orbis.m.twa", "com.easytrader.app", "ir.tgju.easytrader"]
        # Add any installed app whose package/label mentions easy/trader/mofid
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
            # Method 1: normal launch intent
            try:
                intent = pm.getLaunchIntentForPackage(pkg_name)
            except Exception:
                intent = None
            if intent:
                ctx.startActivity(intent)
                return "OPENED: " + pkg_name
            # Method 2: MAIN/LAUNCHER intent addressed to this package (bypasses visibility)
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
from kivy.uix.widget import Widget

from kivy.core.text import LabelBase
import os
_PERSIAN_FONT = ""
for _p in ["/system/fonts/NotoSansArabic-Regular.ttf", "/system/fonts/NotoNaskhArabic-Regular.ttf", "/system/fonts/DroidSansFallback.ttf"]:
    if os.path.exists(_p):
        try:
            LabelBase.register(name="Persian", fn_regular=_p)
            _PERSIAN_FONT = "Persian"
            break
        except Exception:
            pass
def fa_font():
    return _PERSIAN_FONT if _PERSIAN_FONT else "Roboto"

def normalize_symbol(s):
    table = {"ي": "ی", "ك": "ک", "‌": "", "‏": "", "‎": ""}
    for k, v in table.items():
        s = s.replace(k, v)
    return s.strip()

def fa_digits(s):
    out = ""
    for ch in s:
        o = ord(ch)
        if 0x06F0 <= o <= 0x06F9:
            out += str(o - 0x06F0)
        elif 0x0660 <= o <= 0x0669:
            out += str(o - 0x0660)
        else:
            out += ch
    return out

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
    def on_press(self): self._c.rgba = (min(self.bg[0]+0.2,1), min(self.bg[1]+0.2,1), min(self.bg[2]+0.2,1), 1)
    def on_release(self): self._c.rgba = self.bg

from kivy.uix.textinput import TextInput
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView

class SettingsScreen(BoxLayout):
    def __init__(self, ui, **kw):
        super().__init__(orientation="vertical", padding=16, spacing=10, **kw)
        self.ui = ui
        def get_params(rid):
            for r in ui.rules:
                if r["id"] == rid:
                    return r["params"]
            return {}
        def lbl(t, h=28):
            w = Label(text=t, size_hint_y=None, height=h, font_size=15, color=(0.7,0.85,1,1))
            self.add_widget(w); return w
        lbl("NO-BUY symbols (separated by -):")
        self.in_nobuy = TextInput(text=" - ".join(get_params("no_buy_list").get("symbols", [])), multiline=False, size_hint_y=None, height=44, font_size=16, font_name=fa_font())
        self.add_widget(self.in_nobuy)
        lbl("NO-SELL symbols (separated by -):")
        self.in_nosell = TextInput(text=" - ".join(get_params("no_sell_list").get("symbols", [])), multiline=False, size_hint_y=None, height=44, font_size=16, font_name=fa_font())
        self.add_widget(self.in_nosell)
        lbl("MIN HOLDINGS - one per line  SYMBOL-qty")
        mh = get_params("min_holdings").get("symbols", {})
        txt = "\n".join("%s-%s" % (k, v) for k, v in mh.items())
        self.in_min = TextInput(text=txt, multiline=True, size_hint_y=None, height=110, font_size=16, font_name=fa_font())
        self.add_widget(self.in_min)
        lbl("Example min line:  SHABANDAR-1000")
        lbl("Symbols can be typed in Persian.")
        b = RoundedButton(bg=(0.10,0.32,0.85,1), text="SAVE LIMITS", size_hint_y=None, height=64)
        b.bind(on_press=self.do_save)
        self.add_widget(b)
        b2 = RoundedButton(bg=(0.35,0.35,0.40,1), text="BACK", size_hint_y=None, height=56)
        b2.bind(on_press=lambda x: self.ui.show_main())
        self.add_widget(b2)
    def do_save(self, _):
        def parse_list(s):
            s = s.replace("،", ",")
            for ch in [",", " "]:
                s = s.replace(ch, "-")
            return [normalize_symbol(x) for x in s.split("-") if x.strip()]
        def set_params(rid, params):
            for r in self.ui.rules:
                if r["id"] == rid:
                    r["params"] = params; return
            self.ui.rules.append({"id": rid, "name": rid, "enabled": True, "params": params})
        set_params("no_buy_list", {"symbols": parse_list(self.in_nobuy.text)})
        set_params("no_sell_list", {"symbols": parse_list(self.in_nosell.text)})
        mins = {}
        for line in self.in_min.text.splitlines():
            line = line.strip().replace(":", "-")
            if "-" in line:
                k, v = line.rsplit("-", 1)
                try: mins[normalize_symbol(k)] = int(fa_digits(v.strip()))
                except Exception: pass
        set_params("min_holdings", {"symbols": mins})
        save(RULES_FILE, self.ui.rules)
        self.ui.engine = TasnimEngine(self.rules)
        self.ui.show_main()
        self.ui.say("Limits saved. Now press START ROBOT.")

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
            ("LIMITS (setup before start)", (0.45,0.30,0.75,1), lambda x: self.show_settings()),
            ("START ROBOT", (0.08,0.55,0.28,1), self.start),
            ("OPEN EASYTRADER", (0.10,0.32,0.85,1), lambda x: self.say(open_easytrader())),
            ("STOP ROBOT", (0.78,0.16,0.16,1), self.stop)]:
            b = RoundedButton(bg=bg, text=txt, size_hint_y=None, height=76)
            b.bind(on_press=fn)
            self.add_widget(b)
        self.add_widget(self.log)
        foot = Label(text="No-Buy / No-Sell lists  |  Min holdings: block sell below limit", font_size=13, size_hint_y=None, height=30, color=(0.6,0.7,0.85,1))
        self.add_widget(foot)
        self._main_children = list(self.children)
    def show_settings(self):
        self.clear_widgets()
        self.add_widget(SettingsScreen(self))
    def show_main(self):
        self.clear_widgets()
        for w in reversed(self._main_children):
            self.add_widget(w)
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
