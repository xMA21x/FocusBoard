"""
FocusBoard V3 launcher: four themes + system tray.
Uses the V2 tracking engine and existing %LOCALAPPDATA%\\FocusBoard\\usage.db.
"""
import json
import threading
import tkinter as tk
from pathlib import Path

import pystray
from PIL import Image, ImageDraw
import FocusBoard as core

THEMES = {
    "Dark Purple": {"BG":"#0d0b16","PANEL":"#171326","PANEL2":"#211a35","LINE":"#382b55","TEXT":"#f2edff","MUTED":"#aa9cbe","ACCENT":"#9b6dff","GREEN":"#5bd6a5","RED":"#ff7185","CYAN":"#72cfff","GOLD":"#ffc978"},
    "Windows 11": {"BG":"#20242b","PANEL":"#292f38","PANEL2":"#343c48","LINE":"#46515f","TEXT":"#f4f6fa","MUTED":"#b7c0cc","ACCENT":"#60aaff","GREEN":"#65d6a5","RED":"#ff7788","CYAN":"#65c9e8","GOLD":"#ffd166"},
    "Minimal": {"BG":"#17191d","PANEL":"#22252a","PANEL2":"#2d3138","LINE":"#3c414a","TEXT":"#f1f2f4","MUTED":"#a8adb6","ACCENT":"#d0d4dc","GREEN":"#8ed6ad","RED":"#e78d98","CYAN":"#9bc9dc","GOLD":"#e4c58a"},
    "Cyber": {"BG":"#080d18","PANEL":"#101a2b","PANEL2":"#17253b","LINE":"#21445c","TEXT":"#e6fbff","MUTED":"#83a8b8","ACCENT":"#00e5ff","GREEN":"#39ffb6","RED":"#ff4f91","CYAN":"#00e5ff","GOLD":"#ffe66d"},
}
SETTINGS_PATH = core.DATA_DIR / "settings.json"

def load_theme():
    try:
        name = json.loads(SETTINGS_PATH.read_text(encoding="utf-8")).get("theme")
        return name if name in THEMES else "Dark Purple"
    except Exception:
        return "Dark Purple"

def save_theme(name):
    try:
        SETTINGS_PATH.write_text(json.dumps({"theme":name}, indent=2), encoding="utf-8")
    except OSError:
        pass

def set_palette(name):
    p = THEMES[name]
    for key, value in p.items():
        setattr(core, key, value)
    core.COLORS = [p["ACCENT"],p["GREEN"],p["CYAN"],p["GOLD"],"#ee86bc","#86a9ff","#c0df72","#ff906e","#ad94ff","#70d4c3"]
    core.CATEGORY_COLORS = {"Browser":p["CYAN"],"Gaming":"#ee86bc","Social":p["GOLD"],"Entertainment":"#ad94ff","Work":p["GREEN"],"Productivity":"#86a9ff","System":p["MUTED"],"Other":p["MUTED"]}
    core.APP_TITLE = "FocusBoard V3"

def tray_image():
    image = Image.new("RGBA",(64,64),(0,0,0,0))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((4,4,60,60),radius=14,fill="#211a35",outline="#9b6dff",width=3)
    draw.rounded_rectangle((16,16,48,48),radius=7,fill="#9b6dff")
    draw.rectangle((22,22,29,42),fill="#ffffff")
    draw.rectangle((35,28,42,42),fill="#ffffff")
    return image

class FocusBoardV3:
    def __init__(self, root):
        self.root=root
        self.exiting=False
        self.tray=None
        self.theme_var=tk.StringVar(value=load_theme())
        set_palette(self.theme_var.get())
        self.app=core.FocusBoard(root)
        root.title("FocusBoard V3")
        root.protocol("WM_DELETE_WINDOW",self.hide_to_tray)
        self.add_theme_selector()
        self.start_tray()

    def add_theme_selector(self):
        children=self.root.winfo_children()
        if not children:return
        header=children[0]
        tk.Label(header,text="THEME",bg=core.BG,fg=core.MUTED,font=("Segoe UI",8,"bold")).pack(side="right",padx=(8,3))
        selector=tk.OptionMenu(header,self.theme_var,*THEMES.keys(),command=self.apply_theme)
        selector.configure(bg=core.PANEL2,fg=core.TEXT,activebackground=core.ACCENT,activeforeground="white",relief="flat",bd=0,highlightthickness=0,font=("Segoe UI",9),padx=8,pady=5)
        selector["menu"].configure(bg=core.PANEL2,fg=core.TEXT,activebackground=core.ACCENT,activeforeground="white")
        selector.pack(side="right",padx=5)

    def apply_theme(self,name):
        if name not in THEMES:return
        old={key:getattr(core,key) for key in THEMES[name]}
        set_palette(name)
        new=THEMES[name]
        replacements={old[k]:new[k] for k in new}
        replacements.update({"#687c99":new["MUTED"],"#202d42":new["PANEL2"],"#35496e":new["ACCENT"]})
        def recolor(widget):
            try:
                keys=widget.keys()
                for option in ("bg","background","fg","foreground","insertbackground","highlightbackground","highlightcolor","activebackground","activeforeground"):
                    if option in keys:
                        value=str(widget.cget(option))
                        if value in replacements:widget.configure(**{option:replacements[value]})
            except Exception:pass
            try:
                for child in widget.winfo_children():recolor(child)
            except Exception:pass
        recolor(self.root)
        self.root.configure(bg=new["BG"])
        style=core.ttk.Style()
        style.configure("Treeview",background=new["PANEL"],foreground=new["TEXT"],fieldbackground=new["PANEL"])
        style.configure("Treeview.Heading",background=new["PANEL2"],foreground=new["MUTED"])
        style.map("Treeview",background=[("selected",new["ACCENT"])],foreground=[("selected","white")])
        style.configure("TCombobox",fieldbackground=new["PANEL2"],background=new["PANEL2"],foreground=new["TEXT"])
        save_theme(name)
        self.app.refresh()

    def start_tray(self):
        menu=pystray.Menu(
            pystray.MenuItem("Open FocusBoard",self.tray_open,default=True),
            pystray.MenuItem("Pause / Resume tracking",self.tray_pause),
            pystray.MenuItem("Exit FocusBoard",self.tray_exit))
        self.tray=pystray.Icon("FocusBoard",tray_image(),"FocusBoard — tracking",menu)
        threading.Thread(target=self.tray.run,daemon=True).start()

    def tray_open(self,icon=None,item=None):
        if not self.exiting:self.root.after(0,self.show_window)
    def show_window(self):
        if self.exiting:return
        self.root.deiconify();self.root.lift();self.root.focus_force()
        self.app.last_tick=__import__("time").monotonic()
    def hide_to_tray(self):
        if not self.exiting:self.root.withdraw()
    def tray_pause(self,icon=None,item=None):
        if not self.exiting:self.root.after(0,self.app.toggle_pause)
    def tray_exit(self,icon=None,item=None):
        if not self.exiting:self.root.after(0,self.exit_app)
    def exit_app(self):
        if self.exiting:return
        self.exiting=True
        try:
            if self.tray:self.tray.stop()
        except Exception:pass
        try:
            self.app.db.db.commit();self.app.db.db.close()
        except Exception:pass
        self.root.destroy()

if __name__=="__main__":
    root=tk.Tk()
    FocusBoardV3(root)
    root.mainloop()
