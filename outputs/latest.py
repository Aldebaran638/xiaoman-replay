import sys, subprocess, re, shutil
from pathlib import Path
from replay import run,root
from recordings import existing,digest
import os
serial=os.environ.get('ANDROID_SERIAL')
def adb(*args):
    return subprocess.check_output(['adb',*args],encoding='utf8',errors='replace').strip()
def main():
    if not serial:raise SystemExit('Set ANDROID_SERIAL to your device serial first.')
    devices=[line.split()[0] for line in adb('devices').splitlines() if line.endswith('\tdevice')]
    device=next((s for s in devices if adb('-s',s,'shell','getprop','ro.serialno')==serial),None)
    if not device:
        for line in adb('mdns','services').splitlines():
            if line.startswith('adb-'+serial+'-') and '_adb-tls-connect.' in line:
                addr=line.split()[-1]
                adb('connect',addr)
                if adb('-s',addr,'shell','getprop','ro.serialno')==serial:
                    device=addr
                    break
    if not device:raise SystemExit('请检查 iQOO 无线调试和 Wi-Fi 后重试。')
    folder='/sdcard/Pictures/Screenshots/Games/'
    clips=adb('-s',device,'shell','ls',folder).splitlines()
    name=max((s for s in clips if re.fullmatch(r'Screenrecording_\d{8}_\d{6}_com\.tencent\.tmgp\.sgame\.mp4',s)),default=None)
    if not name:raise SystemExit('没有找到王者录屏。')
    remote=folder+name
    def size():return int(adb('-s',device,'shell','stat','-c','%s',remote))
    n=size()
    def phone_hash():
        result=adb('-s',device,'shell','sha256sum',remote).split()[0].lower()
        if not re.fullmatch('[0-9a-f]{64}',result):raise ValueError('手机文件校验失败')
        return result
    work=root.parent/'work'
    found=existing(work,n,phone_hash)
    if found:
        print('已导入，直接打开历史复盘。')
        run([found]);return
    dst=work/name
    if dst.exists():
        sha=phone_hash()
        if dst.stat().st_size!=n or digest(dst)!=sha:
            dst=work/(Path(name).stem+'-'+sha[:12]+'.mp4')
            if dst.exists() and digest(dst)!=sha:raise SystemExit('文件名冲突，未覆盖。')
    if not dst.exists():
        if shutil.disk_usage(dst.parent).free<n+512*1024**2:raise SystemExit('磁盘空间不足。')
        part=dst.with_suffix('.mp4.part')
        subprocess.run(['adb','-s',device,'pull',remote,str(part)],check=True)
        if part.stat().st_size!=n or size()!=n:raise SystemExit('文件仍在变化，结束录屏后请重试。')
        part.replace(dst)
    if dst.stat().st_size!=n:raise SystemExit('本地已有不同大小的同名录像，已保留。')
    run([dst])
if __name__=='__main__':main()
