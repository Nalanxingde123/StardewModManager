import sys,os,runpy,json,queue,tempfile,tkinter as tk, time
from pathlib import Path
from unittest.mock import patch, Mock
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base))
temp = tempfile.TemporaryDirectory()
os.environ['LOCALAPPDATA']=temp.name
os.environ['APPDATA']=temp.name
mgr=runpy.run_path(str(base/'mod_manager.pyw'),run_name='manager')
g=mgr['App'].__init__.__globals__
def mod(p,uid,v='1.0'):
    p.mkdir(exist_ok=True,parents=True)
    (p/'manifest.json').write_text(json.dumps(dict(Name=p.name,UniqueID=uid,Version=v)))
def check(cond,desc):
    assert cond,desc
    print('PASS',desc)
def rejects(fn):
    try:fn()
    except (OSError,ValueError):return True
    return False
def texts(t):
    out=[]
    for c in t.winfo_children():
        if 'text' in c.keys():out.append(c.cget('text'))
        out.extend(texts(c))
    return out
with tempfile.TemporaryDirectory(dir=temp.name) as folder:
    tmp=Path(folder)
    game=tmp/'game'
    mods=game/'Mods'
    off=game/'Mods.disabled'
    g.update(CONFIG=tmp/'config.json',PROFILES=tmp/'profiles.json',LOG=tmp/'test.log',
             settings={'language':'zh','game_dir':str(game)},game_running=lambda:False)
    scan,plan,dup,move=[g[s] for s in ('scan','plan_changes','duplicate_plan','move_group')]
    mod(mods/'A','one')
    mod(off/'Disabled','One')
    items=scan(game)
    check(not any(m.duplicate for m in items),'disabled copy excluded')
    mod(mods/'B','two')
    items=scan(game)
    moves=plan(game,items,{m.key:False for m in items})
    original=Path.rename
    def fail(self,to):
        if self==mods/'B':raise PermissionError('simulated')
        return original(self,to)
    with patch.object(Path,'rename',fail):
        check(rejects(lambda:move(game,moves)) and (mods/'A').exists() and (mods/'B').exists(),'automatic rollback')
    check(move(game,moves)==2,'disable both')
    items=scan(game)
    check(move(game,plan(game,items,{m.key:m.name!='Disabled' for m in items}))==2,'restore both')
    mod(off/'A','different')
    items=scan(game)
    check(len(set(m.key for m in items))==len(items),'same folder names have distinct keys')
    check(rejects(lambda:move(game,plan(game,items,{m.key:False for m in items}))) and (mods/'A').exists(),'collision blocked before moves')
    mod(mods/'Bundle'/'Apple','one')
    mod(mods/'Bundle'/'Pear','unique')
    safe,manual=dup(scan(game))
    check(not safe and len(manual)==1,'mixed bundle stays in place')
    mod(mods/'Old','two','0.9')
    mod(mods/'VeryOld','two','0.1')
    mod(mods/'Copy','three')
    mod(mods/'Copy2','THREE')
    safe,manual=dup(scan(game))
    check(len(safe)==1 and len(manual)==2 and safe[0][0].name=='B','same version manual and highest version kept')
    mod(mods/'new','two','1.10')
    safe,manual=dup(scan(game))
    check(safe[0][0].name=='new' and len(safe[0][1])==3,'numeric version sort')
    (game/'Mods.duplicates'/'B').mkdir(parents=True)
    check(rejects(lambda:move(game,[(m,game/'Mods.duplicates'/m.name) for m in safe[0][1]])) and (mods/'VeryOld').exists(),'archive path never overwritten')
    (game/'Mods.duplicates'/'B').rmdir()
    realtk=tk.Tk
    def hidden():
        root=realtk()
        root.withdraw()
        return root
    with patch.object(tk,'Tk',hidden),patch.object(g['messagebox'],'askyesno',return_value=True),patch.object(g['messagebox'],'showwarning') as warning,patch.object(g['messagebox'],'showinfo'):
        app=g['App']()
        app.root.report_callback_exception=lambda typ,val,tb: (_ for _ in ()).throw(val)
        app.root.update_idletasks()
        app.flip("0")
        before=app.choices.copy()
        app.lang_button.invoke()
        app.root.update_idletasks()
        check(before==app.choices and 'Review duplicates' in texts(app.root) and g['read_dict'](g['CONFIG'])['language']=='en','manager real Tk language button, selection and saved language')
        app.flip("0")
        app.fix_duplicates()
        check((mods/'Bundle'/'Pear').exists() and (mods/'new').exists() and (game/'Mods.duplicates'/'Old').exists(),'quarantine only safe older versions')
        app.select_all(False)
        check(sum(app.choices.values())==0 and (mods/'new').exists(),'all off draft leaves disk alone')
        app.reload()
        app.choices['Mods/new']=False
        with patch.dict(g,game_running=lambda:True):
            app.apply()
            check(warning.called and (mods/'new').exists(),'running game blocks moves')
        (off/'A').rename(off/'Other')
        check(rejects(app.apply) and (mods/'new').exists(),'stale folder view blocked')
        app.reload()
        before=app.choices.copy()
        app.profile('单人',True)
        app.select_all(False)
        app.lang_button.invoke()
        app.profile('单人',False)
        check(app.choices==before and '处理重复' in texts(app.root),'profile roundtrip in both languages')
        app.root.destroy()

temp.cleanup()
