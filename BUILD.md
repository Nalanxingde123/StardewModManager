# 构建与测试 / Build and test

源码位于 `source` 分支。请在 Windows x64 下用 PowerShell 从仓库根目录执行。使用 Python 3.10 x64（带 Tkinter），在新建的虚拟环境中安装 PyInstaller 6.22.3。玩家可以直接下载 Releases 中的 ZIP。

Source lives on the `source` branch. From the repository root on Windows x64, run the commands in PowerShell with Python 3.10 x64 including Tkinter. Players can use the ZIP under Releases.

```powershell
py -3.10 -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install PyInstaller==6.22.3
& $py tests/regression.py
& $py -m PyInstaller --noconfirm --onefile --windowed --name StardewModManager mod_manager.pyw
.\dist\StardewModManager.exe --self-check
```

发布时将 `dist/StardewModManager.exe` 和双语使用说明放入干净的新文件夹再压缩。排除个人配置、方案和日志。

Distribute the executable and instructions in a clean folder. Leave out local settings, profiles and logs. Regression checks use sample folders and never move installed mods.
