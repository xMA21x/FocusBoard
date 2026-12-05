"""
FOCUSBOARD V2 — lightweight Windows app-usage analytics.
Windows 10/11, Python 3.10+. Uses only the Python standard library.

Run: python focusboard_v2.py
Data: %LOCALAPPDATA%\\FocusBoard\\usage.db
"""
from __future__ import annotations
import ctypes, csv, os, sqlite3, sys, time, webbrowser
from ctypes import wintypes
from datetime import date, datetime, timedelta
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

if sys.platform != "win32":
    raise SystemExit("FocusBoard V2 currently requires Windows 10 or Windows 11.")

APP_TITLE = "FocusBoard V2"
DATA_DIR = Path(os.getenv("LOCALAPPDATA", str(Path.home()))) / "FocusBoard"
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DATA_DIR / "usage.db"

# Windows foreground process API
user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
GetForegroundWindow = user32.GetForegroundWindow
GetWindowThreadProcessId = user32.GetWindowThreadProcessId
OpenProcess = kernel32.OpenProcess
QueryFullProcessImageNameW = kernel32.QueryFullProcessImageNameW
CloseHandle = kernel32.CloseHandle
GetForegroundWindow.restype = wintypes.HWND
GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
GetWindowThreadProcessId.restype = wintypes.DWORD
OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
OpenProcess.restype = wintypes.HANDLE
QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
QueryFullProcessImageNameW.restype = wintypes.BOOL
CloseHandle.argtypes = [wintypes.HANDLE]
CloseHandle.restype = wintypes.BOOL

def foreground_app():
    hwnd = GetForegroundWindow()
    if not hwnd: return "Unknown"
    pid = wintypes.DWORD()
    GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    handle = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid.value)
    if not handle: return "Unknown"
    try:
        size = wintypes.DWORD(32768)
        buf = ctypes.create_unicode_buffer(size.value)
        if QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size)):
            return Path(buf.value).stem or "Unknown"
    except Exception:
        pass
    finally:
        CloseHandle(handle)
    return "Unknown"

# Theme
BG="#0a1020"; PANEL="#121c30"; PANEL2="#1a2941"; LINE="#2b3d59"
TEXT="#edf3ff"; MUTED="#9bacc5"; ACCENT="#927cff"; GREEN="#54d6a0"
RED="#ff7185"; CYAN="#59c8ed"; GOLD="#ffca70"
COLORS=[ACCENT,GREEN,CYAN,GOLD,"#ee86bc","#86a9ff","#c0df72","#ff906e","#ad94ff","#70d4c3"]

ALIASES={"chrome":"Google Chrome","brave":"Brave","firefox":"Firefox","msedge":"Microsoft Edge",
         "Code":"Visual Studio Code","Discord":"Discord","Spotify":"Spotify",
         "explorer":"File Explorer","vlc":"VLC media player"}
DEFAULT_CATEGORIES={
    "chrome":"Browser","brave":"Browser","firefox":"Browser","msedge":"Browser",
    "Discord":"Social","Instagram":"Social","WhatsApp":"Social","Telegram":"Social",
    "Spotify":"Entertainment","vlc":"Entertainment","Netflix":"Entertainment",
    "Roblox":"Gaming","Minecraft":"Gaming","steam":"Gaming","EpicGamesLauncher":"Gaming",
    "Code":"Work","WINWORD":"Work","EXCEL":"Work","POWERPNT":"Work",
    "notepad":"Productivity","notepad++":"Productivity","explorer":"System","Taskmgr":"System"
}
CATEGORY_COLORS={"Browser":CYAN,"Gaming":"#ee86bc","Social":GOLD,"Entertainment":"#ad94ff",
                 "Work":GREEN,"Productivity":"#86a9ff","System":"#8492a6","Other":MUTED}

def display_name(app): return ALIASES.get(app, app.replace("_"," ").title())
def fmt(sec, mode="Hours + minutes + seconds"):
    sec=max(0,int(sec)); h,r=divmod(sec,3600); m,s=divmod(r,60)
    if mode=="Seconds": return f"{sec:,} sec"
    if mode=="Minutes": return f"{sec/60:,.1f} min"
    if mode=="Hours": return f"{sec/3600:,.2f} hr"
    if mode=="H:M:S": return f"{h:02d}:{m:02d}:{s:02d}"
    if mode=="Hours + minutes": return f"{h}h {m}m" if h else f"{m}m {s}s"
    return f"{h}h {m}m {s}s"

