from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.core.window import Window
from kivy.utils import platform
from kivy.clock import Clock
from kivy.core.text import LabelBase
import json, os
for p in ["/system/fonts/NotoSansArabic-Regular.ttf","VazirFa.ttf","assets/VazirFa.ttf"]:
    try:
        if os.path.exists(p): LabelBase.register(name="FaFont", fn_regular=p); break
    except Exception: pass
def FF():
    try: return "FaFont"
    except Exception: return "Roboto"
RULES_FILE="tasnim_rules.json"; STATE_FILE="tasnim_state.json"
DEFAULT_RULES=[{"id":"profit_25","name":"Profit>25% max sell 75%","enabled":True,"params":{"profit_pct":25,"max_sell_pct":75}},{"id":"daily_limit","name":"Daily limit","enabled":True,"params":{"max_buy":2,"max_sell":1}},{"id":"no_sell_list","name":"No-sell","enabled":True,"params":{"symbols":[]}},{"id":"no_buy_list","name":"No-buy","enabled":True,"params":{"symbols":[]}},{"id":"min_holdings","name":"Min holdings","enabled":True,"params":{"symbols":{}}}]
TASNIM_DATA=[["\u0634\u0628\u0646\u062f\u0631",15250,21058,-27.6],["\u0634\u062a\u0631\u0627\u0646",8460,11541,-26.7],["\u062a\u0648\u0633\u0646",26280,30544,-14.0],["\u0648\u0628\u0627\u0646\u06a9",36690,42467,-13.6],["\u0634\u0628\u0631\u06cc\u0632",86290,98986,-12.8],["\u0634\u067e\u0646\u0627",17760,18708,-5.1],["\u0634\u0631\u0627\u0632",130500,126035,3.5],["\u0648\u0646\u0641\u062a",16290,15474,5.3],["\u0628\u062a\u0631\u0627\u0646\u0633",7110,6611,7.5],["\u0628\u0648\u0639\u0644\u06cc",96050,86325,11.3],["\u0648\u067e\u0627\u0631\u0633",2187,1862,17.5],["\u0641\u0648\u0644\u0627\u062f",6690,5539,20.8],["\u0648\u0628\u0635\u0627\u062f\u0631",1442,1161,24.2],["\u0648\u067e\u0627\u0633\u0627\u0631",8330,6227,33.8],["\u062e\u0631\u0627\u0633\u0627\u0646",113580,83323,36.3],["\u0627\u0633\u06cc\u0627\u062a\u06a9",7790,5535,40.7],["\u0634\u0627\u0631\u0627\u06a9",64760,45546,42.2],["\u0648\u0628\u0645\u0644\u062a",2126,1450,46.6],["\u067e\u0627\u0631\u0633",6590,4343,51.7],["\u0641\u0627\u0631\u0633",19440,12726,52.8],["\u067e\u0627\u0631\u0633\u0627\u0646",60500,35822,68.9],["\u06a9\u0686\u0627\u062f",4940,2912,69.6],["\u0645\u0628\u06cc\u0646",27830,15157,83.6],["\u06a9\u0627\u0648\u0647",12010,5755,108.7],["\u0641\u0645\u0644\u06cc",34950,16650,109.9],["\u0646\u0648\u0631\u06cc",73960,35041,111.1],["\u0634\u0633\u06cc\u0646\u0627",13280,5670,134.2],["\u062a\u0627\u067e\u06cc\u06a9\u0648",70700,29720,137.9],["\u062c\u0645",124500,49654,150.7],["\u0627\u0631\u0648\u0646\u062f",114940,41620,176.2],["\u06a9\u06af\u0644",6040,2091,188.9],["\u0641\u062e\u0648\u0632",6000,2038,194.4],["\u0648\u063a\u062f\u06cc\u0631",38630,12257,215.2],["\u0631\u0645\u067e\u0646\u0627",27510,8709,215.9],["\u0634\u0633\u062a\u0627",5280,1461,261.5],["\u0648\u062a\u062c\u0627\u0631\u062a",1398,328,326.4],["\u062f\u06cc",2309,481,380.4],["\u062e\u0648\u062f\u0631\u0648",1217,172,609.6]]
def load(p,d):
    try:
        if os.path.exists(p):
            with open(p,encoding="utf-8") as f: return json.load(f)
    except Exception: pass
    return d
def save(p,d):
    try:
        with open(p,"w",encoding="utf-8") as f: json.dump(d,f,ensure_ascii=False,indent=1)
    except Exception: pass
def norm(s):
    return s.strip().replace("\u064a","\u06cc").replace("\u0643","\u06a9")
def fa(s):
    o=""
    for ch in str(s):
        n=ord(ch)
        if 0x06F0<=n<=0x06F9: o+=str(n-0x06F0)
        elif 0x0660<=n<=0x0669: o+=str(n-0x0660)
        else: o+=ch
    return o
