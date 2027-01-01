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
# Future: add Dict entries like "rule_03": MyRule03 here \u2014 up to 20+ rules, no core change.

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
TASNIM_DATA = [['\u0634\u0628\u0646\u062f\u0631', 15250.0, 21058.0, -27.6], ['\u0634\u062a\u0631\u0627\u0646', 8460.0, 11541.0, -26.7], ['\u062a\u0648\u0633\u0646', 26280.0, 30544.0, -14.0], ['\u0648\u0628\u0627\u0646\u06a9', 36690.0, 42467.0, -13.6], ['\u0634\u0628\u0631\u06cc\u0632', 86290.0, 98986.0, -12.8], ['\u0634\u067e\u0646\u0627', 17760.0, 18708.0, -5.1], ['\u0634\u0631\u0627\u0632', 130500.0, 126035.0, 3.5], ['\u0648\u0646\u0641\u062a', 16290.0, 15474.0, 5.3], ['\u0628\u062a\u0631\u0627\u0646\u0633', 7110.0, 6611.0, 7.5], ['\u0628\u0648\u0639\u0644\u06cc', 96050.0, 86325.0, 11.3], ['\u0648\u067e\u0627\u0631\u0633', 2187.0, 1862.0, 17.5], ['\u0641\u0648\u0644\u0627\u062f', 6690.0, 5539.0, 20.8], ['\u0648\u0628\u0635\u0627\u062f\u0631', 1442.0, 1161.0, 24.2], ['\u0648\u067e\u0627\u0633\u0627\u0631', 8330.0, 6227.0, 33.8], ['\u062e\u0631\u0627\u0633\u0627\u0646', 113580.0, 83323.0, 36.3], ['\u0627\u0633\u06cc\u0627\u062a\u06a9', 7790.0, 5535.0, 40.7], ['\u0634\u0627\u0631\u0627\u06a9', 64760.0, 45546.0, 42.2], ['\u0648\u0628\u0645\u0644\u062a', 2126.0, 1450.0, 46.6], ['\u067e\u0627\u0631\u0633', 6590.0, 4343.0, 51.7], ['\u0641\u0627\u0631\u0633', 19440.0, 12726.0, 52.8], ['\u067e\u0627\u0631\u0633\u0627\u0646', 60500.0, 35822.0, 68.9], ['\u06a9\u0686\u0627\u062f', 4940.0, 2912.0, 69.6], ['\u0645\u0628\u06cc\u0646', 27830.0, 15157.0, 83.6], ['\u06a9\u0627\u0648\u0647', 12010.0, 5755.0, 108.7], ['\u0641\u0645\u0644\u06cc', 34950.0, 16650.0, 109.9], ['\u0646\u0648\u0631\u06cc', 73960.0, 35041.0, 111.1], ['\u0634\u0633\u06cc\u0646\u0627', 13280.0, 5670.0, 134.2], ['\u062a\u0627\u067e\u06cc\u06a9\u0648', 70700.0, 29720.0, 137.9], ['\u062c\u0645', 124500.0, 49654.0, 150.7], ['\u0627\u0631\u0648\u0646\u062f', 114940.0, 41620.0, 176.2], ['\u06a9\u06af\u0644', 6040.0, 2091.0, 188.9], ['\u0641\u062e\u0648\u0632', 6000.0, 2038.0, 194.4], ['\u0648\u063a\u062f\u06cc\u0631', 38630.0, 12257.0, 215.2], ['\u0631\u0645\u067e\u0646\u0627', 27510.0, 8709.0, 215.9], ['\u0634\u0633\u062a\u0627', 5280.0, 1461.0, 261.5], ['\u0648\u062a\u062c\u0627\u0631\u062a', 1398.0, 328.0, 326.4], ['\u062f\u06cc', 2309.0, 481.0, 380.4], ['\u062e\u0648\u062f\u0631\u0648', 1217.0, 172.0, 609.6]]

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
    if budget > 0 and cands:
        tot = sum(c[0] for c in cands) or 1.0
        cap = max_per_pct/100.0
        weights = {}
        remaining = 1.0
        for upside, sym, price, intrinsic, gap in cands:
            w = min(cap, upside/tot*1.0)
            weights[sym] = w
        # normalise capped weights to available budget (best upside gets filled first)
        alloc = {}
        spent = 0.0
        for upside, sym, price, intrinsic, gap in cands:
            a = budget*weights[sym]
            qty = int(a//price)
            if qty > 0:
                alloc[sym] = qty; spent += qty*price
                buys.append((upside, "BUY %s | qty=%d | limit=%d | exitAt=%d | upsideToIntrinsic=%.1f%% | cost=%d" % (sym, qty, price, intrinsic, upside, qty*price)))
        buys.sort(reverse=True)
    sells.sort(reverse=True)
    out = ["CASH=%d FREED_BY_SELLS=%d BUY_BUDGET=%d" % (buying_power or 0, freed, budget)]
    out += [x[1] for x in sells[:6]]
    out += [x[1] for x in buys[:6]]
    if not sells and not buys:
        out.append("SET BUYING POWER + HOLDINGS IN LIMITS")
        watch = [(d[3], d[0], d[1], d[2]) for d in TASNIM_DATA if d[3] <= -10.0]
        watch.sort()
        for g, sym, price, intrinsic in watch[:6]:
            out.append("WATCH BUY %s gap=%.1f%% price=%d intrinsic=%d" % (sym, g, price, intrinsic))
    return out

def compute_signals(holdings, rules_cfg, buying_power=0, max_per_pct=40.0):
    return compute_orders(holdings, rules_cfg, buying_power, max_per_pct)

def open_easytrader():
    try:
        from jnius import autoclass
        ctx = autoclass("org.kivy.android.PythonActivity").mActivity
        pm = ctx.getPackageManager()
        Intent = autoclass("android.content.Intent")
        Uri = autoclass("android.net.Uri")
        PKG = "ir.easytrader.orbis.m.twa"
        tries = []
        def launch(intent, label):
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            ctx.startActivity(intent)
            return "OPENED " + label + ": " + PKG
        # Method 1: normal launch intent
        try:
            intent = pm.getLaunchIntentForPackage(PKG)
            if intent:
                return launch(intent, "APP")
            tries.append("no launch intent")
        except Exception as e:
            tries.append("m1:" + str(e)[:30])
        # Method 1.5: scan installed packages (needs QUERY_ALL_PACKAGES)
        try:
            found = False
            for pi in pm.getInstalledPackages(0):
                pkg = pi.packageName
                if pkg == PKG or "easytrader" in pkg.lower() or "orbis" in pkg.lower():
                    found = True
                    li = pm.getLaunchIntentForPackage(pkg)
                    if li:
                        return launch(li, "APP-SCAN")
                    tries.append("scan found but no launcher: " + pkg)
            if not found:
                tries.append("scan: easytrader NOT installed")
        except Exception as e:
            tries.append("m15:" + str(e)[:30])
        # Method 1.6: discover launcher components
        try:
            li = Intent(Intent.ACTION_MAIN)
            li.addCategory(Intent.CATEGORY_LAUNCHER)
            lst = pm.queryIntentActivities(li, 0)
            for ri in lst:
                pkg = ri.activityInfo.packageName
                if pkg == PKG or "easytrader" in pkg.lower() or "orbis" in pkg.lower():
                    i5 = Intent(Intent.ACTION_MAIN)
                    i5.addCategory(Intent.CATEGORY_LAUNCHER)
                    i5.setComponent(ri.activityInfo)
                    return launch(i5, "APP-DISCOVER")
            tries.append("discover: not found")
        except Exception as e:
            tries.append("m16:" + str(e)[:30])
        # Method 2: MAIN/LAUNCHER addressed to the package
        try:
            i2 = Intent(Intent.ACTION_MAIN)
            i2.addCategory(Intent.CATEGORY_LAUNCHER)
            i2.setPackage(PKG)
            return launch(i2, "VIA PACKAGE")
        except Exception as e:
            tries.append("m2:" + str(e)[:30])
        # Method 3: explicit TWA launcher activities
        for cls in ["com.google.androidbrowserhelper.trusted.LauncherActivity",
                    "org.chromium.webapk.LauncherActivity"]:
            try:
                i3 = Intent(Intent.ACTION_MAIN)
                i3.addCategory(Intent.CATEGORY_LAUNCHER)
                i3.setClassName(PKG, cls)
                return launch(i3, "VIA TWA")
            except Exception as e:
                tries.append("m3:" + str(e)[:20])
        # Method 4 (fallback): website
        try:
            i4 = Intent(Intent.ACTION_VIEW, Uri.parse("https://easytrader.ir"))
            return launch(i4, "WEB")
        except Exception as e:
            tries.append("m4:" + str(e)[:30])
        return "FAILED | " + " ; ".join(tries)[:110]
    except Exception as e:
        return "OPEN FAILED: %s" % e

from kivy.graphics import RoundedRectangle, Color
from kivy.uix.widget import Widget

FA_FONT_B64 = (
"eNrNvQd8U0fWKD4z917JlrtluRfJsiwX2bjbNCMX2WCasQ3YNHeMAWNjmx5K6DUkdBII6QGSEBlM"
"IIVANp30bMpuks0mbL5N9m2STTaVBF/9z8wdybIxyb7v9/3feyiacu+ZM6fNmTNFDsIIoUBIRKQv"
"LbaVqIKldxDq/gie3lRaPrnyj8nvLUNoSTVCqiullVML9/vZI+DVKISE8okFVWMD/908H6G1OwH+"
"35Mrh2UsWnGlBKHiWVCva2yr7xj24eTTUH8K6r2NS7v1HuszNyFUuRzqc+Z2tLQND7/lJoRsHQj5"
"tLXUd0GO/KF/oAF5tCxcMRd/fLUTIWxBaPS1ec31TbpJpi8QslL6cubBA/9Z4s+APw/qcfPaupff"
"enPSKoQKgoC+2IXtjfV/DL/yB4TGjAUc+9rql3cIFr9hUE8AeP2i+rbmx1fdlwb0/Amh0Ps62ru6"
"H3wkxRuhhUCTx/SOzuaOv144dQChik8A/hDCyERiiA95DAko1KqDOsJTEd0GO/KF/oAF5tCxcMRd/"
"S1sfdKWi8eMFR1MO76rZs6Rg926mSBja8kZJhVPZhnHRgJfR3J4ZLD6/cuHrXvKmb8ZPJy2c8dpzSZBk/IkG34e3dp2IS"
"Xjz66jQf+Ud5Sh/RvXvZ+LJ89fafzzfWncOhJN43JDIoRmPNMI4Pb11RN6FEPKk7cnWvvKv2ZJ11"
"7eVNKz58bIeLRymDyhx/IOaDzH2cMhfznTwCH/XCs/AmxhrpA3aMy9Qq4A5GC8K1ij7NBqrP3OBM"
"fXYWzkUB/oZYc8O6mbhbbmjAX/b9Y3nHG+HnnsbSPvkD+W15b6iiA8Ar7WF9I/FO6NvP1fedSt+O"
"H/u+ISeJH/JEqjMiwmnJOFjnL5njtFlmUl3Rt3UU0QgTid8rF/o+XX57I95/51nArLQSfRnmDiEc"
"MAc4MQvhLs397JlDXkTDUL51ZCoBdeEyU1xUZIQ2UOPpKYwFBWKCG0UsCKhWUhHwf2gCRinJhpgQ"
"RcN3BqhRvGOhIw159mBzyNmDiEc"
)
def fa_font():
    try:
        import base64 as _b64, zlib as _z
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "VazirFa.ttf")
        if not os.path.exists(p):
            with open(p, "wb") as f:
                f.write(_z.decompress(_b64.b64decode(FA_FONT_B64)))
        from kivy.core.text import LabelBase
        LabelBase.register(name="FaFont", fn_regular=p, fn_bold=p)
        return "FaFont"
    except Exception:
        return "Roboto"

