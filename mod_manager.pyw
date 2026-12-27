"""Portable, bilingual SMAPI mod folder manager."""
from __future__ import annotations

import csv
import json
import os
import re
import subprocess
import sys
import time
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from collections import defaultdict

APP_DIR = (Path(sys.executable).resolve().parent
           if getattr(sys, "frozen", False)
           else Path(__file__).resolve().parent)
CONFIG = APP_DIR / "config.json"
PROFILES = APP_DIR / "profiles.json"
LOG = APP_DIR / "mod-manager.log"

F_TITLE = ("Microsoft YaHei UI", 22, "bold")
F_BODY = ("Microsoft YaHei UI", 13)
F_SMALL = ("Microsoft YaHei UI", 11)


# --------------------------------------------------------------------------- 日志
def log(msg: str) -> None:
    try:
        with open(LOG, "a", encoding="utf-8") as fh:
            fh.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}\n")
    except Exception:
        pass


# --------------------------------------------------------------------------- 环境
def steam_root() -> Path | None:
    """Steam 安装目录：先查注册表，再试常见路径。换台电脑也能找到。"""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as k:
            val, _ = winreg.QueryValueEx(k, "SteamPath")
            p = Path(val)
            if p.is_dir():
                return p
    except Exception:
        pass
    for p in (Path(r"C:\Program Files (x86)\Steam"), Path(r"D:\Steam"),
              Path(r"E:\Steam"), Path(r"C:\Steam")):
        if p.is_dir():
            return p
    return None


def steam_libraries() -> list[Path]:
    libs: list[Path] = []
    root = steam_root()
    bases = [root] if root else []
    bases += [Path(r"C:\Program Files (x86)\Steam"), Path(r"D:\Steam"),
              Path(r"E:\Steam"), Path(r"C:\Steam")]
    for base in bases:
        if base is None:
            continue
        vdf = base / "steamapps" / "libraryfolders.vdf"
        if not vdf.exists():
            continue
        try:
            text = vdf.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for line in text.splitlines():
            line = line.strip()
            if line.startswith('"path"'):
                parts = line.split('"')
                if len(parts) >= 4:
                    libs.append(Path(parts[3]))
    return libs