def open_easytrader():
    if platform!="android": return "DESKTOP MODE"
    try:
        from jnius import autoclass
        act=autoclass("org.kivy.android.PythonActivity").mActivity
        pm=act.getPackageManager(); Intent=autoclass("android.content.Intent"); Uri=autoclass("android.net.Uri")
        for pkg in ["ir.easytrader.orbis.m.twa","ir.easytrader.orbis","com.easytrader.app"]:
            try:
                it=pm.getLaunchIntentForPackage(pkg)
                if it: it.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK); act.startActivity(it); return "EASYTRADER OPENED: "+pkg
            except Exception: pass
        it=Intent(Intent.ACTION_VIEW,Uri.parse("https://easytrader.ir")); it.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK); act.startActivity(it); return "EASYTRADER WEB OPENED"
    except Exception as e: return "EASYTRADER ERROR: "+repr(e)
class Btn(Button):
    def __init__(self,bg,**kw): super().__init__(background_color=bg,border=(0,0,0,0),font_size=32,bold=True,color=(1,1,1,1),size_hint_y=None,height=100,**kw); self.bg=bg
class Settings(BoxLayout):
    def __init__(self,ui,**kw):
        super().__init__(orientation="vertical",padding=12,spacing=8,**kw); self.ui=ui
        sc=ScrollView(); col=BoxLayout(orientation="vertical",spacing=10,padding=6,size_hint_y=None); col.bind(minimum_height=col.setter("height")); sc.add_widget(col); self.add_widget(sc)
        brow=BoxLayout(orientation="horizontal",spacing=10,size_hint_y=None,height=110,padding=6); self.add_widget(brow)
        bs=Btn(bg=(0.10,0.32,0.85,1),text="SAVE"); bs.size_hint=(1,1); bs.height=100; bs.bind(on_press=self.do_save); brow.add_widget(bs)
        bb=Btn(bg=(0.35,0.35,0.40,1),text="BACK"); bb.size_hint=(1,1); bb.height=100; bb.bind(on_press=lambda x: ui.show_main()); brow.add_widget(bb)
        def params(rid):
            for r in ui.rules:
                if r["id"]==rid: return r["params"]
            return {}
        def add(t,hint,txt,height):
            col.add_widget(Label(text=t,size_hint_y=None,height=54,font_size=30,bold=True,color=(1,0.85,0.35,1),font_name=FF(),halign="right"))
            col.add_widget(Label(text=hint,size_hint_y=None,height=42,font_size=23,color=(0.75,0.85,1,1),font_name=FF(),halign="right"))
            w=TextInput(text=txt,hint_text=hint,multiline=(height>60),size_hint_y=None,height=height,font_size=28,font_name=FF(),background_color=(1,1,1,1),foreground_color=(0,0,0,1),padding=(14,16,14,16)); col.add_widget(w); return w
        col.add_widget(Label(text="LIMITS - SETUP YOUR RULES V15",size_hint_y=None,height=58,font_size=30,bold=True,color=(0.4,0.85,1,1)))
        self.in_nobuy=add("1) NEVER BUY - symbols","hyphen between symbols - example: Foolad - Femelli"," - ".join(params("no_buy_list").get("symbols",[])),96)
        self.in_nosell=add("2) NEVER SELL - symbols","hyphen between symbols - example: Shabandar - Shetran"," - ".join(params("no_sell_list").get("symbols",[])),96)
        mh=params("min_holdings").get("symbols",{}); self.in_min=add("3) MINIMUM qty to KEEP","one per line: SYMBOL-qty - example: Shabandar-1000","\n".join(f"{k}-{v}" for k,v in mh.items()),140)
        bp=ui.state.get("buying_power",0); self.in_bp=add("4) CASH NOW (rial)","your buying power in EasyTrader - digits only",str(bp) if bp else "",96)
        mp=ui.state.get("max_per_pct",40); self.in_mp=add("5) MAX % PER SYMBOL","default 40 = max 40% in ONE symbol",str(mp),96)
        self.in_hold=add("6) MY HOLDINGS","one per line: SYMBOL-qty-buyprice (rial)","",150)
    def do_save(self,_):
        def plist(s):
            s=s.replace("\u060c",",")
            for ch in [","," "]: s=s.replace(ch,"-")
            return [norm(x) for x in s.split("-") if x.strip()]
        def setp(rid,p):
            for r in self.ui.rules:
                if r["id"]==rid: r["params"]=p; return
            self.ui.rules.append({"id":rid,"name":rid,"enabled":True,"params":p})
        setp("no_buy_list",{"symbols":plist(self.in_nobuy.text)}); setp("no_sell_list",{"symbols":plist(self.in_nosell.text)})
        mins={}
        for line in self.in_min.text.splitlines():
            line=line.strip()
            if "-" in line:
                k,v=line.rsplit("-",1)
                try: mins[norm(k)]=int(fa(v.strip()))
                except Exception: pass
        setp("min_holdings",{"symbols":mins})
        hold={}
        for line in self.in_hold.text.splitlines():
            parts=line.strip().split("-")
            if len(parts)==3:
                try: hold[norm(parts[0])]=[int(fa(parts[1].strip())),int(fa(parts[2].strip()))]
                except Exception: pass
        self.ui.state["holdings"]=hold; self.ui.state["holdings_text"]=self.in_hold.text
        try: self.ui.state["buying_power"]=int(fa(self.in_bp.text.strip() or "0"))
        except Exception: self.ui.state["buying_power"]=0
        try: self.ui.state["max_per_pct"]=float(fa(self.in_mp.text.strip() or "40"))
        except Exception: self.ui.state["max_per_pct"]=40.0
        save(STATE_FILE,self.ui.state); save(RULES_FILE,self.ui.rules); self.ui.show_main(); self.ui.say("Limits saved. Now press START ROBOT.")
