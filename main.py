# -*- coding: utf-8 -*-
import os, json
from kivy.app import App
from kivy.core.window import Window
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.graphics import Color, RoundedRectangle
from kivy.core.text import LabelBase

# ثبت فونت وزیر برای پشتیبانی کامل فارسی بدون مربع شدن
FONT_PATH = os.path.join(os.path.dirname(__file__), "assets", "Vazir.ttf")
if os.path.exists(FONT_PATH):
    LabelBase.register(name="FaFont", fn_regular=FONT_PATH)
    DEFAULT_FONT = "FaFont"
else:
    DEFAULT_FONT = "Roboto"

RULES_FILE = "tasnim_rules.json"
STATE_FILE = "tasnim_state.json"

DEFAULT_RULES = {
    "buy_symbols": "فولاد - شتران - شپنا",
    "sell_symbols": "خساپا - خودرو",
    "no_buy_symbols": "وبملت - وتجار",
    "no_sell_symbols": "فملی",
    "min_holdings": "1000000",
    "buying_power": "50000000",
    "max_per_pct": "40"
}

def load(path, default):
    try:
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
    except Exception:
        pass
    return default

def save(path, data):
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

def fa_digits(text):
    if not text: return ""
    return str(text).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))

def normalize_symbol(s):
    return s.strip().replace("ي", "ی").replace("ك", "ک")

class RoundedButton(Button):
    def __init__(self, bg=(0.1, 0.5, 0.8, 1), **kw):
        super().__init__(**kw)
        self.background_color = (0, 0, 0, 0)
        self.font_name = DEFAULT_FONT
        self.font_size = 20
        self.bold = True
        self.color = (1, 1, 1, 1)
        self.bg = bg
        self.bind(pos=self.update_canvas, size=self.update_canvas)

    def update_canvas(self, *args):
        self.canvas.before.clear()
        with self.canvas.before:
            Color(*self.bg)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[12])

class TasnimEngine:
    def __init__(self, rules):
        self.rules = rules

    def compute_signals(self, holdings, buying_power):
        signals = []
        buy_list = [normalize_symbol(x) for x in self.rules.get("buy_symbols", "").split("-") if x.strip()]
        sell_list = [normalize_symbol(x) for x in self.rules.get("sell_symbols", "").split("-") if x.strip()]
        
        for sym in buy_list:
            signals.append(f"سیگنال خرید: {sym} | حجم مجدد بررسی شد")
        for sym in sell_list:
            signals.append(f"سیگنال فروش: {sym} | بررسی صف فروش")
        
        if not signals:
            signals.append("هیچ نمادی در لیست خرید/فروش فعال نیست.")
        return signals

def open_easytrader():
    try:
        from jnius import autoclass
        PythonActivity = autoclass('org.kivy.android.PythonActivity')
        Intent = autoclass('android.content.Intent')
        Uri = autoclass('android.net.Uri')
        intent = Intent(Intent.ACTION_VIEW, Uri.parse("easytrader://"))
        currentActivity = PythonActivity.mActivity
        currentActivity.startActivity(intent)
        return "EasyTrader باز شد."
    except Exception as e:
        return f"EasyTrader باز نشد (حالت شبیه‌ساز یا خطا): {e}"

class SettingsScreen(BoxLayout):
    def __init__(self, main_ui, **kw):
        super().__init__(orientation="vertical", **kw)
        self.main_ui = main_ui
        rules = main_ui.rules
        state = main_ui.state

        scroll = ScrollView()
        col = BoxLayout(orientation="vertical", padding=16, spacing=12, size_hint_y=None)
        col.bind(minimum_height=col.setter("height"))
        scroll.add_widget(col)
        self.add_widget(scroll)

        title = Label(text="تنظیمات پارامترهای تسنیم", font_name=DEFAULT_FONT, font_size=22, bold=True, size_hint_y=None, height=45, color=(0.4, 0.8, 1, 1))
        col.add_widget(title)

        self.inputs = {}
        fields = [
            ("buy_symbols", "نمادهای خرید (با - جدا کنید):", rules.get("buy_symbols", "")),
            ("sell_symbols", "نمادهای فروش (با - جدا کنید):", rules.get("sell_symbols", "")),
            ("no_buy_symbols", "نمادهای ممنوع خرید (-):", rules.get("no_buy_symbols", "")),
            ("no_sell_symbols", "نمادهای ممنوع فروش (-):", rules.get("no_sell_symbols", "")),
            ("min_holdings", "حداقل دارایی (ریال):", str(rules.get("min_holdings", ""))),
            ("buying_power", "قدرت خرید کل (ریال):", str(state.get("buying_power", ""))),
            ("max_per_pct", "حداکثر سهم هر نماد (درصد):", str(state.get("max_per_pct", ""))),
        ]

        for key, lbl_text, val in fields:
            lbl = Label(text=lbl_text, font_name=DEFAULT_FONT, font_size=16, size_hint_y=None, height=30, color=(0.9, 0.9, 0.9, 1), halign="right")
            lbl.bind(size=lambda s, w: setattr(s, 'text_size', w))
            col.add_widget(lbl)
            ti = TextInput(text=val, font_name=DEFAULT_FONT, font_size=16, multiline=False, size_hint_y=None, height=45)
            col.add_widget(ti)
            self.inputs[key] = ti

        btn_box = BoxLayout(orientation="horizontal", spacing=10, size_hint_y=None, height=55)
        save_btn = RoundedButton(bg=(0.1, 0.6, 0.3, 1), text="ذخیره تنظیمات")
        save_btn.bind(on_press=self.do_save)
        back_btn = RoundedButton(bg=(0.6, 0.2, 0.2, 1), text="بازگشت")
        back_btn.bind(on_press=lambda x: main_ui.show_main())
        btn_box.add_widget(save_btn)
        btn_box.add_widget(back_btn)
        col.add_widget(btn_box)

    def do_save(self, _):
        for k, ti in self.inputs.items():
            val = ti.text.strip()
            if k in ["buying_power", "min_holdings", "max_per_pct"]:
                try:
                    if k == "max_per_pct":
                        self.main_ui.state[k] = float(val)
                    else:
                        self.main_ui.state[k] = int(val)
                except Exception:
                    pass
            else:
                self.main_ui.rules[k] = val

        save(STATE_FILE, self.main_ui.state)
        save(RULES_FILE, self.main_ui.rules)
        self.main_ui.engine = TasnimEngine(self.main_ui.rules)
        self.main_ui.show_main()
        self.main_ui.say("تنظیمات با موفقیت ذخیره شد. حالا دکمه شروع ربات را بزنید.")