def read_dict(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        return data if isinstance(data, dict) else {}
    except (ValueError, OSError):
        return {}


def save_dict(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


settings = read_dict(CONFIG)
def tr(zh, en):
    return en if settings.get("language") == "en" else zh


def real_dir(p):
    # Never move a junction or follow a linked mod into another directory.
    return p.is_dir() and not (getattr(p.lstat(), "st_file_attributes", 0) & 0x400)


def valid_game(game):
    return bool(game and game.is_absolute() and real_dir(game / "Mods"))


def find_game_dir():
    candidates = [Path(str(settings.get("game_dir", "")))]
    candidates += [p / "steamapps/common/Stardew Valley" for p in steam_libraries()]
    candidates += [Path(base) / "steamapps/common/Stardew Valley"
                   for base in (r"E:\SteamLibrary", r"D:\SteamLibrary", r"C:\Program Files (x86)\Steam")]
    return next((g for g in candidates if valid_game(g)), None)


def game_running():
    result = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True,
                            timeout=12, creationflags=0x08000000, check=True)
    lines = result.stdout.decode("mbcs", errors="replace").splitlines()
    for row in csv.reader(lines):
        if len(row) < 5 or row[0].lower() not in {
                "stardew valley.exe", "stardewmoddingapi.exe", "stardewvalley.exe"}:
            continue
        digits = re.sub(r"[^0-9]", "", row[4])
        if not digits or int(digits) >= 50000:
            return True
    return False


def parse_manifest(folder):
    raw = (folder / "manifest.json").read_text(encoding="utf-8-sig", errors="replace")
    try:
        data = json.loads(raw)
        return data if isinstance(data, dict) else {}
    except ValueError:
        # Allow comments in SMAPI manifests; do not try to repair them on disk.
        return dict(re.findall(r'"(Name|Version|UniqueID)"\s*:\s*"([^"]+)"', raw))


def manifests(path):
    files = []
    def fail(exc):
        raise exc
    for base, subs, names in os.walk(path, onerror=fail):
        subs[:] = [n for n in subs if not n.startswith(".") and real_dir(Path(base) / n)]
        if any(n.lower() == "manifest.json" for n in names):
            files.append(Path(base))
    return sorted(files)


class ModInfo:
    def __init__(self, folder, enabled, parts):
        self.path, self.enabled, self.name = folder, enabled, folder.name
        self.key = folder.relative_to(folder.parent.parent).as_posix()
        data = [parse_manifest(p) for p in parts]
        self.bundle = parts != [folder]
        meta = data[0] if not self.bundle else {}
        self.title = str(meta.get("Name") or folder.name)
        self.version = str(meta.get("Version") or "")
        self.count = len(parts)
        self.uids = tuple(str(d.get("UniqueID") or "").strip().lower() for d in data)
        self.stamp = tuple((str(p), (p/"manifest.json").stat().st_mtime_ns) for p in parts)
        self.duplicate = []

    def title_text(self):
        return (f"{self.title}  ({self.count} "+tr("个子模组", "mods")+")"
                if self.bundle else self.title)


def scan(game):
    if not valid_game(game):
        raise ValueError(tr("请选择含 Mods 的游戏目录。", "Choose the game folder containing Mods."))
    items = []
    for enabled, directory in ((True, "Mods"), (False, "Mods.disabled")):
        base = game / directory
        if not base.exists():
            continue
        if not real_dir(base):
            raise ValueError(str(base))
        for path in sorted(base.iterdir()):
            if path.name.startswith(".") or not real_dir(path):
                continue
            parts = manifests(path)
            if parts:
                items.append(ModInfo(path, enabled, parts))
    groups = defaultdict(list)
    for item in items:
        if item.enabled:
            for uid in item.uids:
                if uid:
                    groups[uid].append(item)
    for uid, group in groups.items():
        if len(group) > 1:
            for item in group:
                if uid not in item.duplicate:
                    item.duplicate.append(uid)
    return items


def fingerprint(items):
    return [(m.key, m.uids, m.stamp) for m in items]


def move_group(game, moves):
    # All moves stay on this volume. Windows rename refuses an existing target.
    targets = set()
    for mod, dest in moves:
        if (mod.path.parent not in (game/"Mods", game/"Mods.disabled")
                or dest.parent not in (game/"Mods", game/"Mods.disabled", game/"Mods.duplicates")
                or not real_dir(mod.path) or dest.name != mod.name):
            raise ValueError(str(dest))
        dest.parent.mkdir(exist_ok=True)
        if not real_dir(dest.parent) or dest.exists() or dest in targets:
            raise FileExistsError(tr("目标已存在或不可用，未覆盖文件", "Destination unavailable. No overwrite")+
                                  "\n"+str(dest))
        targets.add(dest)
    moved = []
    try:
        for mod, dest in moves:
            mod.path.rename(dest)
            moved.append((mod.path, dest))
    except OSError as exc:
        errors = []
        for original, dest in reversed(moved):
            try:
                dest.rename(original)
            except OSError:
                errors.append(str(dest))
        if errors:
            raise OSError(tr("请手动恢复以下文件夹", "Restore these folders manually")+
                          "\n"+"\n".join(errors)) from exc
        raise
    return len(moved)


def plan_changes(game, items, choices):
    active_names = set()
    moves = []
    for item in items:
        enable = choices[item.key]
        if enable:
            name = item.name.casefold()
            if name in active_names:
                raise ValueError(tr("目录重名，先手动区分两个副本", "Resolve duplicate folder names first")+
                                 "\n"+item.name)
            active_names.add(name)
        if item.enabled != enable:
            moves.append((item, game / ("Mods" if enable else "Mods.disabled") / item.name))
    return moves


def duplicate_plan(items):
    groups = defaultdict(list)
    for m in items:
        for uid in m.duplicate:
            groups[uid].append(m)
    safe, manual = [], []
    for uid, group in groups.items():
        if any(m.bundle for m in group) or len(group) < 2:
            manual.append(uid+" — "+", ".join(m.name for m in group))
            continue
        def version(m):
            if not re.fullmatch(r"\d+(\.\d+){0,3}", m.version):
                return ()
            parts = tuple(map(int, m.version.split(".")))
            return parts+(0,)*(4-len(parts))
        if not all(version(m) for m in group):
            manual.append(uid+" — "+", ".join(m.name for m in group))
            continue
        ordered = sorted(group, key=version, reverse=True)
        if version(ordered[0]) == version(ordered[1]):
            manual.append(uid+" — "+", ".join(m.name for m in ordered))
            continue
        safe.append((ordered[0], ordered[1:]))
    return safe, manual


class App:
    def __init__(self, offline=False):
        self.root = tk.Tk()
        if offline:
            self.root.withdraw()
        self.root.tk.call("tk", "scaling", 96.0 / 72)
        self.root.geometry("1010x680")
        self.root.minsize(895, 515)
        self.root.report_callback_exception = self._error
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure(".", font=("Microsoft YaHei UI", 11), background="#f3f6fa",
                        foreground="#1c3444")
        style.configure("TButton", padding=(9, 6))
        style.configure("Accent.TButton", background="#136658", foreground="white")
        style.map("Accent.TButton", background=[("active","#164f49")])
        style.configure("Treeview", rowheight=31, background="white", fieldbackground="white")
        style.configure("Treeview.Heading", background="#e2ecef", padding=6)
        self.profiles = read_dict(PROFILES)
        self.game = None if offline else find_game_dir()
        self.items, self.choices = [], {}
        self.status = tk.StringVar()
        self.reload()

    def _error(self, typ, exc, tb):
        log(repr(exc))
        messagebox.showerror(tr("操作失败", "Action failed"), str(exc), parent=self.root)

    def reload(self):
        self.items = scan(self.game) if self.game else []
        self.choices = {m.key:m.enabled for m in self.items}
        self.build()

    def build(self):
        for widget in self.root.winfo_children():
            widget.destroy()
        title = tr("星露谷模组开关器","Stardew Mod Manager")
        self.root.title(title)
        main = ttk.Frame(self.root, padding=(20,14))
        main.pack(fill="both",expand=True)
        def row():
            f = ttk.Frame(main)
            f.pack(fill="x",pady=(0,8))
            return f
        def btn(parent, label, fn, side="left", style="TButton"):
            b = ttk.Button(parent, text=label, command=fn, width=0, style=style)
            b.pack(side=side, padx=(0,6))
            return b
        head = row()
        ttk.Label(head,text=title,font=F_TITLE).pack(side="left")
        self.lang_button = btn(head,tr("English","中文"),self.language,"right")
        r = row()
        btn(r,tr("选择目录","Choose folder"),self.pick)
        btn(r,tr("刷新","Refresh"),self.refresh)
        ttk.Label(r,text=str(self.game) if self.game else tr("请选择含 Mods 文件夹的游戏目录。",
                    "Choose the game folder containing Mods."),foreground="#476476").pack(side="left")
        r = row()
        ttk.Label(r,text=tr("方案","Profiles"),font=F_SMALL).pack(side="left",padx=(0,10))
        for key, label in [("单人",tr("单人","solo")),("联机",tr("联机","co-op"))]:
            btn(r,tr("载入","Load ")+label,lambda k=key:self.profile(k,False))
            btn(r,tr("保存为","Save ")+label,lambda k=key:self.profile(k,True))
        btn(r,tr("载入全部禁用","Load all off"),lambda:self.select_all(False))
        r = row()
        btn(r,tr("全部启用","Enable all"),lambda:self.bulk(True))
        btn(r,tr("全部禁用","Disable all"),lambda:self.bulk(False))
        btn(r,tr("处理重复","Review duplicates"),self.fix_duplicates)
        btn(r,tr("应用勾选","Apply changes"),self.apply,"right","Accent.TButton")
        ttk.Label(main,text=tr("点击行或按空格切换勾选。载入方案后，点击「应用勾选」才会移动文件夹。",
            "Click a row or press Space to toggle it. Apply changes to move the selected mod folders."),
            foreground="#476476").pack(anchor="w",pady=(2,8))
        ttk.Label(main,textvariable=self.status,wraplength=830,foreground="#15594e").pack(side="bottom",anchor="w",pady=(10,0))
        box=ttk.Frame(main)
        box.pack(fill="both",expand=True)
        self.table=tree=ttk.Treeview(box,columns=("check","title","version","status","path"),
                                    show="headings",selectmode="browse")
        for c,label,size in zip(tree["columns"],[tr("勾选","Use"),tr("模组","Mod"),tr("版本","Version"),
                            tr("当前状态","Current state"),tr("文件夹","Folder")],[60,260,95,140,270]):
            tree.heading(c,text=label,anchor="w")
            tree.column(c,width=size,minwidth=50,stretch=c in ("title","path"))
        tree.tag_configure("conflict",foreground="#b44219")
        tree.tag_configure("off",foreground="#626d7a")
        bar=ttk.Scrollbar(box,orient="vertical",command=tree.yview)
        bar.pack(side="right",fill="y")
        bottom=ttk.Scrollbar(box,orient="horizontal",command=tree.xview)
        bottom.pack(side="bottom",fill="x")
        tree.configure(yscrollcommand=bar.set,xscrollcommand=bottom.set)
        tree.pack(fill="both",expand=True)
        tree.bind("<ButtonRelease-1>",lambda e:self.flip(tree.identify_row(e.y)))
        tree.bind("<space>",lambda e:self.flip(tree.focus()))
        self.render()

    def render(self):
        for i,m in enumerate(self.items):
            tag = "conflict" if m.duplicate else "on" if m.enabled else "off"
            state = {"conflict":tr("重复启用","Duplicate"),"on":tr("已启用","Enabled"),"off":tr("已禁用","Disabled")}[tag]
            data = ("☑" if self.choices[m.key] else "☐",m.title_text(),m.version,state,m.key)
            if self.table.exists(str(i)):
                self.table.item(str(i),values=data,tags=(tag,))
            else:
                self.table.insert("","end",iid=str(i),values=data,tags=(tag,))
        total=len(self.items)
        on=sum(m.enabled for m in self.items)
        dup=sum(bool(m.duplicate) for m in self.items)
        changes=sum(self.choices[m.key]!=m.enabled for m in self.items)
        self.status.set(tr(f"共 {total} 项   ·   已启用 {on}   ·   已禁用 {total-on}   ·   冲突 {dup}   ·   待应用 {changes}",
                           f"{total} total   ·   {on} enabled   ·   {total-on} disabled   ·   {dup} conflicts   ·   {changes} pending"))

    def language(self):
        settings["language"]=tr("en","zh")
        y=self.table.yview()[0]
        self.build()
        self.table.yview_moveto(y)
        save_dict(CONFIG,settings)

    def flip(self,idx):
        if idx:
            k=self.items[int(idx)].key
            self.choices[k]=not self.choices[k]
            self.render()

    def confirm_discard(self):
        return not any(self.choices[m.key]!=m.enabled for m in self.items) or messagebox.askyesno(
            tr("未应用的勾选","Pending edits"),tr("放弃尚未应用的勾选？","Discard pending changes?"))

    def refresh(self):
        if self.confirm_discard():
            self.reload()

    def pick(self):
        if not self.confirm_discard():
            return
        p=filedialog.askdirectory(title=tr("选择含 Mods 的游戏目录","Select the game folder containing Mods"))
        if not p:
            return
        game=Path(p)
        scan(game)
        self.game=game
        settings["game_dir"]=p
        self.reload()
        save_dict(CONFIG,settings)

    def profile(self,name,save):
        if self.game is None:
            return
        label={"单人":tr("单人","Solo"),"联机":tr("联机","Co-op")}[name]
        if save:
            chosen=[m.name for m in self.items if self.choices[m.key]]
            if len({m.name.casefold() for m in self.items})!=len(self.items):
                raise ValueError(tr("请先解决同名文件夹。","Resolve identical folder names first."))
            value=dict(self.profiles)
            value[name]=chosen
            save_dict(PROFILES,value)
            self.profiles=value
            self.status.set(tr(f"已保存{label}方案，共 {len(chosen)} 项。",f"{label} saved with {len(chosen)} mods."))
            return
        if name not in self.profiles:
            self.status.set(tr(f"还没有保存{label}方案。",f"No saved {label} profile."))
            return
        wanted=self.profiles[name]
        if not isinstance(wanted,list) or not all(isinstance(x,str) for x in wanted):
            raise ValueError(tr("方案格式有误","Invalid profile"))
        for m in self.items:
            self.choices[m.key]=m.name in wanted
        self.render()

    def select_all(self,on):
        self.choices={m.key:on for m in self.items}
        self.render()

    def bulk(self,on):
        if not self.items:
            return
        label=tr("立即启用全部模组？","Enable every mod now?") if on else tr("立即禁用全部模组？","Disable every mod now?")
        if messagebox.askyesno(tr("确认操作","Confirm"),label):
            self.select_all(on)
            self.apply()

    def commit(self,moves):
        if not moves:
            self.render()
            return
        if game_running():
            messagebox.showwarning(tr("游戏运行中","Game running"),tr("请先完全退出星露谷。","Close Stardew Valley first."))
            return
        if fingerprint(scan(self.game))!=fingerprint(self.items):
            raise ValueError(tr("模组文件夹发生变化，请刷新后重试。","Mods changed on disk. Refresh before continuing."))
        try:
            count=move_group(self.game,moves)
        except OSError:
            self.reload()
            raise
        self.reload()
        self.status.set(tr(f"已移动 {count} 个文件夹。",f"Moved {count} folders.")+"   "+self.status.get())

    def apply(self):
        if self.game is None:
            return
        moves=plan_changes(self.game,self.items,self.choices)
        ids=[]
        for m in self.items:
            if self.choices[m.key]:
                ids.extend(u for u in m.uids if u)
        if len(set(ids))!=len(ids) and any(not m.enabled for m,_ in moves):
            if not messagebox.askyesno(tr("重复模组","Duplicates"),
                    tr("应用后会有相同 ID 的模组同时启用，SMAPI 可能跳过它们。继续？",
                       "Several enabled mods will share an ID. SMAPI may skip them. Continue?")):
                return
        self.commit(moves)

    def fix_duplicates(self):
        if not self.game:
            return
        if any(self.choices[m.key]!=m.enabled for m in self.items):
            messagebox.showinfo(tr("尚未应用","Pending edits"),
                tr("请先应用勾选或刷新，再整理重复项。","Apply changes or refresh before reviewing duplicates."))
            return
        safe,manual=duplicate_plan(self.items)
        details=[]
        moves=[]
        for keep,extra in safe:
            details.append(tr("保留 ","Keep ")+keep.key+"  v"+keep.version)
            for m in extra:
                details.append(tr("  移走 ","  Move ")+m.key+"  v"+m.version)
                moves.append((m,self.game/"Mods.duplicates"/m.name))
        if manual:
            details.extend(["",tr("以下组合包或版本不明确的副本需手动处理，保持原位。",
                          "Bundles and ambiguous versions stay in place for manual review."),*manual])
        if not moves:
            messagebox.showinfo(tr("重复检查","Duplicate check"),
                "\n".join(details).strip() or tr("已启用模组没有重复。","No active duplicates."))
            return
        if messagebox.askyesno(tr("整理重复模组","Review duplicates"),
                "\n".join(details)+"\n\n"+tr("将列出的旧版移至 Mods.duplicates？不会删除。",
                                            "Move listed older copies to Mods.duplicates? Nothing will be deleted.")):
            self.commit(moves)

    def run(self):
        self.root.mainloop()


if __name__=="__main__":
    try:
        if sys.argv[1:] == ["--self-check"]:
            app = App(offline=True)
            app.root.update_idletasks()
            ready = bool(app.table.winfo_exists())
            app.root.destroy()
            raise SystemExit(0 if ready else 2)
        App().run()
    except Exception as exc:
        log(repr(exc))
        messagebox.showerror(tr("启动失败","Startup failed"),str(exc))
