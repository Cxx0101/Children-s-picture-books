"""Credentials belong to the OS user, never to the book."""
import ctypes as c, json, os, uuid
from pathlib import Path
from platform_support import MAC
if MAC:
    from keyring.backends.macOS import Keyring
    KEYCHAIN=Keyring()
    SERVICE='MoonPondBooks'
    ACCOUNT='studio-credentials'
else:
    VAULT=Path(os.environ['LOCALAPPDATA'])/'MoonPondBooks'/'keys.bin'
class Blob(c.Structure):
    _fields_=[('size',c.c_uint32),('ptr',c.c_void_p)]
def transform(raw,encrypt):
    buf=c.create_string_buffer(raw)
    src=Blob(len(raw),c.addressof(buf))
    dst=Blob()
    api=c.windll.crypt32
    call=api.CryptProtectData if encrypt else api.CryptUnprotectData
    if not call(c.byref(src),None,None,None,None,1,c.byref(dst)):
        raise RuntimeError('Windows 无法处理本机凭证，请检查登录账户')
    try:return c.string_at(dst.ptr,dst.size)
    finally:c.windll.kernel32.LocalFree(c.c_void_p(dst.ptr))
def load():
    if MAC:
        try:obj=json.loads(KEYCHAIN.get_password(SERVICE,ACCOUNT) or '{}')
        except Exception:raise RuntimeError('无法读取 Mac 钥匙串，请解锁并允许工作室访问凭证') from None
    else:
        if not VAULT.exists():return {}
        obj=json.loads(transform(VAULT.read_bytes(),False))
    return {k:tuple(v) if isinstance(v,list) else v for k,v in obj.items()}
def write(values):
    if MAC:
        try:
            if any(values.values()):
                KEYCHAIN.set_password(SERVICE,ACCOUNT,json.dumps(values))
            elif KEYCHAIN.get_password(SERVICE,ACCOUNT) is not None:
                KEYCHAIN.delete_password(SERVICE,ACCOUNT)
        except Exception:raise RuntimeError('无法更新 Mac 钥匙串，请检查访问权限') from None
        return
    data=transform(json.dumps(values).encode(),True)
    VAULT.parent.mkdir(parents=True,exist_ok=True)
    temp=VAULT.with_suffix('.'+uuid.uuid4().hex)
    temp.write_bytes(data)
    temp.replace(VAULT)
