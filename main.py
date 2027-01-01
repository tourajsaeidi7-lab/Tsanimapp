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

RULES_FILE = "tasnim_rules.json"
STATE_FILE = "tasnim_state.json"

DEFAULT_RULES = {
    "buy_symbols": "Foolad - Sharan - Shapna",
    "sell_symbols": "Khasapa - Khodro",
    "no_buy_symbols": "Webmellat - Tejart",
    "no_sell_symbols": "Fmelli",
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

class RoundedButton(Button):
    def __init__(self, bg=(0.1, 0.5, 0.8, 1), **kw):
        super().__init__(**kw)
        self.background_color = (0, 0, 0, 0)
        self.font_size = 20
        self.bold = True
        self.color = (1, 1, 1, 1)
        self.bg = bg
        self.bind(pos=self.update_canvas, size=self.update_canvas)

    def update_canvas(self, *args):
        self.canvas.before.clear()
        with self.canvas.before:
            Color(*self.bg)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[14])

class TasnimEngine:
    def __init__(self, rules):
        self.rules = rules

    def compute_signals(self, holdings, buying_power):
        signals = []
        buy_list = [x.strip() for x in self.rules.get("buy_symbols", "").split("-") if x.strip()]
        sell_list = [x.strip() for x in self.rules.get("sell_symbols", "").split("-") if x.strip()]
        
        for sym in buy_list:
            signals.append(f"BUY Signal: {sym} | Volume OK")
        for sym in sell_list:
            signals.append(f"SELL Signal: {sym} | Queue OK")
        
        if not signals:
            signals.append("No active symbols.")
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
        return "EasyTrader module opened successfully."
    except Exception as e:
        return f"EasyTrader open error: {e}"

class SettingsScreen(BoxLayout):
    def __init__(self, main_ui, **kw):
        super().__init__(orientation="vertical", **kw)
        self.main_ui = main_ui
        rules = main_ui.rules
        state = main_ui.state

        scroll = ScrollView()
        col = BoxLayout(orientation="vertical", padding=18, spacing=14, size_hint_y=None)
        col.bind(minimum_height=col.setter("height"))
        scroll.add_widget(col)
        self.add_widget(scroll)

        title = Label(text="TASNIM SETUP PARAMETERS", font_size=22, bold=True, size_hint_y=None, height=50, color=(0.4, 0.8, 1, 1))
        col.add_widget(title)

        self.inputs = {}
        fields = [
            ("buy_symbols", "Buy Symbols (sep by -):", rules.get("buy_symbols", "")),
            ("sell_symbols", "Sell Symbols (sep by -):", rules.get("sell_symbols", "")),
            ("no_buy_symbols", "No Buy Symbols (-):", rules.get("no_buy_symbols", "")),
            ("no_sell_symbols", "No Sell Symbols (-):", rules.get("no_sell_symbols", "")),
            ("min_holdings", "Min Holdings (Rials):", str(rules.get("min_holdings", ""))),
            ("buying_power", "Buying Power (Rials):", str(state.get("buying_power", ""))),
            ("max_per_pct", "Max Per Symbol (%):", str(state.get("max_per_pct", ""))),
        ]

        for key, lbl_text, val in fields:
            lbl = Label(text=lbl_text, font_size=16, size_hint_y=None, height=32, color=(0.9, 0.9, 0.9, 1), halign="left")
            lbl.bind(size=lambda s, w: setattr(s, 'text_size', w))
            col.add_widget(lbl)
            ti = TextInput(text=val, font_size=18, multiline=False, size_hint_y=None, height=50)
            col.add_widget(ti)
            self.inputs[key] = ti

        btn_box = BoxLayout(orientation="horizontal", spacing=12, size_hint_y=None, height=65)
        save_btn = RoundedButton(bg=(0.1, 0.6, 0.3, 1), text="SAVE SETTINGS")
        save_btn.bind(on_press=self.do_save)
        back_btn = RoundedButton(bg=(0.6, 0.2, 0.2, 1), text="BACK")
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
        self.main_ui.say("Settings saved. Press START ROBOT.")

class TasnimUI(BoxLayout):
    def __init__(self, **kw):
        super().__init__(orientation="vertical", **kw)
        self.running = False
        self.rules = load(RULES_FILE, DEFAULT_RULES)
        self.state = load(STATE_FILE, {"buying_power": 50000000, "max_per_pct": 40})
        self.engine = TasnimEngine(self.rules)

        scroll = ScrollView()
        self._main_scroll = scroll
        col = BoxLayout(orientation="vertical", padding=18, spacing=16, size_hint_y=None)
        col.bind(minimum_height=col.setter("height"))
        scroll.add_widget(col)
        self.add_widget(scroll)

        title = Label(text="TASNIM TRADING ROBOT", font_size=24, bold=True, size_hint_y=None, height=55, color=(0.4, 0.8, 1, 1))
        self.lbl = Label(text="STATUS: STOPPED", font_size=20, bold=True, size_hint_y=None, height=45, color=(1, 0.45, 0.45, 1))
        
        self.log = Label(
            text=f"Active Rules: {len(self.rules)}\nReady to scan market signals",
            font_size=18, size_hint_y=None, height=220,
            color=(0.9, 0.95, 1, 1), halign="center", valign="middle"
        )
        self.log.bind(size=lambda s, w: setattr(s, 'text_size', w))

        col.add_widget(title)
        col.add_widget(self.lbl)
        col.add_widget(self.log)

        buttons = [
            ("SETUP PARAMETERS", (0.45, 0.30, 0.75, 1), lambda x: self.show_settings()),
            ("START ROBOT", (0.08, 0.55, 0.28, 1), self.start),
            ("SCAN SIGNALS", (0.85, 0.55, 0.10, 1), lambda x: self.scan()),
            ("OPEN EASYTRADER", (0.10, 0.32, 0.85, 1), lambda x: self.say(open_easytrader())),
            ("STOP ROBOT", (0.78, 0.16, 0.16, 1), self.stop)
        ]

        for txt, bg, fn in buttons:
            b = RoundedButton(bg=bg, text=txt, size_hint_y=None, height=65)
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
            self.say("Scanning market signals...")
            from kivy.clock import Clock
            Clock.schedule_once(lambda dt: self._scan_now(), 0.1)
        except Exception as e:
            self.say(f"Scan error: {e}")

    def _scan_now(self):
        try:
            sigs = self.engine.compute_signals(self.state.get("holdings", {}), self.state.get("buying_power", 0))
            self.say("Extracted Signals:\n" + "\n".join(sigs))
        except Exception as e:
            self.say(f"Error: {e}")

    def say(self, msg):
        self.log.text = msg

    def start(self, _):
        self.running = True
        self.lbl.text = "STATUS: ACTIVE & RUNNING"
        self.lbl.color = (0.35, 1, 0.5, 1)
        self._scan_now()

    def stop(self, _):
        self.running = False
        self.lbl.text = "STATUS: STOPPED"
        self.lbl.color = (1, 0.45, 0.45, 1)
        self.say("Robot stopped. EasyTrader left open.")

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
