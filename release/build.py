"""Build from a clean checkout on a native GitHub runner."""
from pathlib import Path
import gzip, os, platform, shutil, subprocess, sys
from urllib.request import urlopen

mac = sys.platform=='darwin'
arch = 'arm64' if platform.machine().lower()=='arm64' else 'x64'
target = ('darwin-' if mac else 'win32-')+arch
root = Path.cwd()
out = root/'out'
out.mkdir(exist_ok=True)
vendor = root/'vendor'
vendor.mkdir(exist_ok=True)
url = 'https://github.com/eugeneware/ffmpeg-static/releases/download/b6.1.1/'

def run(*args, **kw):
    print(*args,flush=True)
    subprocess.run(args,check=True,**kw)

args=[sys.executable,'-m','PyInstaller','--name','MoonPond','--noconfirm','--windowed','--onedir','--noupx',
      '--hidden-import','sqlite3','--collect-data','certifi']
for name in ['ffmpeg','ffprobe']:
    dest=vendor/(name if mac else name+'.exe')
    with urlopen(url+name+'-'+target+'.gz',timeout=120) as stream, gzip.GzipFile(fileobj=stream) as gz, dest.open('wb') as f:
        shutil.copyfileobj(gz,f)
    dest.chmod(0o755)
    run(dest,'-version')
    args+=['--add-binary',str(dest)+os.pathsep+'.']
for suffix in ['LICENSE','README']:
    dest=vendor/('FFmpeg.'+suffix)
    dest.write_bytes(urlopen(url+target+'.'+suffix,timeout=45).read())
    args+=['--add-data',str(dest)+os.pathsep+'.']
for file in 'home.html editor.html work.css home.js edit.js shelf.js timeline.js migration.html studio.css local.ps1 empty.svg template.ass'.split():
    args+=['--add-data','voicebox/'+file+os.pathsep+'.']
if mac:
    args+=['--osx-bundle-identifier','io.github.cxx0101.MoonPond','--hidden-import','keyring.backends.macOS']
run(*args,'voicebox/desktop.py')
app=root/'dist'/('MoonPond.app' if mac else 'MoonPond')
for p in app.rglob('*'):
    if p.name in ('绘本作品库','绘本备份','takes','keys.bin') or p.suffix.lower() in ('.sqlite3','.mp4','.wav','.mp3','.srt'):
        raise ValueError(p)
if mac:
    run('codesign','--verify','--deep','--strict',app)
    pkg=out/f'MoonPond-macOS-{arch}.pkg'
    run('pkgbuild','--component',app,'--identifier','io.github.cxx0101.MoonPond','--version','1.0.0','--install-location','/Applications',pkg)
    run('sudo','installer','-pkg',pkg,'-target','/')
    exe=Path('/Applications/MoonPond.app/Contents/MacOS/MoonPond')
else:
    iscc=shutil.which('iscc') or r'C:\Program Files (x86)\Inno Setup 6\ISCC.exe'
    run(iscc,'release/windows.iss')
    folder=Path(os.environ['RUNNER_TEMP'])/'测试安装 MoonPond'
    run(next(out.glob('*.exe')),'/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/DIR='+str(folder),timeout=150)
    exe=folder/'MoonPond.exe'
try:
    run(exe,'--smoke-test',cwd=out,timeout=150)
finally:
    if (out/'smoke-error.txt').exists():
        print((out/'smoke-error.txt').read_text('utf8'))
        sys.exit(1)
print('Installed app passed offline smoke test:',target)
