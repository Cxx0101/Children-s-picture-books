## 选择安装包

| 电脑 | 下载文件 |
| --- | --- |
| Windows 10 / 11 x64 | MoonPond-Windows-x64-Setup.exe |
| Mac 使用 Apple 芯片（M 系列） | MoonPond-macOS-arm64.pkg |
| Mac 使用 Intel 芯片 | MoonPond-macOS-x64.pkg |

安装后从 Windows 开始菜单或 Mac「应用程序」打开 MoonPond（月亮池绘本工作室），工作室会在默认浏览器打开。可在首页点击「退出工作室」。无需另装 Python、Homebrew、FFmpeg 或其他开发工具。

安装包没有附带绘本、录音或账号密钥。首次运行会创建空作品库，可在首页打开目录。Windows 数据存放在 `%LOCALAPPDATA%\MoonPondBooks`，Mac 数据存放在 `~/Library/Application Support/MoonPondBooks`。迁移前请退出新旧工作室，先备份再复制「绘本作品库」。云端配音需要自行配置平台凭证，本机配音依赖系统已安装的音色。

本版没有商业代码签名或 Apple 公证，系统可能提示无法验证发布者。请从本仓库下载并核对 SHA256SUMS.txt。Mac 如遇系统阻止，在确认来源后可使用「系统设置 → 隐私与安全性 → 仍要打开」。

本版通过安装后的空库、创建绘本、1080p 测试视频和字幕导出检查。安装包内包含 [FFmpeg 和 FFprobe](https://github.com/eugeneware/ffmpeg-static/releases/tag/b6.1.1) 及其许可说明。下方自动生成的 Source code 为源码，普通使用请选择上表中的文件。
