from kivy.app import App
from kivy.uix.scrollview import ScrollView
from kivy.uix.gridlayout import GridLayout
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.utils import platform

class TasnimRootLayout(ScrollView):
    def __init__(self, **kwargs):
        ScrollView.__init__(self, **kwargs)
        self.fill_viewport = True

        # Main container
        main_layout = GridLayout(cols=1, spacing=15, padding=20, size_hint_y=None)
        main_layout.bind(minimum_height=main_layout.setter('height'))

        # Title Header
        title_label = Label(
            text="TASNIM TRADING SYSTEM",
            font_size=20,
            bold=True,
            size_hint_y=None,
            height=50,
            color=(0.9, 0.9, 0.9, 1)
        )
        main_layout.add_widget(title_label)

        # Status Panel
        self.status_label = Label(
            text="Status: Ready (Awaiting Start)",
            font_size=14,
            size_hint_y=None,
            height=45,
            color=(0, 1, 0.5, 1)
        )
        main_layout.add_widget(self.status_label)

        # --- SETTINGS SECTION ---
        settings_header = Label(
            text="--- TRADING LIMITS & SETUP ---",
            font_size=14,
            bold=True,
            size_hint_y=None,
            height=35,
            color=(0.7, 0.7, 0.7, 1)
        )
        main_layout.add_widget(settings_header)

        # No Buy Symbols
        main_layout.add_widget(Label(text="No Buy Symbols (e.g., SYM1-SYM2):", size_hint_y=None, height=25, halign='left'))
        self.no_buy_input = TextInput(
            text='',
            multiline=False,
            size_hint_y=None,
            height=45,
            font_size=14
        )
        main_layout.add_widget(self.no_buy_input)

        # No Sell Symbols
        main_layout.add_widget(Label(text="No Sell Symbols (e.g., SYM1-SYM2):", size_hint_y=None, height=25, halign='left'))
        self.no_sell_input = TextInput(
            text='',
            multiline=False,
            size_hint_y=None,
            height=45,
            font_size=14
        )
        main_layout.add_widget(self.no_sell_input)

        # Min Holdings
        main_layout.add_widget(Label(text="Min Holdings (Symbol-Count):", size_hint_y=None, height=25, halign='left'))
        self.min_holdings_input = TextInput(
            text='',
            multiline=False,
            size_hint_y=None,
            height=45,
            font_size=14
        )
        main_layout.add_widget(self.min_holdings_input)

        # Spacer
        spacer = Label(text="", size_hint_y=None, height=10)
        main_layout.add_widget(spacer)

        # --- CONTROL BUTTONS SECTION ---
        controls_header = Label(
            text="--- EXECUTION CONTROLS ---",
            font_size=14,
            bold=True,
            size_hint_y=None,
            height=35,
            color=(0.7, 0.7, 0.7, 1)
        )
        main_layout.add_widget(controls_header)

        # START Button (Green)
        self.start_btn = Button(
            text="START TRADING",
            font_size=16,
            bold=True,
            background_normal='',
            background_color=(0.1, 0.65, 0.2, 1),
            size_hint_y=None,
            height=60
        )
        self.start_btn.bind(on_press=self.on_start)
        main_layout.add_widget(self.start_btn)

        # OPEN EASYTRADER Button (Blue)
        self.open_et_btn = Button(
            text="OPEN EASYTRADER",
            font_size=16,
            bold=True,
            background_normal='',
            background_color=(0.1, 0.4, 0.8, 1),
            size_hint_y=None,
            height=60
        )
        self.open_et_btn.bind(on_press=self.open_easytrader)
        main_layout.add_widget(self.open_et_btn)

        # STOP Button (Red)
        self.stop_btn = Button(
            text="STOP TRADING",
            font_size=16,
            bold=True,
            background_normal='',
            background_color=(0.8, 0.15, 0.15, 1),
            size_hint_y=None,
            height=60
        )
        self.stop_btn.bind(on_press=self.on_stop)
        main_layout.add_widget(self.stop_btn)

        # Bottom padding spacer
        footer_spacer = Label(text="", size_hint_y=None, height=30)
        main_layout.add_widget(footer_spacer)

        self.add_widget(main_layout)

    def on_start(self, instance):
        self.status_label.text = "Status: Bot Started Successfully"

    def open_easytrader(self, instance):
        if platform == 'android':
            try:
                from jnius import autoclass
                PythonActivity = autoclass('org.kivy.android.PythonActivity')
                activity = PythonActivity.mActivity
                PackageManager = autoclass('android.content.pm.PackageManager')
                pm = activity.getPackageManager()
                
                package_name = "ir.ofogh.easytrader"
                intent = pm.getLaunchIntentForPackage(package_name)
                
                if intent is not None:
                    activity.startActivity(intent)
                    self.status_label.text = "Status: EasyTrader Launched."
                else:
                    self.status_label.text = f"Status: Package not found ({package_name})"
            except Exception as e:
                self.status_label.text = f"Status Error: {str(e)[:40]}"
        else:
            self.status_label.text = "Status: Android platform required."

    def on_stop(self, instance):
        self.status_label.text = "Status: Bot Stopped"

class TasnimApp(App):
    def build(self):
        return TasnimRootLayout()

if __name__ == '__main__':
    TasnimApp().run()
