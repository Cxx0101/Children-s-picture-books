"""Frozen desktop entry. Keep writable data outside the installation."""
import os
import sys
import tempfile
import traceback
from pathlib import Path

MAC = sys.platform == 'darwin'
DATA = (Path.home()/'Library/Application Support' if MAC else Path(os.environ['LOCALAPPDATA']))/'MoonPondBooks'
TEST = '--smoke-test' in sys.argv


def verify(s):
    import json
    import threading
    from urllib.request import urlopen
    m = s.movie
    assert s.catalog() == [] and not (s.D/'绘本作品库').exists()
    assert all(Path(tool).resolve().is_relative_to(Path(sys.executable).resolve().parent.parent if MAC else Path(sys.executable).parent) for tool in [m.FF,m.PROBE])
    for name in ('home.html','editor.html','work.css','home.js','edit.js','shelf.js','timeline.js',
                 'migration.html','studio.css','local.ps1','empty.svg','template.ass'):
        assert (s.D/name).is_file(), name
    s.HOME.mkdir(exist_ok=True)
    with s.ThreadingHTTPServer(('127.0.0.1',0),s.Handler) as server:
        s.HOST='127.0.0.1:'+str(server.server_port)
        threading.Thread(target=server.serve_forever,daemon=True).start()
        with urlopen('http://'+s.HOST+'/library',timeout=10) as response:
            assert json.load(response)['themes']==[]
        server.shutdown()
    b=s.create(s.theme('测试'),'测试',[dict(name='测试',duration=2,lines=[dict(role='旁白',text='你好')])])
    p=s.read(b/s.CONFIG)
    m.run('-f','lavfi','-i','color=blue:s=320x180:r=24:d=2',b/'clip.mp4')
    s.attach(b,p,'video1',b/'clip.mp4')
    s.commit(b,p)
    uid='a'*32
    m.run('-f','lavfi','-i','sine=duration=0.7',b/s.F[9]/'旁白'/(uid+'.wav'))
    result=s.runfilm(b,dict(rev=p['rev'],music=0,scenes=[[dict(role='旁白',text='你好',id=uid)]]))
    for ext in ('.mp4','.srt'):
        assert (b/s.F[13]/(result['name']+ext)).stat().st_size


def launch():
    import certifi
    os.environ.setdefault('SSL_CERT_FILE',certifi.where())
    if TEST:
        with tempfile.TemporaryDirectory() as tmp:
            os.environ['BOOK_HOME']=str(Path(tmp)/'绘本作品库')
            import studio
            verify(studio)
        return
    DATA.mkdir(parents=True,exist_ok=True)
    os.environ['BOOK_HOME']=str(DATA/'绘本作品库')
    sys.argv.append('--open')
    import studio
    studio.main()


if __name__=='__main__':
    try:
        launch()
    except Exception:
        if TEST:
            Path('smoke-error.txt').write_text(traceback.format_exc(),encoding='utf8')
            sys.exit(1)
        DATA.mkdir(parents=True,exist_ok=True)
        log=DATA/'startup.log'
        log.write_text(traceback.format_exc(),encoding='utf8')
        msg=f'工作室启动失败，请检查端口 8770 是否被占用。错误记录位于 {log}'
        if MAC:
            import subprocess
            subprocess.run(['/usr/bin/osascript','-e','on run argv','-e','display alert "月亮池" message (item 1 of argv)','-e','end run',msg])
        else:
            import ctypes
            ctypes.windll.user32.MessageBoxW(None,msg,'月亮池',16)
        sys.exit(1)
