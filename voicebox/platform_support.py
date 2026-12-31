"""OS services shared by the editor, renderer and local project CLI."""
from pathlib import Path
import os, re, shutil, subprocess, sys

MAC = sys.platform == 'darwin'
WINDOWS = sys.platform == 'win32'

def media_tool(name):
    if getattr(sys, 'frozen', False):
        return str(Path(sys._MEIPASS) / (name + ('.exe' if WINDOWS else '')))
    path = shutil.which(name)
    if path:
        return path
    if WINDOWS:
        return str(Path.home()/'AppData/Local/Programs/rea-video/bin'/(name+'.exe'))
    return name

def open_folder(path):
    if MAC:
        subprocess.run(['/usr/bin/open', str(path)], check=True, timeout=15)
    else:
        os.startfile(path)

def voices():
    if not MAC:
        return {'慧慧':'Microsoft Huihui','瑶瑶':'Microsoft Yaoyao','康康':'Microsoft Kangkang'}
    try:
        listing = subprocess.check_output(['/usr/bin/say','-v','?'], encoding='utf8', timeout=12)
    except (OSError, subprocess.SubprocessError):
        return {}
    found = []
    for line in listing.splitlines():
        match = re.match(r'^\s*(.+?)\s+([a-zA-Z]{2,3}[_-][A-Za-z]{2,4})\s+#', line)
        if match:
            name, lang = match.groups()
            found.append((lang.replace('-','_'),name))
    def rank(entry):
        lang, name = entry
        return (0 if lang=='zh_CN' else 1 if lang.startswith(('zh_', 'yue_')) else 2, name)
    return {f'{name} · {lang}':name for lang,name in sorted(found,key=rank)}

LOCAL_VOICES = voices()
