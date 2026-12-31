from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.utils import platform

class TasnimRootLayout(BoxLayout):
    def __init__(self, **kwargs):
        BoxLayout.__init__(self, **kwargs)
        self.orientation = 'vertical'
        self.padding = 20
        self.spacing = 15

        # Status feedback label to show intent / action results
        self.status_label = Label(
            text="Status: Ready",
            size_hint_y=None,
            height=40,
            color=(0, 1, 0, 1)
        )
        self.add_widget(self.status_label)

        title_label = Label(
            text="Tasnim Trading System",
            font_size=24,
            size_hint_y=None,
            height=50,
            halign='center',
            valign='middle'
        )
        title_label.bind(size=title_label.setter('text_size'))
        self.add_widget(title_label)

        # No Buy Symbols
        self.add_widget(Label(text="No Buy Symbols (hyphen separated):", size_hint_y=None, height=30))
        self.no_buy_input = TextInput(text='', multiline=False, size_hint_y=None, height=45)
        self.add_widget(self.no_buy_input)

        # No Sell Symbols
        self.add_widget(Label(text="No Sell Symbols (hyphen separated):", size_hint_y=None, height=30))
        self.no_sell_input = TextInput(text='', multiline=False, size_hint_y=None, height=45)
        self.add_widget(self.no_sell_input)

        # Min Holdings
        self.add_widget(Label(text="Min Holdings (Symbol-Count):", size_hint_y=None, height=30))
        self.min_holdings_input = TextInput(text='', multiline=False, size_hint_y=None, height=45)
        self.add_widget(self.min_holdings_input)

        # START Button (Green)
        self.start_btn = Button(
            text="START",
            background_normal='',
            background_color=(0, 0.4, 0, 1),
            size_hint_y=None,
            height=55
        )
        self.start_btn.bind(on_press=self.on_start)
        self.add_widget(self.start_btn)

        # OPEN EASYTRADER Button (Blue)
        self.open_et_btn = Button(
            text="OPEN EASYTRADER",
            background_normal='',
            background_color=(0, 0.2, 0.6, 1),
            size_hint_y=None,
            height=55
        )
        self.open_et_btn.bind(on_press=self.open_easytrader)
        self.add_widget(self.open_et_btn)

        # STOP Button (Red)
        self.stop_btn = Button(
            text="STOP",
            background_normal='',
            background_color=(0.6, 0, 0, 1),
            size_hint_y=None,
            height=55
        )
        self.stop_btn.bind(on_press=self.on_stop)
        self.add_widget(self.stop_btn)

    def on_start(self, instance):
        self.status_label.text = "Status: START clicked (Bot logic active)"

    def open_easytrader(self, instance):
        if platform == 'android':
            try:
                from jnius import autoclass
                PythonActivity = autoclass('org.kivy.android.PythonActivity')
                activity = PythonActivity.mActivity
                
                PackageManager = autoclass('android.content.pm.PackageManager')
                pm = activity.getPackageManager()
                
                # Try standard Mofid EasyTrader package name
                package_name = "ir.ofogh.easytrader"
                intent = pm.getLaunchIntentForPackage(package_name)
                
                if intent is not None:
                    activity.startActivity(intent)
                    self.status_label.text = "Status: EasyTrader launched successfully."
                else:
                    self.status_label.text = f"Status: Package not found ({package_name})"
            except Exception as e:
                self.status_label.text = f"Status Error: {str(e)[:40]}"
        else:
            self.status_label.text = "Status: EasyTrader launch supported on Android only."

    def on_stop(self, instance):
        self.status_label.text = "Status: STOP clicked"

class TasnimApp(App):
    def build(self):
        return TasnimRootLayout()

if __name__ == '__main__':
    TasnimApp().run()