class UI(BoxLayout):
    def __init__(self,**kw):
        super().__init__(orientation="vertical",**kw); self.running=False; self.rules=load(RULES_FILE,DEFAULT_RULES); self.state=load(STATE_FILE,{"today_trades":{}})
        sc=ScrollView(); self._scroll=sc; col=BoxLayout(orientation="vertical",padding=16,spacing=12,size_hint_y=None); col.bind(minimum_height=col.setter("height")); sc.add_widget(col); self.add_widget(sc); self._col=col
        col.add_widget(Label(text="TASNIM ROBOT V15",font_size=34,bold=True,size_hint_y=None,height=56,color=(0.4,0.8,1,1)))
        self.lbl=Label(text="STOPPED",font_size=30,bold=True,size_hint_y=None,height=48,color=(1,0.45,0.45,1)); col.add_widget(self.lbl)
        self.log=Label(font_name=FF(),text="Rules active: %d\nPress SCAN TASNIM SIGNALS"%len(self.rules),font_size=20,size_hint_y=None,height=220,color=(0.9,0.95,1,1),halign="left",valign="top",text_size=(Window.width-48,220)); col.add_widget(self.log)
        bb=BoxLayout(orientation="vertical",spacing=10,padding=12,size_hint_y=None); self.add_widget(bb)
        specs=[("LIMITS (setup before start)",(0.45,0.30,0.75,1),lambda x:self.show_settings()),("START ROBOT",(0.08,0.55,0.28,1),self.toggle),("SCAN TASNIM SIGNALS",(0.85,0.55,0.10,1),lambda x:self.scan()),("OPEN EASYTRADER",(0.10,0.32,0.85,1),lambda x:self.say(open_easytrader()))]
        self.btns=[]
        for txt,bg,fn in specs:
            b=Btn(bg=bg,text=txt); b.bind(on_press=fn); bb.add_widget(b); self.btns.append(b)
        self.btn_power=self.btns[1]
        bb.add_widget(Label(text="Setup LIMITS first, then SCAN",font_size=16,size_hint_y=None,height=36,color=(0.6,0.7,0.85,1)))
    def show_settings(self): self.clear_widgets(); self.add_widget(Settings(self))
    def show_main(self): self.clear_widgets(); self.rules=load(RULES_FILE,self.rules); self.state=load(STATE_FILE,self.state); self.add_widget(self._scroll)
    def say(self,m): self.log.text=m; self.log.font_size=20 if len(m)>45 else 22; self.log.text_size=(Window.width-48,220)
    def scan(self,*_a):
        self.say("SCANNING TASNIM..."); Clock.schedule_once(lambda dt:self._scan_now(),0.1)
    def _scan_now(self):
        try:
            out=[]; bp=self.state.get("buying_power",0); mp=float(self.state.get("max_per_pct",40) or 40)
            buys=[d for d in TASNIM_DATA if d[3]<=-10]
            sells=[d for d in TASNIM_DATA if d[3]>=20]
            budget=bp
            for sym,price,intr,gap in buys:
                qty=int((budget*mp/100)/price) if budget and price else 0
                out.append(f"BUY {sym} | qty={qty} | limit={int(price)} | exitAt={int(intr)} | gap={gap}%")
            for sym,price,intr,gap in sells: out.append(f"SELL {sym} | gap={gap}% | intrinsic={int(intr)}")
            if not bp: out.insert(0,"SET BUYING POWER + HOLDINGS IN LIMITS")
            self.say("TASNIM SIGNALS:\n"+"\n".join(out[:20]) if out else "NO SIGNALS")
        except Exception as e: self.say("SCAN ERROR: "+repr(e))
    def toggle(self,_):
        self.running=not self.running
        if self.running:
            self.lbl.text="ACTIVE"; self.lbl.color=(0.35,1,0.5,1); self.btn_power.text="STOP ROBOT"; self.btn_power.background_color=(0.78,0.16,0.16,1); self._scan_now(); self.say(self.log.text+"\n"+open_easytrader())
        else:
            self.lbl.text="STOPPED"; self.lbl.color=(1,0.45,0.45,1); self.btn_power.text="START ROBOT"; self.btn_power.background_color=(0.08,0.55,0.28,1); self.say("Stopped. EasyTrader left open.")
class TasnimApp(App):
    def build(self):
        Window.clearcolor=(0.04,0.07,0.13,1)
        try: Window.softinput_mode="resize"
        except Exception: pass
        if not os.path.exists(RULES_FILE): save(RULES_FILE,DEFAULT_RULES)
        return UI()
if __name__=="__main__": TasnimApp().run()
