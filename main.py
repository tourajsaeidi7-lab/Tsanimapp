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
    {"id": "daily_limit", "name": "Per symbol per day: max orders 5", "enabled": True,
     "params": {"max_orders": 5}},
    {"id": "loss_stop", "name": "Loss > 10%: stop trading symbol", "enabled": True,
     "params": {"loss_pct": 10}},
    {"id": "trailing_stop", "name": "Trailing stop: activate at 15%, callback 3%", "enabled": True,
     "params": {"activate_pct": 15, "callback_pct": 3}},
]

def load(f, default):
    try:
        if os.path.exists(f):
            with open(f, "r", encoding="utf-8") as file:
                return json.load(file)
    except Exception:
        pass
    return default

def save(f, data):
    try:
        with open(f, "w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, indent=2)
    except Exception:
        pass

class TasnimUI(BoxLayout):
    def __init__(self, **kwargs):
        super(TasnimUI, self).__init__(**kwargs)
        self.orientation = 'vertical'
        self.padding = 15
        self.spacing = 15

        # Header Title
        self.add_widget(Label(
            text="TASNIM TRADING ROBOT",
            font_size=24,
            size_hint_y=None,
            height=50,
            color=(0.1, 0.8, 0.9, 1)
        ))

        # Status Label
        self.status_label = Label(
            text="Status: Ready / Idle",
            font_size=20,
            size_hint_y=None,
            height=40,
            color=(0.8, 0.8, 0.8, 1)
        )
        self.add_widget(self.status_label)

        # EasyTrader Status
        self.et_status_label = Label(
            text="EasyTrader: Checking...",
            font_size=20,
            size_hint_y=None,
            height=40,
            color=(1, 0.6, 0.2, 1)
        )
        self.add_widget(self.et_status_label)

        # Open EasyTrader Button
        self.btn_et = Button(
            text="OPEN EASYTRADER",
            font_size=22,
            size_hint_y=None,
            height=65,
            background_color=(0.2, 0.6, 0.9, 1)
        )
        self.btn_et.bind(on_press=self.open_easytrader)
        self.add_widget(self.btn_et)

        # Start Robot Button
        self.btn_robot = Button(
            text="START ROBOT",
            font_size=22,
            size_hint_y=None,
            height=65,
            background_color=(0.2, 0.8, 0.3, 1)
        )
        self.btn_robot.bind(on_press=self.toggle_robot)
        self.add_widget(self.btn_robot)

        # Rules / Logs Area
        self.rules_label = Label(
            text="Active Rules Loaded: " + str(len(load(RULES_FILE, DEFAULT_RULES))),
            font_size=20,
            color=(0.9, 0.9, 0.9, 1)
        )
        self.add_widget(self.rules_label)

        self.robot_running = False
        self.check_easytrader_installed()

    def check_easytrader_installed(self):
        if platform == 'android':
            try:
                from jnius import autoclass
                PythonActivity = autoclass('org.kivy.android.PythonActivity')
                context = PythonActivity.mActivity
                pm = context.getPackageManager()
                
                # Check known package candidates
                packages = [
                    "ir.easytrader.orbis.m.twa",
                    "ir.easytrader.orbis",
                    "com.easytrader.app"
                ]
                found = False
                for pkg in packages:
                    try:
                        pm.getPackageInfo(pkg, 0)
                        found = True
                        break
                    except Exception:
                        continue
                
                if found:
                    self.et_status_label.text = "EasyTrader: Installed & Ready"
                    self.et_status_label.color = (0.2, 0.9, 0.3, 1)
                else:
                    self.et_status_label.text = "EasyTrader: Not Found (Will use web fallback)"
                    self.et_status_label.color = (0.9, 0.4, 0.2, 1)
            except Exception as e:
                self.et_status_label.text = "EasyTrader: Status Check Error"
        else:
            self.et_status_label.text = "EasyTrader: Desktop Simulation Mode"

    def open_easytrader(self, instance):
        if platform == 'android':
            try:
                from jnius import autoclass
                PythonActivity = autoclass('org.kivy.android.PythonActivity')
                Intent = autoclass('android.content.Intent')
                Uri = autoclass('android.net.Uri')
                context = PythonActivity.mActivity
                pm = context.getPackageManager()

                packages = [
                    "ir.easytrader.orbis.m.twa",
                    "ir.easytrader.orbis",
                    "com.easytrader.app"
                ]
                
                intent = None
                for pkg in packages:
                    try:
                        intent = pm.getLaunchIntentForPackage(pkg)
                        if intent:
                            break
                    except Exception:
                        continue

                if not intent:
                    # Fallback generic intent
                    intent = Intent(Intent.ACTION_VIEW, Uri.parse("https://easytrader.ir"))
                
                intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                context.startActivity(intent)
                self.status_label.text = "Status: EasyTrader Launched"
            except Exception as e:
                self.status_label.text = "Status: Launch Failed (" + str(e)[:20] + ")"
        else:
            self.status_label.text = "Status: EasyTrader (Desktop Sim)"

    def toggle_robot(self, instance):
        self.robot_running = not self.robot_running
        if self.robot_running:
            self.btn_robot.text = "STOP ROBOT"
            self.btn_robot.background_color = (0.9, 0.2, 0.2, 1)
            self.status_label.text = "Status: Robot Running..."
        else:
            self.btn_robot.text = "START ROBOT"
            self.btn_robot.background_color = (0.2, 0.8, 0.3, 1)
            self.status_label.text = "Status: Robot Stopped"

class TasnimApp(App):
    def build(self):
        Window.softinput_mode = "resize"
        try:
            if not os.path.exists(STATE_FILE):
                save(STATE_FILE, {"status": "idle", "last_target": None})
        except Exception:
            pass
        if not os.path.exists(RULES_FILE):
            save(RULES_FILE, DEFAULT_RULES)
        return TasnimUI()

if __name__ == "__main__":
    TasnimApp().run()