class Database:
    def __init__(self):
        self.db=sqlite3.connect(DB_PATH)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("""CREATE TABLE IF NOT EXISTS usage(
            day TEXT NOT NULL, app TEXT NOT NULL, seconds INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY(day,app))""")
        self.db.execute("""CREATE TABLE IF NOT EXISTS hourly(
            day TEXT NOT NULL, hour INTEGER NOT NULL, app TEXT NOT NULL, seconds INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY(day,hour,app))""")
        self.db.execute("CREATE TABLE IF NOT EXISTS categories(app TEXT PRIMARY KEY, category TEXT NOT NULL)")
        self.db.execute("CREATE TABLE IF NOT EXISTS goals(app TEXT PRIMARY KEY, seconds INTEGER NOT NULL)")
        self.db.commit()
        for app,cat in DEFAULT_CATEGORIES.items():
            self.db.execute("INSERT OR IGNORE INTO categories VALUES(?,?)",(app,cat))
        self.db.commit()

    def add(self,app,seconds,now=None):
        if seconds<=0:return
        now=now or datetime.now(); day=now.date().isoformat(); hour=now.hour
        self.db.execute("""INSERT INTO usage VALUES(?,?,?) ON CONFLICT(day,app)
            DO UPDATE SET seconds=seconds+excluded.seconds""",(day,app,seconds))
        self.db.execute("""INSERT INTO hourly VALUES(?,?,?,?) ON CONFLICT(day,hour,app)
            DO UPDATE SET seconds=seconds+excluded.seconds""",(day,hour,app,seconds))
        self.db.commit()

    def totals(self,start=None,end=None):
        q="SELECT app,SUM(seconds) FROM usage"; cond=[]; args=[]
        if start: cond.append("day>=?");args.append(start.isoformat())
        if end: cond.append("day<=?");args.append(end.isoformat())
        if cond:q+=" WHERE "+" AND ".join(cond)
        q+=" GROUP BY app ORDER BY SUM(seconds) DESC"
        return self.db.execute(q,args).fetchall()

    def daily(self,start,end):
        return dict(self.db.execute("SELECT day,SUM(seconds) FROM usage WHERE day>=? AND day<=? GROUP BY day",
                                    (start.isoformat(),end.isoformat())).fetchall())

    def hourly_heat(self,end_day):
        start=end_day-timedelta(days=6)
        rows=self.db.execute("""SELECT day,hour,SUM(seconds) FROM hourly WHERE day>=? AND day<=?
            GROUP BY day,hour""",(start.isoformat(),end_day.isoformat())).fetchall()
        return {(d,int(h)):s for d,h,s in rows}

    def goals(self): return dict(self.db.execute("SELECT app,seconds FROM goals").fetchall())
    def set_goal(self,app,seconds):
        self.db.execute("INSERT INTO goals VALUES(?,?) ON CONFLICT(app) DO UPDATE SET seconds=excluded.seconds",(app,seconds));self.db.commit()
    def category(self,app):
        row=self.db.execute("SELECT category FROM categories WHERE app=?",(app,)).fetchone()
        return row[0] if row else DEFAULT_CATEGORIES.get(app,"Other")
    def set_category(self,app,cat):
        self.db.execute("INSERT INTO categories VALUES(?,?) ON CONFLICT(app) DO UPDATE SET category=excluded.category",(app,cat));self.db.commit()
    def all_rows(self):
        return self.db.execute("SELECT day,app,seconds FROM usage ORDER BY day,seconds DESC").fetchall()
    def date_range(self):
        row=self.db.execute("SELECT MIN(day),MAX(day) FROM usage").fetchone()
        if not row or not row[0]:return date.today(),date.today()
        return date.fromisoformat(row[0]),date.fromisoformat(row[1])