def normalize_symbol(s):
    table = {"\u064a": "\u06cc", "\u0643": "\u06a9", "\u200c": "", "\u200f": "", "\u200e": ""}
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
    # NOTE: background_normal="" made buttons render WHITE with invisible text on Android.
    # Use Kivy's default button texture tinted by background_color instead.
    def __init__(self, bg=(0.1, 0.6, 0.3, 1), **kw):
        super().__init__(background_color=bg, border=(0, 0, 0, 0),
                         font_size=34, bold=True, color=(1, 1, 1, 1), **kw)
        self.bg = bg

from kivy.uix.textinput import TextInput
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView

class SettingsScreen(BoxLayout):
    def __init__(self, ui, **kw):
        super().__init__(orientation="vertical", padding=12, spacing=8, **kw)
        self.ui = ui
        scroll = ScrollView()
        col = BoxLayout(orientation="vertical", spacing=10, padding=6, size_hint_y=None)
        col.bind(minimum_height=col.setter("height"))
        scroll.add_widget(col)
        self.add_widget(scroll)
        FF = fa_font()
        def get_params(rid):
            for r in ui.rules:
                if r["id"] == rid:
                    return r["params"]
            return {}
        def title(t):
            w = Label(text=t, size_hint_y=None, height=54, font_size=32, bold=True, color=(1,0.85,0.35,1), font_name=FF, halign="right", valign="middle", text_size=(None,54))
            col.add_widget(w)
            return w
        def hint(t):
            w = Label(text=t, size_hint_y=None, height=46, font_size=24, color=(0.75,0.85,1,1), font_name=FF, halign="right", valign="middle", text_size=(None,40))
            col.add_widget(w)
            return w
        def field(txt, h, hint_text=""):
            w = TextInput(text=txt, hint_text=hint_text, multiline=(h>60), size_hint_y=None, height=h, font_size=29, font_name=FF, background_color=(1,1,1,1), foreground_color=(0,0,0,1), padding=(16,18,16,18))
            col.add_widget(w)
            def _focus(inst, focused, _scroll=scroll, _col=col):
                if focused:
                    from kivy.clock import Clock
                    def _go(dt):
                        try: _scroll.scroll_to(inst.parent or inst)
                        except Exception: pass
                    Clock.schedule_once(_go, 0.25)
            w.bind(focus=_focus)
            return w
        w0 = Label(text="LIMITS - SETUP YOUR RULES V11", size_hint_y=None, height=58, font_size=30, bold=True, color=(0.4,0.85,1,1))
        col.add_widget(w0)
        title("1) NEVER BUY - symbols")
        hint("hyphen between symbols - example: Foolad - Femelli")
        self.in_nobuy = field(" - ".join(get_params("no_buy_list").get("symbols", [])), 96, "Symbol1 - Symbol2")
        title("2) NEVER SELL - symbols")
        hint("hyphen between symbols - example: Shabandar - Shetran")
        self.in_nosell = field(" - ".join(get_params("no_sell_list").get("symbols", [])), 96, "Symbol1 - Symbol2")
        title("3) MINIMUM qty to KEEP")
        hint("one per line: SYMBOL-qty - example: Shabandar-1000")
        mh = get_params("min_holdings").get("symbols", {})
        txt = "\n".join("%s-%s" % (k, v) for k, v in mh.items())
        self.in_min = field(txt, 140, "Shabandar-1000")
        title("4) CASH NOW (rial)")
        hint("your buying power in EasyTrader - digits only")
        bp = self.ui.state.get("buying_power", 0)
        self.in_bp = field(str(bp) if bp else "", 96, "e.g. 100000000")
        title("5) MAX % PER SYMBOL")
        hint("default 40 = max 40% in ONE symbol")
        mp = self.ui.state.get("max_per_pct", 40)
        self.in_mp = field(str(mp), 96, "40")
        title("6) MY HOLDINGS")
        hint("one per line: SYMBOL-qty-buyprice (rial)")
        hint("example: Shabandar-5000-14000")
        self.in_hold = field(self.ui.state.get("holdings_text",""), 150, "Shabandar-5000-14000")
        hint("type symbols in Persian keyboard - digits OK")
        b = RoundedButton(bg=(0.10,0.32,0.85,1), text="SAVE LIMITS", size_hint_y=None, height=140)
        b.bind(on_press=self.do_save)
        col.add_widget(b)
        b2 = RoundedButton(bg=(0.35,0.35,0.40,1), text="BACK - no save", size_hint_y=None, height=120)
        b2.bind(on_press=lambda x: self.ui.show_main())
        col.add_widget(b2)
    def do_save(self, _):
        def parse_list(s):
            s = s.replace("\u060c", ",")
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
        hold = {}
        for line in self.in_hold.text.splitlines():
            parts = line.strip().replace(":", "-").split("-")
            if len(parts) == 3:
                try: hold[normalize_symbol(parts[0])] = [int(fa_digits(parts[1].strip())), int(fa_digits(parts[2].strip()))]
                except Exception: pass
        self.ui.state["holdings"] = hold
        self.ui.state["holdings_text"] = self.in_hold.text
        try: self.ui.state["buying_power"] = int(fa_digits(self.in_bp.text.strip() or "0"))
        except Exception: self.ui.state["buying_power"] = 0
        try: self.ui.state["max_per_pct"] = float(fa_digits(self.in_mp.text.strip() or "40"))
        except Exception: self.ui.state["max_per_pct"] = 40.0
        save(STATE_FILE, self.ui.state)
        save(RULES_FILE, self.ui.rules)
        self.ui.engine = TasnimEngine(self.ui.rules)
        self.ui.show_main()
        self.ui.say("Limits saved. Now press START ROBOT.")

