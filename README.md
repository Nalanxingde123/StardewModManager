# Stardew Mod Manager · 星露谷物语模组开关器

[中文](#中文) · [English](#english) · **[下载 Windows x64 · Download ZIP](https://github.com/Nalanxingde123/StardewModManager/releases/download/v1.0.0/StardewModManager-v1.0.0-Windows-x64.zip)** · [Releases](https://github.com/Nalanxingde123/StardewModManager/releases)

适用于安装了 SMAPI 的《星露谷物语》。本工具使用 AI 辅助制作。  
For Stardew Valley with SMAPI. Made with AI assistance.

## 中文

单人档装了很多模组，联机时只想留几款？把两套勾选分别存为「单人」和「联机」，换档前载入对应方案，检查列表后点「应用勾选」。

### 它怎么开关模组？

**禁用就是把整个模组文件夹搬出 `Mods`，启用时再搬回来。** SMAPI 下次启动时会从 `Mods` 加载模组。模组目录里的配置文件也跟着移动。

| 操作 | 文件夹去向（以示例模组 BerryBaskets 为例） |
| --- | --- |
| 禁用 | `Mods/BerryBaskets` → `Mods.disabled/BerryBaskets` |
| 启用 | `Mods.disabled/BerryBaskets` → `Mods/BerryBaskets` |
| 确认整理重复副本 | 选中的旧版移到游戏目录下的 `Mods.duplicates` |

**删除工具不会自动还原模组。** 如需恢复，请先退出游戏，再把所需文件夹移回 `Mods`。如果已有同名文件夹，先比较版本与配置，避免直接覆盖。需要保留的模组请勿随同 `Mods.disabled` 或 `Mods.duplicates` 一起删除。

![中文界面，含单人和联机方案、勾选列表及重复提示](docs/preview-zh.png)

*离线演示使用虚构模组。截图中 Valley Tea 已勾选但尚未应用，所以当前状态仍显示「已禁用」。*

### 使用步骤

1. 先退出游戏，备份重要存档和模组。把安装包解压到可写的独立目录，双击 `StardewModManager.exe`。不用放进 `Mods`。
2. 确认自动识别的 Steam 路径。如果找错了，点「选择目录」，选中包含 `Mods` 的游戏根目录。右上角可切换中文和英文。
3. 点击一行或按空格修改勾选。保存方案会记录当前勾选的文件夹名。改名后请重新保存方案。
4. 载入方案或选择「载入全部禁用」后，点击「应用勾选」才会移动文件夹。「全部启用」和「全部禁用」会在确认后立即执行。
5. 核对状态，再用 SMAPI 启动游戏。工具不检查模组依赖，进入存档前请确认必需的模组都已启用。

「处理重复」根据 `manifest.json` 中的 `UniqueID` 检查同时启用的副本。仅当普通单模组目录中有唯一最高数字版本时，才会提议移走较旧的副本。组合包、版本不明或最高版本并列时保留原位，交由你判断。整理前请核对版本和配置。

升级工具时可保留程序旁的 `config.json` 和 `profiles.json`。建议使用普通文件夹，避免目录联接和符号链接。

### 反馈和致谢

本工具使用 AI 辅助制作。感谢参与测试和反馈的玩家。已用模拟模组测试移动、冲突与失败回滚，尚未用真实存档验证。请通过 [Issues](https://github.com/Nalanxingde123/StardewModManager/issues) 或 <cranekele@gmail.com> 反馈，并在分享日志前隐去个人路径。

## English

Save separate mod selections for solo and co-op games. Before switching saves, load the matching profile, review the selection and click **Apply changes**.

### How switching works

**Disabling a mod moves its entire folder out of `Mods`. Enabling it moves the folder back.** On the next launch, SMAPI loads mods from `Mods`. Configuration files inside each mod folder travel with it.

| Action | Example folder movement |
| --- | --- |
| Disable | `Mods/BerryBaskets` → `Mods.disabled/BerryBaskets` |
| Enable | `Mods.disabled/BerryBaskets` → `Mods/BerryBaskets` |
| Confirm duplicate cleanup | Selected older copies move to `Mods.duplicates` in the game folder. |

**Removing the manager leaves mods where they are.** To restore a mod manually, close the game and move its folder back into `Mods`. Check versions and settings before resolving any folder name conflicts. Keep both storage folders until you have recovered everything you need.

![English interface showing profiles, duplicate versions and one pending change](docs/preview-en.png)

*Offline preview with fictional mods. Valley Tea is checked but still disabled until you apply the change.*

### Getting started

1. Close the game and back up important saves and mods. Extract the ZIP to a writable folder outside `Mods`. Run `StardewModManager.exe`.
2. Click **English** in the upper right. Check the detected Steam path. If necessary, use **Choose folder** to select the game folder containing `Mods`.
3. Click a row or press Space to toggle a selection. Profiles store folder names. Save the profile again after renaming a folder.
4. Loading a profile or selecting **Load all off** changes the checkboxes only. Click **Apply changes** to move folders. **Enable all** and **Disable all** take effect as soon as you confirm.
5. Verify the list before launching through SMAPI. Check your save's dependencies manually.

**Review duplicates** compares the `UniqueID` in active manifests. For individual mods with one highest numeric version, you can move the older copies after reviewing the list. Bundles, unknown versions and ties require manual review.

Keep `config.json` and `profiles.json` beside the executable when upgrading. Use regular folders and avoid symlinks and junctions.

### Feedback and credits

This tool was made with AI assistance. Thanks to everyone who tests it. Folder moves, conflicts and rollback were tested with sample mods. Testing with a live save is pending. Report issues via [GitHub Issues](https://github.com/Nalanxingde123/StardewModManager/issues) or <cranekele@gmail.com>. Remove personal paths from logs before sharing.
