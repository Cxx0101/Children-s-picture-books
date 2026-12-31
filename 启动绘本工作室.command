#!/bin/bash
set -eu
cd "$(dirname "$0")"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
export PYTHONUTF8=1
fail() { echo "$1" >&2; exit 1; }
[[ "$(uname -s)" == Darwin ]] || fail "这是 Mac 启动器。Windows 请运行启动绘本工作室.cmd。"
if command -v brew >/dev/null; then
  prefix="$(brew --prefix)"
  export PATH="$prefix/opt/ffmpeg-full/bin:$prefix/opt/python@3.12/bin:$PATH"
fi
find_python() {
  for p in python3.12 python3.13 python3.14 python3; do
    command -v "$p" >/dev/null || continue
    [[ "$(command -v "$p")" != /usr/bin/python3 ]] || continue
    if "$p" -c 'import sys; sys.exit(sys.version_info < (3,10))'; then
      command -v "$p"
      return 0
    fi
  done
  return 1
}
media_ok() {
  ffprobe -version >/dev/null 2>&1 &&
  ffmpeg -hide_banner -filters 2>/dev/null | grep -Eq '[[:space:]]ass[[:space:]]' &&
  ffmpeg -hide_banner -encoders 2>/dev/null | grep -Eq '[[:space:]]libx264[[:space:]]'
}
missing=()
find_python >/dev/null || missing+=(python@3.12)
media_ok || missing+=(ffmpeg-full)
if (( ${#missing[@]} )); then
  command -v brew >/dev/null || fail "请先从 https://brew.sh/ 安装 Homebrew，再重新打开本文件。"
  echo "首次运行需要安装 ${missing[*]}。"
  read -r -p "使用 Homebrew 安装？[Y/n] " answer
  case "$answer" in n|N|no|NO) exit 1;; esac
  brew install "${missing[@]}"
  hash -r
fi
python_bin="$(find_python)" || fail "需要 Python 3.10 或更高版本。"
media_ok || fail "请安装含 ass、libx264 的 FFmpeg 和 ffprobe。可运行 brew install ffmpeg-full。"
envdir="$HOME/Library/Application Support/MoonPondBooks/venv-$("$python_bin" -c 'import sys; print(sys.implementation.cache_tag)')-$(uname -m)"
if ! "$envdir/bin/python" -c 'import sys' 2>/dev/null; then
  "$python_bin" -m venv "$envdir"
fi
py="$envdir/bin/python"
if ! "$py" -c 'import numpy; from keyring.backends.macOS import Keyring' 2>/dev/null; then
  echo "正在安装绘本工作室专用依赖…"
  "$py" -m pip install 'numpy>=1.26,<3' 'keyring>=25,<27'
fi
echo "请保留此窗口。按 Control+C 退出绘本工作室。"
exec "$py" -B -X utf8 voicebox/studio.py --open