class TasnimUI(BoxLayout):
    def __init__(self, **kw):
        super().__init__(orientation="vertical", **kw)
        self.running = False
        self.rules = load(RULES_FILE, DEFAULT_RULES)
        self.state = load(STATE_FILE, {"today_trades": {}})
        self.engine = TasnimEngine(self.rules)
        scroll = ScrollView()
        self._main_scroll = scroll
        col = BoxLayout(orientation="vertical", padding=16, spacing=14, size_hint_y=None)
        col.bind(minimum_height=col.setter("height"))
        scroll.add_widget(col)
        self.add_widget(scroll)
        self._col = col
        title = Label(text="TASNIM ROBOT V11", font_size=34, bold=True, size_hint_y=None, height=56, color=(0.4,0.8,1,1))
        self.lbl = Label(text="STOPPED", font_size=30, bold=True, size_hint_y=None, height=50, color=(1,0.45,0.45,1))
        self.log = Label(text="Rules active: %d\nPress SCAN TASNIM SIGNALS" % len(self.rules), font_size=19, size_hint_y=None, height=320, color=(0.9,0.95,1,1), halign="left", valign="top", text_size=(Window.width-48, 320))
        col.add_widget(title); col.add_widget(self.lbl); col.add_widget(self.log)
        for txt, bg, fn in [
            ("LIMITS (setup before start)", (0.45,0.30,0.75,1), lambda x: self.show_settings()),
            ("START ROBOT", (0.08,0.55,0.28,1), self.start),
            ("SCAN TASNIM SIGNALS", (0.85,0.55,0.10,1), lambda x: self.scan()),
            ("OPEN EASYTRADER", (0.10,0.32,0.85,1), lambda x: self.say(open_easytrader())),
            ("STOP ROBOT", (0.78,0.16,0.16,1), self.stop)]:
            b = RoundedButton(bg=bg, text=txt, size_hint_y=None, height=105)
            b.bind(on_press=fn)
            col.add_widget(b)
        foot = Label(text="Setup LIMITS first, then SCAN", font_size=16, size_hint_y=None, height=36, color=(0.6,0.7,0.85,1))
        col.add_widget(foot)
    def show_settings(self):
        self.clear_widgets()
        self.add_widget(SettingsScreen(self))
    def show_main(self):
        self.clear_widgets()
        self.rules = load(RULES_FILE, self.rules)
        self.state = load(STATE_FILE, self.state)
        self.engine = TasnimEngine(self.rules)
        self.add_widget(self._main_scroll)
    def scan(self, *_a):
        try:
            self.say("SCANNING TASNIM...")
            from kivy.clock import Clock
            Clock.schedule_once(lambda dt: self._scan_now(), 0.1)
        except Exception as e:
            self.say("SCAN ERROR: %r" % (e,))
    def _scan_now(self):
        try:
            sigs = compute_orders(self.state.get("holdings", {}), self.rules, self.state.get("buying_power", 0), self.state.get("max_per_pct", 40.0))
            self.say("TASNIM ORDERS:\n" + "\n".join(str(x) for x in sigs))
        except Exception as e:
            self.say("SCAN ERROR: %r" % (e,))
    def say(self, msg):
        self.log.text = msg
        self.log.font_size = 19 if len(msg) > 45 else 22
        self.log.text_size = (Window.width-48, 320)
    def start(self, _):
        self.running = True
        self.lbl.text = "ACTIVE"
        self.lbl.color = (0.35,1,0.5,1)
        self._scan_now()
        try:
            self.say(self.log.text + "\n" + open_easytrader())
        except Exception as e:
            self.say(self.log.text + "\nEASYTRADER ERROR: %r" % (e,))
    def stop(self, _):
        self.running = False
        self.lbl.text = "STOPPED"
        self.lbl.color = (1,0.45,0.45,1)
        self.say("Stopped. EasyTrader left open.")

class TasnimApp(App):
    def build(self):
        Window.clearcolor = (0.04, 0.07, 0.13, 1)
        try: Window.softinput_mode = "below_target"
        except Exception: pass
        if not os.path.exists(RULES_FILE):
            save(RULES_FILE, DEFAULT_RULES)
        return TasnimUI()

if __name__ == "__main__":
    TasnimApp().run()
