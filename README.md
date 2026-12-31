# 月亮池 · 绘本工作室

在本地浏览器中创建绘本、编排分镜、管理角色和配乐、录制或合成对白，导出带字幕的 1080p 视频。工作室支持 Windows 和 macOS。

## 直接安装

打开 [GitHub Releases](https://github.com/Cxx0101/Children-s-picture-books/releases/latest)，按电脑类型选择附件。无需单独安装 Python 或 FFmpeg。

| 系统 | 安装包 |
| --- | --- |
| Windows x64 | [Windows 安装程序](https://github.com/Cxx0101/Children-s-picture-books/releases/latest/download/MoonPond-Windows-x64-Setup.exe) |
| Mac · Apple 芯片 | [Apple Silicon 安装包](https://github.com/Cxx0101/Children-s-picture-books/releases/latest/download/MoonPond-macOS-arm64.pkg) |
| Mac · Intel | [Intel 安装包](https://github.com/Cxx0101/Children-s-picture-books/releases/latest/download/MoonPond-macOS-x64.pkg) |

安装后从 Windows 开始菜单打开「月亮池绘本工作室」，或从 Mac 的「应用程序」打开 MoonPond。编辑界面会在默认浏览器打开。关闭浏览器标签页后工作室仍会运行。退出前请等待保存及导出完成，在首页点击「退出工作室」。

安装版首次启动会在当前账户下新建空库，点击首页「打开作品库文件夹」可查看。Windows 的数据目录为 `%LOCALAPPDATA%\MoonPondBooks`，Mac 的数据目录为 `~/Library/Application Support/MoonPondBooks`。从源码版迁移时，退出工作室并备份已有数据后，再复制「绘本作品库」。两种版本共用本机端口，同一时间请只运行一个版本。

## 从源码运行

### Windows

安装能通过 `python` 命令运行的 Python 3.10 或更高版本，以及带有 libx264 和 ass 滤镜的 FFmpeg。确保在终端能运行 `ffmpeg` 和 `ffprobe`。在项目目录执行以下命令安装依赖。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

双击「启动绘本工作室.cmd」。

### macOS

双击「启动绘本工作室.command」。首次使用时按提示准备依赖。如果缺少 Homebrew，请按 [Homebrew 官网](https://brew.sh/) 的说明安装。如果下载 ZIP 后启动文件没有执行权限，可在项目目录运行 `bash 启动绘本工作室.command`。

## 开始创作

保留启动窗口，打开 [工作室首页](http://127.0.0.1:8770/)，先创建主题，再新建绘本。本机配音可离线使用。豆包和 MiniMax 需要自行配置凭证，并可能产生费用。

首次启动会自动创建空的「绘本作品库」。作品、录音、导出、备份和本机依赖均不随源码分发。迁移作品时先退出工作室，另行备份并复制作品库。平台凭证需在新电脑上重新配置。

详见[绘本工作室使用说明](绘本工作室使用说明.md)。
