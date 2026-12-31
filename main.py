from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView
from kivy.graphics import Color, RoundedRectangle
from kivy.clock import Clock
import threading
import time

try:
    from jnius import autoclass
    from android.runnable import run_on_ui_thread
    PYTHON_ANDROID = True
except Exception:
    PYTHON_ANDROID = False

if PYTHON_ANDROID:
    PythonActivity = autoclass('org.kivy.android.PythonActivity')
    Intent = autoclass('android.content.Intent')
    PackageManager = autoclass('android.content.pm.PackageManager')

class RoundedButton(Button):
    def __init__(self, bg_color, **kwargs):
        super(RoundedButton, self).__init__(**kwargs)
        self.background_color = (0, 0, 0, 0)
        self.bg_color = bg_color
        self.bind(pos=self.update_canvas, size=self.update_canvas)

    def update_canvas(self, *args):
        self.canvas.before.clear()
        with self.canvas.before:
            Color(*self.bg_color)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[20])

class TasnimRootLayout(BoxLayout):
    def __init__(self, **kwargs):
        super(TasnimRootLayout, self).__init__(**kwargs)
        self.orientation = 'vertical'
        self.padding = 20
        self.spacing = 15
        
        # Title
        self.title_label = Label(
            text="سیستم هوشمند تسنیم و ایزی‌تریدر",
            font_size='20sp',
            size_hint_y=None,
            height=50,
            halign='center',
            valign='middle'
        )
        self.title_label.bind(size=self.title_label.setter('text_size'))
        self.add_widget(self.title_label)
        
        # Limits Setup Section (Before Start)
        limits_label = Label(
            text="تنظیم محدودیت‌ها (با خط فاصله - جدا کنید، مثل: فولاد-خساپا)",
            font_size='14sp',
            size_hint_y=None,
            height=30
        )
        self.add_widget(limits_label)
        
        # No-Buy Input
        self.add_widget(Label(text="نمادهای ممنوع‌المعامله در خرید (NO-BUY):", size_hint_y=None, height=25, halign='right'))
        self.no_buy_input = TextInput(text="", multiline=False, size_hint_y=None, height=40)
        self.add_widget(self.no_buy_input)
        
        # No-Sell Input
        self.add_widget(Label(text="نمادهای ممنوع‌المعامله در فروش (NO-SELL):", size_hint_y=None, height=25, halign='right'))
        self.no_sell_input = TextInput(text="", multiline=False, size_hint_y=None, height=40)
        self.add_widget(self.no_sell_input)
        
        # Min Holdings Input
        self.add_widget(Label(text="حداقل تعداد نگهداری (مثل: فولاد-1000):", size_hint_y=None, height=25, halign='right'))
        self.min_holdings_input = TextInput(text="", multiline=False, size_hint_y=None, height=40)
        self.add_widget(self.min_holdings_input)

        # Status / Log Box
        self.status_label = Label(
            text="وضعیت: آماده تنظیم محدودیت‌ها و راه‌اندازی",
            font_size='14sp',
            halign='center',
            valign='middle'
        )
        self.status_label.bind(size=self.status_label.setter('text_size'))
        self.add_widget(self.status_label)

        # Action Buttons Layout
        btn_layout = BoxLayout(orientation='horizontal', size_hint_y=None, height=60, spacing=10)
        
        # START Button (Green)
        self.start_btn = RoundedButton(bg_color=[0.1, 0.7, 0.2, 1], text="START ROBOT", font_size='16sp')
        self.start_btn.bind(on_press=self.start_robot)
        btn_layout.add_widget(self.start_btn)
        
        # OPEN EASYTRADER Button (Blue)
        self.open_et_btn = RoundedButton(bg_color=[0.1, 0.4, 0.8, 1], text="OPEN EASYTRADER", font_size='16sp')
        self.open_et_btn.bind(on_press=self.open_easytrader)
        btn_layout.add_widget(self.open_et_btn)
        
        # STOP Button (Red)
        self.stop_btn = RoundedButton(bg_color=[0.8, 0.2, 0.1, 1], text="STOP ROBOT", font_size='16sp')
        self.stop_btn.bind(on_press=self.stop_robot)
        btn_layout.add_widget(self.stop_btn)
        
        self.add_widget(btn_layout)
        
        self.robot_running = False

    def normalize_text(self, text):
        if not text:
            return ""
        return text.replace('ك', 'ک').replace('ي', 'ی').strip()

    def start_robot(self, instance):
        if self.robot_running:
            self.status_label.text = "ربات در حال حاضر فعال است."
            return

        # Parse Limits
        no_buy = [self.normalize_text(x) for x in self.no_buy_input.text.split('-') if x.strip()]
        no_sell = [self.normalize_text(x) for x in self.no_sell_input.text.split('-') if x.strip()]
        
        min_holdings = {}
        raw_holdings = self.min_holdings_input.text.split('-')
        if len(raw_holdings) >= 2:
            for i in range(0, len(raw_holdings) - 1, 2):
                sym = self.normalize_text(raw_holdings[i])
                try:
                    qty = int(raw_holdings[i+1].strip())
                    min_holdings[sym] = qty
                except ValueError:
                    pass

        self.robot_running = True
        self.status_label.text = f"ربات شروع به کار کرد!\nخرید ممنوع: {no_buy}\nفروش ممنوع: {no_sell}\nحداقل نگهداری: {min_holdings}"
        
        # Background trading loop simulation
        threading.Thread(target=self._run_bot_loop, daemon=True).start()

    def _run_bot_loop(self):
        while self.robot_running:
            time.sleep(1)

    def stop_robot(self, instance):
        self.robot_running = False
        self.status_label.text = "وضعیت: ربات متوقف شد."

    def open_easytrader(self, instance):
        if not PYTHON_ANDROID:
        self.status_label.text = "شبیه‌ساز رایانه: ایزی‌تریدر تنها روی اندروید اجرا می‌شود."
            return
        
        try:
            current_activity = PythonActivity.mActivity
            pm = current_activity.getPackageManager()
            intent = pm.getLaunchIntentForPackage("ir.ofogh.easytrader") # or Mofid package intent
            if not intent:
                intent = Intent(Intent.ACTION_MAIN)
                intent.addCategory(Intent.CATEGORY_LAUNCHER)
                intent.setPackage("ir.ofogh.easytrader")
            
            if intent:
                intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                current_activity.startActivity(intent)
                self.status_label.text = "ایزی‌تریدر با موفقیت فراخوانی شد."
            else:
                self.status_label.text = "بسته ایزی‌تریدر یافت نشد."
        except Exception as e:
            self.status_label.text = f"خطا در باز کردن ایزی‌تریدر: {str(e)}"

class TasnimApp(App):
    def build(self):
        return TasnimRootLayout()

if __name__ == '__main__':
    TasnimApp().run()
