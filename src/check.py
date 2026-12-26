import hashlib, json, subprocess, tomllib
from pathlib import Path
from github_source import fetch

board=tomllib.loads(fetch('JohnLeeeeeee678/UniXNU-raphael','a369063a23e8e30e5a5c3a6035c0d569a3b994cb','board.toml').decode())['board']
source='eb489285a1d9153872f00c93ebb519a269b249b5'
ipsw=tomllib.loads(fetch('none24smu/UniXNU-zeta',source,'board.toml').decode())['ipsw']
if (board['name'],board['soc'])!=('raphael','SM8150'):
    raise ValueError('wrong hardware')
if (ipsw['product'],ipsw['version'],ipsw['build'])!=('iPhone18,2','26.5.2','23F84'):
    raise ValueError('wrong iPhone configuration')
if not (ipsw['url'].startswith('https://updates.cdn-apple.com/') and
        ipsw['url'].endswith('/iPhone18,2_26.5.2_23F84_Restore.ipsw')):
    raise ValueError('wrong restore URL')
dtb=fetch('Project-Aloha/mu_aloha_platforms','0b79812897177e9fdd1fb8cb02f05f5338322541','Platforms/SurfaceDuo1Pkg/Device/xiaomi-raphael/DeviceTreeBlob/Android/android-raphael.dtb')
if len(dtb)<1024 or dtb[:4]!=bytes.fromhex('d00dfeed'): raise ValueError('invalid DTB')
if hashlib.sha256(dtb).hexdigest() != "5cc6d2f1b7fcd10ab8e36a31659be09cf349c1fdf6e6122d25f6eee243d334ae": raise ValueError("unexpected Aloha DTB")
Path("build").mkdir(exist_ok=True)
Path("build/aloha.dtb").write_bytes(dtb)
out=Path('report')
out.mkdir(exist_ok=True)
def convert(fmt,data):
    return subprocess.run(['dtc','-q','-I',fmt,'-O','dtb' if fmt=='dts' else 'dts'],input=data,stdout=subprocess.PIPE,check=True).stdout
dts=convert('dtb',dtb)
rebuilt=convert('dts',dts)
if convert('dtb',rebuilt)!=dts: raise ValueError('DTB roundtrip failed')
result=dict(board=board,reference_commit=source,iphone_metadata={key:ipsw[key] for key in ('product','version','build','url')},firmware_verified=False,sha256=hashlib.sha256(dtb).hexdigest(),dtb_roundtrip=True,boot_verified=False,ios26_image=False)
print(json.dumps(result,indent=2))
(out/'check.json').write_text(json.dumps(result,indent=2))
