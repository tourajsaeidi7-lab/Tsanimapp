import json
import os
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.textinput import TextInput
from kivy.clock import Clock
from kivy.core.window import Window

# تنظیم حالت resize برای جلوگیری از پوشانده شدن فیلدها توسط کیبورد روی اندروید
Window.softinput_mode = "resize"

# بررسی محیط اندروید برای ایمپورت ماژول‌های جاوا
try:
    from jnius import autoclass
    from android import activity
    PYTHON_ANDROID = True
except ImportError:
    PYTHON_ANDROID = False

RULES_FILE = "tasnim_rules.json"
STATE_FILE = "tasnim_state.json"

class TasnimDashboard(BoxLayout):
    def __init__(self, **kwargs):
        super(TasnimDashboard, self).__init__(**kwargs)
        self.orientation = 'vertical'
        self.padding = 20
        self.spacing = 15

        # عنوان اصلی با فونت درشت و استاندارد (بدون نیاز به فونت فارسی سفارشی جهت جلوگیری از خطای کاراکتر مربعی)
        self.add_widget(Label(
            text="TASNIM TRADING ROBOT",
            font_size=24,
            bold=True,
            size_hint_y=None,
            height=50,
            halign='center',
            valign='middle'
        ))

        # لیبل وضعیت
        self.status_label = Label(
            text="STATUS: STOPPED",
            font_size=20,
            size_hint_y=None,
            height=40,
            color=(1, 0.3, 0.3, 1)
        )
        self.add_widget(self.status_label)

        # اسکرول‌ویو برای دکمه‌ها و محتوا جهت اسکرول روان
        scroll = ScrollView(size_hint=(1, 1))
        content_layout = BoxLayout(orientation='vertical', size_hint_y=None, spacing=15)
        content_layout.bind(minimum_height=content_layout.setter('height'))

        # دکمه‌های اصلی برنامه با فونت خوانا و اندازه استاندارد
        btn_setup = Button(text="SETUP PARAMETERS", font_size=20, size_hint_y=None, height=65, background_color=(0.3, 0.2, 0.6, 1))
        btn_setup.bind(on_press=self.setup_parameters)
        content_layout.add_widget(btn_setup)

        btn_start = Button(text="START ROBOT", font_size=20, size_hint_y=None, height=65, background_color=(0.1, 0.6, 0.2, 1))
        btn_start.bind(on_press=self.start_robot)
        content_layout.add_widget(btn_start)

        btn_scan = Button(text="SCAN SIGNALS", font_size=20, size_hint_y=None, height=65, background_color=(0.8, 0.5, 0.1, 1))
        btn_scan.bind(on_press=self.scan_signals)
        content_layout.add_widget(btn_scan)

        btn_easytrader = Button(text="OPEN EASYTRADER", font_size=20, size_hint_y=None, height=65, background_color=(0.1, 0.3, 0.8, 1))
        btn_easytrader.bind(on_press=self.open_easytrader)
        content_layout.add_widget(btn_easytrader)

        btn_stop = Button(text="STOP ROBOT", font_size=20, size_hint_y=None, height=65, background_color=(0.8, 0.2, 0.2, 1))
        btn_stop.bind(on_press=self.stop_robot)
        content_layout.add_widget(btn_stop)

        scroll.add_widget(content_layout)
        self.add_widget(scroll)

        self.load_state()

    def start_robot(self, instance):
        self.status_label.text = "STATUS: RUNNING"
        self.status_label.color = (0.2, 1, 0.2, 1)
        self.save_state("RUNNING")

    def stop_robot(self, instance):
        self.status_label.text = "STATUS: STOPPED"
        self.status_label.color = (1, 0.3, 0.3, 1)
        self.save_state("STOPPED")

    def scan_signals(self, instance):
        self.status_label.text = "STATUS: SCANNING SIGNALS..."
        Clock.schedule_once(lambda dt: setattr(self.status_label, 'text', 'STATUS: SCAN COMPLETE'), 2)

    def open_easytrader(self, instance):
        """متد کاملاً ایمن برای باز کردن ایزی‌تریدر بدون ریسک کرش ActivityNotFoundException"""
        if PYTHON_ANDROID:
            try:
                PythonActivity = autoclass('org.kivy.android.PythonActivity')
                currentActivity = PythonActivity.mActivity
                
                Intent = autoclass('android.content.Intent')
                Uri = autoclass('android.net.Uri')
                package_manager = currentActivity.getPackageManager()
                
                # تلاش برای باز کردن با پکیج‌نیم رایج ایزی‌تریدر
                try:
                    intent = package_manager.getLaunchIntentForPackage("com.mofid.easytrader")
                    if intent:
                        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                        currentActivity.startActivity(intent)
                        self.status_label.text = "STATUS: EASYTRADER OPENED"
                        return
                except Exception:
                    pass

                # روش جایگزین با Uri Scheme
                uri = Uri.parse("easytrader://")
                intent = Intent(Intent.ACTION_VIEW, uri)
                intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                
                if intent.resolveActivity(package_manager) is not None:
                    currentActivity.startActivity(intent)
                    self.status_label.text = "STATUS: EASYTRADER OPENED"
                else:
                    self.show_popup("Notice", "EasyTrader app not installed or URI not supported.")
                    self.status_label.text = "STATUS: EASYTRADER NOT FOUND"
            except Exception as e:
                print(f"EasyTrader open error: {e}")
                self.show_popup("Error", "Could not open EasyTrader safely.")
                self.status_label.text = "STATUS: EASYTRADER ERROR"
        else:
            # حالت تست روی دسکتاپ
            self.status_label.text = "STATUS: MOCK EASYTRADER OPENED"

    def setup_parameters(self, instance):
        content = BoxLayout(orientation='vertical', padding=10, spacing=10)
        txt_input = TextInput(text=self.load_rules(), font_size=18, multiline=True)
        content.add_widget(txt_input)

        btn_layout = BoxLayout(size_hint_y=None, height=50, spacing=10)
        btn_save = Button(text="SAVE", font_size=16, background_color=(0.1, 0.6, 0.2, 1))
        btn_close = Button(text="CLOSE", font_size=16, background_color=(0.6, 0.2, 0.2, 1))
        
        popup = Popup(title="SETUP PARAMETERS", content=content, size_hint=(0.9, 0.9))

        def save_rules(btn):
            try:
                with open(RULES_FILE, "w", encoding="utf-8") as f:
                    f.write(txt_input.text)
                self.status_label.text = "STATUS: RULES SAVED"
            except Exception as ex:
                self.status_label.text = "STATUS: SAVE FAILED"
            popup.dismiss()

        btn_save.bind(on_press=save_rules)
        btn_close.bind(on_press=popup.dismiss)
        
        btn_layout.add_widget(btn_save)
        btn_layout.add_widget(btn_close)
        content.add_widget(btn_layout)

        popup.open()

    def show_popup(self, title, message):
        content = BoxLayout(orientation='vertical', padding=15, spacing=10)
        content.add_widget(Label(text=message, font_size=16))
        btn = Button(text="OK", size_hint_y=None, height=45, font_size=18)
        popup = Popup(title=title, content=content, size_hint=(0.8, 0.4))
        btn.bind(on_press=popup.dismiss)
        content.add_widget(btn)
        popup.open()

    def save_state(self, status):
        try:
            with open(STATE_FILE, "w", encoding="utf-8") as f:
                json.dump({"status": status}, f)
        except Exception:
            pass

    def load_state(self):
        if os.path.exists(STATE_FILE):
            try:
                with open(STATE_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if data.get("status") == "RUNNING":
                        self.status_label.text = "STATUS: RUNNING"
                        self.status_label.color = (0.2, 1, 0.2, 1)
            except Exception:
                pass

    def load_rules(self):
        if os.path.exists(RULES_FILE):
            try:
                with open(RULES_FILE, "r", encoding="utf-8") as f:
                    return f.read()
            except Exception:
                return "{}"
        return "{\n  \"max_loss_percent\": 2.0,\n  \"target_profit_percent\": 5.0\n}"

class TasnimApp(App):
    def build(self):
        return TasnimDashboard()

if __name__ == '__main__':
    TasnimApp().run()
