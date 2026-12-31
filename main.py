import threading
import time
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.utils import platform

PYTHON_ANDROID = (platform == 'android')

if PYTHON_ANDROID:
    try:
        from jnius import autoclass
        PythonActivity = autoclass('org.kivy.android.PythonActivity')
        Intent = autoclass('android.content.Intent')
    except Exception:
        PYTHON_ANDROID = False

class TasnimRootLayout(BoxLayout):
    def __init__(self, **kwargs):
        super(TasnimRootLayout, self).__init__(**kwargs)
        self.orientation = 'vertical'
        self.padding = 20
        self.spacing = 15

        self.robot_running = False

        # Title
        self.add_widget(Label(text="سیستم معاملاتی تسنیم", font_size='22sp', size_hint_y=None, height=50))

        # Status
        self.status_label = Label(text="وضعیت: متوقف", font_size='16sp', size_hint_y=None, height=40)
        self.add_widget(self.status_label)

        # No Buy Input
        self.add_widget(Label(text="نمادهای ممنوع خرید (با - جدا کنید):", size_hint_y=None, height=30))
        self.no_buy_input = TextInput(text="", size_hint_y=None, height=40)
        self.add_widget(self.no_buy_input)

        # No Sell Input
        self.add_widget(Label(text="نمادهای ممنوع فروش (با - جدا کنید):", size_hint_y=None, height=30))
        self.no_sell_input = TextInput(text="", size_hint_y=None, height=40)
        self.add_widget(self.no_sell_input)

        # Min Holdings Input
        self.add_widget(Label(text="حداقل نگهداری (نماد-تعداد):", size_hint_y=None, height=30))
        self.min_holdings_input = TextInput(text="", size_hint_y=None, height=40)
        self.add_widget(self.min_holdings_input)

        # START Button
        self.start_btn = Button(text="شروع ربات (START)", background_color=(0, 0.7, 0, 1), size_hint_y=None, height=50)
        self.start_btn.bind(on_press=self.start_robot)
        self.add_widget(self.start_btn)

        # OPEN EASYTRADER Button
        self.open_btn = Button(text="باز کردن ایزی تریدر (OPEN)", background_color=(0, 0.4, 0.8, 1), size_hint_y=None, height=50)
        self.open_btn.bind(on_press=self.open_easytrader)
        self.add_widget(self.open_btn)

        # STOP Button
        self.stop_btn = Button(text="توقف ربات (STOP)", background_color=(0.8, 0, 0, 1), size_hint_y=None, height=50)
        self.stop_btn.bind(on_press=self.stop_robot)
        self.add_widget(self.stop_btn)

    def normalize_text(self, text):
        if not text:
            return ""
        return text.strip()

    def start_robot(self, instance):
        if self.robot_running:
            return

        raw_no_buy = self.no_buy_input.text.split('-')
        no_buy = [self.normalize_text(x) for x in raw_no_buy if x.strip()]

        raw_no_sell = self.no_sell_input.text.split('-')
        no_sell = [self.normalize_text(x) for x in raw_no_sell if x.strip()]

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
            intent = pm.getLaunchIntentForPackage("ir.ofogh.easytrader")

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