class FocusBoard:
    def __init__(self,root):
        self.root=root;self.db=Database();self.root.title(APP_TITLE)
        self.root.geometry("1280x850");self.root.minsize(1020,700);self.root.configure(bg=BG)
        self.mode=tk.StringVar(value="Hours + minutes + seconds")
        self.period=tk.StringVar(value="Today");self.chart_type=tk.StringVar(value="Bars")
        self.search=tk.StringVar();self.paused=False;self.selected=None
        self.last_tick=time.monotonic();self.last_app=foreground_app()
        self.alerted=set();self.rows=[];self._style();self._build();self.refresh()
        self.root.after(1000,self.tick)

    def _style(self):
        s=ttk.Style();s.theme_use("clam")
        s.configure("Treeview",background=PANEL,foreground=TEXT,fieldbackground=PANEL,rowheight=31,borderwidth=0,font=("Segoe UI",10))
        s.configure("Treeview.Heading",background=PANEL2,foreground=MUTED,relief="flat",font=("Segoe UI",9,"bold"))
        s.map("Treeview",background=[("selected","#35496e")],foreground=[("selected","white")])
        s.configure("TCombobox",fieldbackground=PANEL2,background=PANEL2,foreground=TEXT,arrowcolor=TEXT)

    def label(self,p,text,size=10,color=TEXT,bold=False):
        return tk.Label(p,text=text,bg=p.cget("bg"),fg=color,font=("Segoe UI",size,"bold" if bold else "normal"))
    def card(self,p,padx=15,pady=12):
        return tk.Frame(p,bg=PANEL,highlightbackground=LINE,highlightthickness=1,padx=padx,pady=pady)

    def _build(self):
        head=tk.Frame(self.root,bg=BG);head.pack(fill="x",padx=22,pady=(17,11))
        tk.Label(head,text="FOCUSBOARD",bg=BG,fg=TEXT,font=("Segoe UI",21,"bold")).pack(side="left")
        tk.Label(head,text="  V2  /  APP USAGE ANALYTICS",bg=BG,fg=MUTED,font=("Segoe UI",9,"bold")).pack(side="left",pady=(10,0))
        self.status=tk.Label(head,text="● TRACKING",bg=BG,fg=GREEN,font=("Segoe UI",9,"bold"));self.status.pack(side="right",padx=9)
        self.pause_btn=tk.Button(head,text="Pause",command=self.toggle_pause,bg=PANEL2,fg=TEXT,relief="flat",padx=14,pady=7);self.pause_btn.pack(side="right")

        tools=tk.Frame(self.root,bg=BG);tools.pack(fill="x",padx=22,pady=(0,12))
        self._tool_label(tools,"PERIOD")
        self.period_box=ttk.Combobox(tools,textvariable=self.period,values=["Today","Yesterday","Last 7 days","Last 30 days","Last 12 months","All time"],state="readonly",width=16)
        self.period_box.pack(side="left",padx=(7,15));self.period_box.bind("<<ComboboxSelected>>",lambda e:self.refresh())
        self._tool_label(tools,"TIME FORMAT")
        self.mode_box=ttk.Combobox(tools,textvariable=self.mode,values=["Hours + minutes + seconds","Hours + minutes","H:M:S","Hours","Minutes","Seconds"],state="readonly",width=24)
        self.mode_box.pack(side="left",padx=7);self.mode_box.bind("<<ComboboxSelected>>",lambda e:self.refresh())
        self._tool_label(tools,"CHART")
        self.chart_box=ttk.Combobox(tools,textvariable=self.chart_type,values=["Bars","Line"],state="readonly",width=9)
        self.chart_box.pack(side="left",padx=7);self.chart_box.bind("<<ComboboxSelected>>",lambda e:self.draw_timeline())
        tk.Button(tools,text="Export CSV",command=self.export_csv,bg=ACCENT,fg="white",relief="flat",padx=12,pady=7).pack(side="right",padx=(7,0))
        tk.Button(tools,text="HTML report",command=self.export_html,bg=PANEL2,fg=TEXT,relief="flat",padx=12,pady=7).pack(side="right")

        main=tk.Frame(self.root,bg=BG);main.pack(fill="both",expand=True,padx=22,pady=(0,12))
        main.columnconfigure(0,weight=3);main.columnconfigure(1,weight=2);main.rowconfigure(1,weight=1)
        self.metrics=tk.Frame(main,bg=BG);self.metrics.grid(row=0,column=0,columnspan=2,sticky="ew",pady=(0,11))
        for i in range(4):self.metrics.columnconfigure(i,weight=1)
        self.metric=[]
        for i,(title,val) in enumerate([("TOTAL SCREEN TIME","—"),("TOP APP","—"),("APPS USED","—"),("DAILY AVERAGE","—")]):
            c=self.card(self.metrics,13,10);c.grid(row=0,column=i,sticky="ew",padx=(0 if i==0 else 8,0))
            self.label(c,title,8,MUTED,True).pack(anchor="w")
            v=self.label(c,val,16,TEXT,True);v.pack(anchor="w",pady=(5,0));self.metric.append(v)

        left=self.card(main);left.grid(row=1,column=0,sticky="nsew",padx=(0,9))
        self.label(left,"APPLICATION BREAKDOWN",11,TEXT,True).pack(anchor="w")
        self.label(left,"Select an app to inspect its usage, category and daily limit.",9,MUTED).pack(anchor="w",pady=(2,9))
        searchrow=tk.Frame(left,bg=PANEL);searchrow.pack(fill="x",pady=(0,8))
        tk.Entry(searchrow,textvariable=self.search,bg=PANEL2,fg=TEXT,insertbackground=TEXT,relief="flat").pack(fill="x",ipady=7)
        self.search.trace_add("write",lambda *_:self.populate())
        self.tree=ttk.Treeview(left,columns=("app","category","time","share"),show="headings")
        for col,title in [("app","APPLICATION"),("category","CATEGORY"),("time","TIME USED"),("share","SHARE")]:self.tree.heading(col,text=title)
        self.tree.column("app",width=145);self.tree.column("category",width=95);self.tree.column("time",width=125,anchor="e");self.tree.column("share",width=65,anchor="e")
        self.tree.pack(fill="both",expand=True);self.tree.bind("<<TreeviewSelect>>",self.select_app)
        self.label(left,"Only the foreground app is counted. Minimized/background apps aren't counted.",8,MUTED).pack(anchor="w",pady=(8,0))

        right=tk.Frame(main,bg=BG);right.grid(row=1,column=1,sticky="nsew");right.columnconfigure(0,weight=1);right.rowconfigure(1,weight=1)
        donut=self.card(right);donut.grid(row=0,column=0,sticky="ew",pady=(0,9))
        self.label(donut,"USAGE DISTRIBUTION",11,TEXT,True).pack(anchor="w")
        self.donut=tk.Canvas(donut,height=190,bg=PANEL,highlightthickness=0);self.donut.pack(fill="x")
        timeline=self.card(right);timeline.grid(row=1,column=0,sticky="nsew",pady=(0,9))
        self.label(timeline,"SCREEN TIME OVER TIME",11,TEXT,True).pack(anchor="w")
        self.timeline=tk.Canvas(timeline,height=175,bg=PANEL,highlightthickness=0);self.timeline.pack(fill="both",expand=True,pady=(4,0))
        heat=self.card(right);heat.grid(row=2,column=0,sticky="ew",pady=(0,9))
        self.label(heat,"WEEKLY ACTIVITY HEATMAP",11,TEXT,True).pack(anchor="w")
        self.heatmap=tk.Canvas(heat,height=105,bg=PANEL,highlightthickness=0);self.heatmap.pack(fill="x",pady=(5,0))
        detail=self.card(right);detail.grid(row=3,column=0,sticky="ew")
        self.label(detail,"APP INSIGHTS",11,TEXT,True).pack(anchor="w")
        self.detail=tk.Label(detail,text="Select an app to see details and configure a daily goal.",bg=PANEL,fg=MUTED,justify="left",wraplength=420,font=("Segoe UI",9))
        self.detail.pack(anchor="w",pady=7)
        btns=tk.Frame(detail,bg=PANEL);btns.pack(anchor="w")
        for text,cmd in [("Set daily goal",self.set_goal),("Change category",self.change_category),("Clear",self.clear_selection)]:
            tk.Button(btns,text=text,command=cmd,bg=PANEL2,fg=TEXT,relief="flat",padx=9,pady=5).pack(side="left",padx=(0,6))
        footer=tk.Label(self.root,text=f"LOCAL DATABASE  ·  {DB_PATH}",bg=BG,fg="#687c99",font=("Segoe UI",8));footer.pack(pady=(0,6))

    def _tool_label(self,p,text):
        tk.Label(p,text=text,bg=BG,fg=MUTED,font=("Segoe UI",8,"bold")).pack(side="left")

    def date_range(self):
        today=date.today();p=self.period.get()
        if p=="Today":return today,today
        if p=="Yesterday":return today-timedelta(days=1),today-timedelta(days=1)
        if p=="Last 7 days":return today-timedelta(days=6),today
        if p=="Last 30 days":return today-timedelta(days=29),today
        if p=="Last 12 months":return today-timedelta(days=364),today
        first,last=self.db.date_range();return first,last

    def tick(self):
        now=time.monotonic();elapsed=max(0,min(2.0,now-self.last_tick));self.last_tick=now
        app=foreground_app()
        if not self.paused and app.lower() not in {"python","pythonw","focusboard","focusboard_v2"}:
            self.db.add(app,int(round(elapsed)))
            self.check_goal_alert(app)
        self.last_app=app
        self.refresh()
        self.root.after(1000,self.tick)

    def check_goal_alert(self,app):
        goal=self.db.goals().get(app)
        if not goal:return
        today_total=dict(self.db.totals(date.today(),date.today())).get(app,0)
        key=(date.today().isoformat(),app)
        if today_total>=goal and key not in self.alerted:
            self.alerted.add(key)
            self.status.config(text=f"GOAL REACHED · {display_name(app)}",fg=GOLD)

    def toggle_pause(self):
        self.paused=not self.paused;self.pause_btn.config(text="Resume" if self.paused else "Pause")
        self.status.config(text="Ⅱ PAUSED" if self.paused else "● TRACKING",fg=RED if self.paused else GREEN)
        self.last_tick=time.monotonic()

    def refresh(self):
        start,end=self.date_range();self.rows=self.db.totals(start,end);total=sum(v for _,v in self.rows)
        days=max(1,(end-start).days+1)
        top=display_name(self.rows[0][0])[:17] if self.rows else "—"
        values=[fmt(total,self.mode.get()) if self.rows else "0s",top,str(len(self.rows)),fmt(total/days,self.mode.get())]
        for w,v in zip(self.metric,values):w.config(text=v)
        self.populate();self.draw_donut();self.draw_timeline();self.draw_heatmap()
        if self.selected:self.update_detail()

    def populate(self):
        if not hasattr(self,"tree"):return
        q=self.search.get().lower()
        for item in self.tree.get_children():self.tree.delete(item)
        total=sum(v for _,v in self.rows) or 1
        for app,sec in self.rows:
            name=display_name(app);cat=self.db.category(app)
            if q and q not in app.lower() and q not in name.lower() and q not in cat.lower():continue
            self.tree.insert("","end",iid=app,values=(name,cat,fmt(sec,self.mode.get()),f"{sec/total*100:.1f}%"))

    def draw_donut(self):
        c=self.donut;c.delete("all");w=max(c.winfo_width(),300);cx=w/2;cy=91;r=70
        total=sum(v for _,v in self.rows)
        if not total:
            c.create_oval(cx-r,cy-r,cx+r,cy+r,outline=LINE,width=20)
            c.create_text(cx,cy,text="Collecting data…",fill=MUTED);return
        a=-90
        for i,(app,sec) in enumerate(self.rows[:10]):
            extent=sec/total*359.7
            c.create_arc(cx-r,cy-r,cx+r,cy+r,start=a,extent=extent,style="arc",outline=COLORS[i%len(COLORS)],width=22)
            a+=extent
        c.create_text(cx,cy-7,text=fmt(total,self.mode.get()),fill=TEXT,font=("Segoe UI",10,"bold"))
        c.create_text(cx,cy+12,text="TOTAL",fill=MUTED,font=("Segoe UI",8))

    def draw_timeline(self):
        if not hasattr(self,"timeline"):return
        c=self.timeline;c.delete("all");w=max(c.winfo_width(),310);h=max(c.winfo_height(),155)
        start,end=self.date_range()
        # Show daily points for the selected range; all-time is capped to the latest 30 days.
        if (end-start).days>29:start=end-timedelta(days=29)
        daily=self.db.daily(start,end);n=(end-start).days+1
        vals=[daily.get((start+timedelta(days=i)).isoformat(),0) for i in range(n)]
        left,right,top,bottom=36,w-9,9,h-25;maxv=max(vals+[3600])
        for j in range(4):
            y=bottom-(bottom-top)*j/3;c.create_line(left,y,right,y,fill=LINE)
            c.create_text(2,y,text=f"{maxv*j/3/3600:.1f}h",anchor="w",fill=MUTED,font=("Segoe UI",7))
        pts=[];step=(right-left)/max(1,n-1)
        for i,v in enumerate(vals):
            x=left+(i*step if n>1 else (right-left)/2);y=bottom-(bottom-top)*v/maxv;pts.extend([x,y])
            if self.chart_type.get()=="Bars":
                bw=max(3,(right-left)/n*.58);c.create_rectangle(x-bw/2,y,x+bw/2,bottom,fill=ACCENT,outline="")
            else:c.create_oval(x-2.5,y-2.5,x+2.5,y+2.5,fill=CYAN,outline="")
        if self.chart_type.get()=="Line" and len(pts)>=4:c.create_line(*pts,fill=CYAN,width=2,smooth=True)
        for i in range(n):
            if n<=10 or i%max(1,n//5)==0 or i==n-1:
                x=left+(i*step if n>1 else (right-left)/2)
                c.create_text(x,bottom+12,text=(start+timedelta(days=i)).strftime("%d %b"),fill=MUTED,font=("Segoe UI",7))

    def draw_heatmap(self):
        c=self.heatmap;c.delete("all");w=max(c.winfo_width(),310)
        today=date.today();data=self.db.hourly_heat(today)
        labels=["M","T","W","T","F","S","S"];left=23;top=20;cellw=(w-left-8)/24;cellh=10
        for h in range(24):c.create_text(left+h*cellw+cellw/2,8,text=str(h),fill=MUTED,font=("Segoe UI",6))
        for row in range(7):
            day=today-timedelta(days=6-row);c.create_text(9,top+row*11+4,text=labels[day.weekday()],fill=MUTED,font=("Segoe UI",7))
            for hour in range(24):
                sec=data.get((day.isoformat(),hour),0)
                intensity=min(1,sec/1800)
                if sec==0:color="#202d42"
                else:
                    # Blend from muted blue to vivid green using a few discrete levels.
                    color=["#34445d","#345f70","#348c80","#48b995","#64e0aa"][min(4,int(intensity*5))]
                x=left+hour*cellw
                c.create_rectangle(x,top+row*11,x+max(2,cellw-1),top+row*11+8,fill=color,outline="")

    def select_app(self,event=None):
        s=self.tree.selection();self.selected=s[0] if s else None;self.update_detail()
    def clear_selection(self):
        self.selected=None;self.tree.selection_remove(self.tree.selection())
        self.detail.config(text="Select an app to see details and configure a daily goal.")

    def update_detail(self):
        if not self.selected:return
        app=self.selected;start,end=self.date_range();amount=dict(self.rows).get(app,0)
        goal=self.db.goals().get(app);today=dict(self.db.totals(date.today(),date.today())).get(app,0)
        msg=f"{display_name(app)}   ·   {self.db.category(app)}\\nSelected period: {fmt(amount,self.mode.get())}"
        if goal:
            pct=today/goal*100
            msg+=f"\\nToday's goal: {fmt(goal,self.mode.get())}   ·   {pct:.0f}% used"
            msg+=f"\\n{'Goal reached!' if today>=goal else fmt(goal-today,self.mode.get())+' remaining'}"
        else:msg+="\\nNo daily goal configured."
        self.detail.config(text=msg)

    def select_dialog(self,title,prompt,options,callback):
        win=tk.Toplevel(self.root);win.title(title);win.configure(bg=PANEL);win.resizable(False,False);win.transient(self.root);win.grab_set()
        tk.Label(win,text=prompt,bg=PANEL,fg=TEXT,font=("Segoe UI",11,"bold")).pack(padx=20,pady=(18,10))
        var=tk.StringVar(value=options[0])
        combo=ttk.Combobox(win,textvariable=var,values=options,state="readonly",width=23);combo.pack(padx=20,pady=5)
        def save():callback(var.get());win.destroy()
        tk.Button(win,text="Save",command=save,bg=ACCENT,fg="white",relief="flat",padx=16,pady=7).pack(pady=15)

    def change_category(self):
        if not self.selected:messagebox.showinfo("Select an app","Choose an app first.");return
        self.select_dialog("App category",f"Category for {display_name(self.selected)}",
                           ["Browser","Gaming","Social","Entertainment","Work","Productivity","System","Other"],
                           lambda cat:(self.db.set_category(self.selected,cat),self.refresh()))

    def set_goal(self):
        if not self.selected:messagebox.showinfo("Select an app","Choose an app first.");return
        win=tk.Toplevel(self.root);win.title("Daily usage goal");win.configure(bg=PANEL);win.resizable(False,False);win.transient(self.root);win.grab_set()
        tk.Label(win,text=f"Daily limit for {display_name(self.selected)}",bg=PANEL,fg=TEXT,font=("Segoe UI",11,"bold")).pack(padx=20,pady=(17,10))
        row=tk.Frame(win,bg=PANEL);row.pack()
        boxes=[]
        for label,maximum in [("Hours",23),("Minutes",59),("Seconds",59)]:
            f=tk.Frame(row,bg=PANEL);f.pack(side="left",padx=5)
            tk.Label(f,text=label,bg=PANEL,fg=MUTED).pack()
            sp=tk.Spinbox(f,from_=0,to=maximum,width=5);sp.pack();boxes.append(sp)
        def save():
            try:sec=int(boxes[0].get())*3600+int(boxes[1].get())*60+int(boxes[2].get())
            except ValueError:return
            if sec<1:messagebox.showerror("Invalid goal","Enter a time greater than zero.");return
            self.db.set_goal(self.selected,sec);win.destroy();self.update_detail()
        tk.Button(win,text="Save goal",command=save,bg=ACCENT,fg="white",relief="flat",padx=15,pady=7).pack(pady=15)

    def export_csv(self):
        path=filedialog.asksaveasfilename(defaultextension=".csv",filetypes=[("CSV","*.csv")],initialfile="focusboard-v2.csv")
        if not path:return
        try:
            with open(path,"w",newline="",encoding="utf-8-sig") as f:
                wr=csv.writer(f);wr.writerow(["Date","Application","Category","Seconds","Hours","Minutes"])
                for day,app,sec in self.db.all_rows():wr.writerow([day,display_name(app),self.db.category(app),sec,round(sec/3600,3),round(sec/60,2)])
            messagebox.showinfo("Export complete","CSV usage history exported.")
        except Exception as e:messagebox.showerror("Export failed",str(e))

    def export_html(self):
        path=filedialog.asksaveasfilename(defaultextension=".html",filetypes=[("HTML report","*.html")],initialfile="focusboard-report.html")
        if not path:return
        start,end=self.date_range();rows=self.db.totals(start,end);total=sum(s for _,s in rows)
        trs="".join(f"<tr><td>{display_name(a)}</td><td>{self.db.category(a)}</td><td>{fmt(s)}</td><td>{s/3600:.2f}</td></tr>" for a,s in rows)
        html=f"""<!doctype html><html><head><meta charset='utf-8'><title>FocusBoard report</title>
        <style>body{{font:15px Segoe UI,Arial;background:#0b1020;color:#edf3ff;padding:35px}}main{{max-width:900px;margin:auto}}h1{{color:#a99aff}}section,table{{background:#131c30;border:1px solid #293954;border-radius:12px;padding:18px}}table{{width:100%;border-collapse:collapse;margin-top:20px}}td,th{{padding:12px;text-align:left;border-bottom:1px solid #293954}}small{{color:#9bacc5}}</style></head>
        <body><main><h1>FOCUSBOARD · USAGE REPORT</h1><small>{start.isoformat()} — {end.isoformat()} · Generated {datetime.now().strftime('%Y-%m-%d %H:%M')}</small>
        <section><h2>Total: {fmt(total)}</h2><p>Applications used: {len(rows)}</p></section>
        <table><tr><th>Application</th><th>Category</th><th>Time used</th><th>Hours</th></tr>{trs}</table>
        <p><small>Generated locally by FocusBoard V2.</small></p></main></body></html>"""
        try:
            Path(path).write_text(html,encoding="utf-8");webbrowser.open(Path(path).as_uri())
            messagebox.showinfo("Report created","HTML report saved and opened in your browser. Use Print → Save as PDF if you want a PDF.")
        except Exception as e:messagebox.showerror("Report failed",str(e))

if __name__=="__main__":
    root=tk.Tk()
    app=FocusBoard(root)
    root.mainloop()