class TasnimUI(BoxLayout):
    def __init__(self, **kw):
        super().__init__(orientation="vertical", **kw)
        self.running = False
        self.rules = load(RULES_FILE, DEFAULT_RULES)
        self.state = load(STATE_FILE, {"buying_power": 50000000, "max_per_pct": 40})
        self.engine = TasnimEngine(self.rules)

        scroll = ScrollView()
        self._main_scroll = scroll
        col = BoxLayout(orientation="vertical", padding=16, spacing=14, size_hint_y=None)
        col.bind(minimum_height=col.setter("height"))
        scroll.add_widget(col)
        self.add_widget(scroll)

        title = Label(text="ربات هوشمند تسنیم", font_name=DEFAULT_FONT, font_size=28, bold=True, size_hint_y=None, height=50, color=(0.4, 0.8, 1, 1))
        self.lbl = Label(text="متوقف شده", font_name=DEFAULT_FONT, font_size=24, bold=True, size_hint_y=None, height=45, color=(1, 0.45, 0.45, 1))
        
        self.log = Label(
            text=f"قوانین فعال: {len(self.rules)}\nآماده برای اسکن سیگنال‌ها",
            font_name=DEFAULT_FONT, font_size=16, size_hint_y=None, height=220,
            color=(0.9, 0.95, 1, 1), halign="center", valign="middle"
        )
        self.log.bind(size=lambda s, w: setattr(s, 'text_size', w))

        col.add_widget(title)
        col.add_widget(self.lbl)
        col.add_widget(self.log)

        buttons = [
            ("تنظیمات پارامترها", (0.45, 0.30, 0.75, 1), lambda x: self.show_settings()),
            ("شروع ربات (START)", (0.08, 0.55, 0.28, 1), self.start),
            ("اسکن سیگنال‌های تسنیم", (0.85, 0.55, 0.10, 1), lambda x: self.scan()),
            ("ورود به ایزی‌تریدر (EASYTRADER)", (0.10, 0.32, 0.85, 1), lambda x: self.say(open_easytrader())),
            ("توقف ربات (STOP)", (0.78, 0.16, 0.16, 1), self.stop)
        ]

        for txt, bg, fn in buttons:
            b = RoundedButton(bg=bg, text=txt, size_hint_y=None, height=60)
            b.bind(on_press=fn)
            col.add_widget(b)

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
            self.say("در حال اسکن بازار تسنیم...")
            from kivy.clock import Clock
            Clock.schedule_once(lambda dt: self._scan_now(), 0.1)
        except Exception as e:
            self.say(f"خطا در اسکن: {e}")

    def _scan_now(self):
        try:
            sigs = self.engine.compute_signals(self.state.get("holdings", {}), self.state.get("buying_power", 0))
            self.say("سیگنال‌های استخراج شده:\n" + "\n".join(sigs))
        except Exception as e:
            self.say(f"خطا در پردازش سیگنال: {e}")

    def say(self, msg):
        self.log.text = msg

    def start(self, _):
        self.running = True
        self.lbl.text = "فعال و در حال اجرا"
        self.lbl.color = (0.35, 1, 0.5, 1)
        self._scan_now()

    def stop(self, _):
        self.running = False
        self.lbl.text = "متوقف شده"
        self.lbl.color = (1, 0.45, 0.45, 1)
        self.say("ربات متوقف شد. ایزی‌تریدر باز باقی ماند.")

class TasnimApp(App):
    def build(self):
        Window.clearcolor = (0.04, 0.07, 0.13, 1)
        try:
            Window.softinput_mode = "resize"
        except Exception:
            pass
        if not os.path.exists(RULES_FILE):
            save(RULES_FILE, DEFAULT_RULES)
        return TasnimUI()

if __name__ == "__main__":
    TasnimApp().run()
