"""Measure active-video collisions in the unmodified DOS COM using MartyPC.
Use a Visual Studio x64 native tools prompt and the local verify.py toolchain.
"""
import os,re,sys,subprocess
from pathlib import Path
from disk import disk
game=Path(__file__).resolve().parent
os.chdir(game)
out=game/'build'
projects=Path(os.environ.get('SLEIGH_PROJECTS',r'D:\RetroComputerist\Projects'))
src=projects/'CGA Image Studio/Source/external'
marty=src/'martypc'
media=marty/'install/media'
rom=media/'roms/GLaBIOS/GLABIOS_0.2.6_8XC.ROM'
boot=media/'floppies/cga_studio_dos_boot.dsk'
before='--baseline' in sys.argv
fast='--fast' in sys.argv
name='before' if before else 'fast' if fast else 'guard'
binary=out/('before.com' if before else 'SLEIGH.COM')
lst=(out/('before.lst' if before else 'listing.txt')).read_text()
if before:
    offsets=[re.search(r'\.attr:\s*\d+\s+([A-F0-9]{8})\s+A4',lst)[1]]
elif fast:
    offsets=re.findall(r'\.fast_store[^:]*:\s*\d+\s+([A-F0-9]{8})\s+A4',lst)
    assert len(offsets)==80
else:
    offsets=re.findall(r'\.snow_(?:store[^:]*|tail):\s*\d+\s+([A-F0-9]{8})\s+A[4A]',lst)
    assert len(offsets)==17
fallback=0 if before else int(re.search(r'\.blind:\s*\d+\s+([A-F0-9]{8})\s+AD',lst)[1],16)+256
stores=','.join(str(int(x,16)+256) for x in offsets)
test=out/(name+'.dsk')
disk(test,{'SLEIGH.COM':binary.read_bytes(),'NIGHT.PIT':(out/'NIGHT.PIT').read_bytes()},boot)
raw=test.read_bytes()
assert raw.count(b'@SLEIGH 21')==1
test.write_bytes(raw.replace(b'@SLEIGH 21',b'@SLEIGH 31' if before or fast else b'@SLEIGH 71'))
deps=marty/'target/release/deps'
tools=src/'marty-toolchain'
rustc=tools/'rustup/toolchains/1.92.0-x86_64-pc-windows-msvc/bin/rustc.exe'
lib=next((tools/'cargo/registry/src').glob('*/windows_x86_64_msvc-0.52.6/lib'))
common=next(deps.glob('libmarty_common-*.rlib'))
host=(projects/'IBM PC PCM2PIT Encoder/tests/marty_probe.rs').read_text(encoding='utf8').split('    // The generated polling player')[0]
host=host.replace('config.machine_type = MachineType::Ibm5160;', '''config.machine_type = MachineType::Ibm5160;
    config.keyboard=Some(marty_core::machine_config::KeyboardConfig{
        kb_type:marty_core::device_types::keyboard::KeyboardType::ModelF,layout:"us".to_string(),
        typematic:false,typematic_delay:None,typematic_rate:None});''')
host=host.replace('let video = if Config.get_machine_turbo() { VideoType::MDA } else { VideoType::CGA };','let video = VideoType::CGA;')
source=host+Path('snow_probe.rs').read_text()
for turbo in (False,True):
    tag='8' if turbo else '4'
    probe=out/f'snow{tag}.rs'
    exe=probe.with_suffix('.exe')
    body=source.replace('ClockingMode::Cycle','ClockingMode::Dynamic') if turbo else source
    if not exe.exists() or not probe.exists() or probe.read_text()!=body:
        probe.write_text(body)
        subprocess.run([rustc,'--edition=2021','-Awarnings','-L',f'native={lib}','-C','opt-level=3',
            '-C','panic=abort','-L',f'dependency={deps}','--extern',f'marty_common={common}',
            '--extern',f'marty_core={deps}/libmarty_core.rlib',probe,'-o',exe],check=True)
    env=dict(os.environ,RGB_STORE=stores,RGB_FALLBACK=str(fallback))
    if turbo:env['PCM2PIT_PROBE_XT8']='1'
    if not (before or fast) and '--inspect' not in sys.argv:env['CHECK_BLANK']='1'
    result=subprocess.run([exe,rom,test,binary,out/'test'],env=env,capture_output=True,timeout=140)
    print(result.stdout.decode(),result.stderr.decode(),flush=True)
    result.check_returncode()

