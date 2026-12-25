"""Use the adjoining local MartyPC install and the repository's XT test harness."""
import os,sys,subprocess
from pathlib import Path
from disk import disk
game=Path(__file__).resolve().parent
os.chdir(game)
out=game/'build'
src=(game/'../../CGA Image Studio/Source/external').resolve()
marty=src/'martypc'
media=marty/'install/media'
rom=media/'roms/GLaBIOS/GLABIOS_0.2.6_8XC.ROM'
boot=media/'floppies/cga_studio_dos_boot.dsk'
disk(out/'test.dsk',{f.name:f.read_bytes() for f in [out/'SLEIGH.COM',out/'SLEIGH.FX']},boot)
deps=marty/'target/release/deps'
tools=src/'marty-toolchain'
rustc=tools/'rustup/toolchains/1.92.0-x86_64-pc-windows-msvc/bin/rustc.exe'
lib=next((tools/'cargo/registry/src').glob('*/windows_x86_64_msvc-0.52.6/lib'))
common=next(deps.glob('libmarty_common-*.rlib'))
host=(game/'../tests/marty_probe.rs').read_text(encoding='utf8').split('    // The generated polling player')[0]
host=host.replace('config.machine_type = MachineType::Ibm5160;', '''config.machine_type = MachineType::Ibm5160;
    config.keyboard=Some(marty_core::machine_config::KeyboardConfig{
        kb_type:marty_core::device_types::keyboard::KeyboardType::ModelF,layout:"us".to_string(),
        typematic:false,typematic_delay:None,typematic_rate:None});''')
host=host.replace('let video = if Config.get_machine_turbo() { VideoType::MDA } else { VideoType::CGA };','let video = VideoType::CGA;')
source=host+(game/'probe.rs').read_text(encoding='utf8')
def check_digits(raw,x,y,value):
    digits=(out/'digits.bin').read_bytes()
    for i,c in enumerate(value):
        for row in range(7):
            a=(y+row)%2*8192+((y+row)//2)*80+x+2*i
            b=int(c)*14+row*2
            assert raw[a:a+2]==digits[b:b+2], (x,y,value,i,row)

def check_homes(raw,count):
    # Between BEST and the right margin only the four live digits may change.
    sky=(out/'sky.bin').read_bytes()
    check_digits(raw,59,191,f"{count:04}")
    for y in range(191,198):
        start=(y%2)*8192+80*(y//2)
        row=raw[start:start+80].hex()
        baseline=sky[y*80:y*80+80].hex()
        assert row[94:118]==baseline[94:118] and row[134:]==baseline[134:]
        assert row[113:118]=='00000' and row[133:136]=='000' and row[155:]=='00000'
    assert any(raw[(y%2)*8192+80*(y//2)+56] for y in range(192,197))

def verify_counters(raw,fields,score):
    def check(x,y,value):check_digits(raw,x,y,value)
    check(43,9,f"{fields['gifts']:04}")
    check(60,9,f"{score:06}")
    check(33,191,f"{score:06}")
    check_homes(raw,1000)
    check(12,191,"12")
    check(18,191,"57")

for turbo in ([sys.argv[1]=='8'] if len(sys.argv)>1 else [False,True]):
    tag="8" if turbo else "4"
    probe=out/f'flight{tag}.rs'
    probe.write_text(source.replace('ClockingMode::Cycle','ClockingMode::Dynamic') if turbo else source,encoding='utf8')
    exe=out/f'flight{tag}.exe'
    subprocess.run([rustc,'--edition=2021','-Awarnings','-L',f'native={lib}','-C','opt-level=3',
        '-C','panic=abort','-L',f'dependency={deps}','--extern',f'marty_common={common}',
        '--extern',f'marty_core={deps}/libmarty_core.rlib',probe,'-o',exe],check=True)
    for mode in (sys.argv[2:] or (['sunrise'] if turbo else ['hungry','pause','perfect'])):
        prefix=out/(mode+('8' if turbo else '4'))
        env={k:v for k,v in os.environ.items() if not k.startswith('PCM2PIT_')}
        env['PLAY']=mode
        if turbo:env['PCM2PIT_PROBE_XT8']='1'
        with prefix.with_suffix('.log').open('w') as log:
            r=subprocess.run([exe,rom,out/'test.dsk',out/'SLEIGH.COM',prefix],env=env,
                             text=True,stdout=log,stderr=subprocess.STDOUT,timeout=1000)
        text=prefix.with_suffix('.log').read_text()
        if r.returncode: raise RuntimeError(text[-900:])
        assert 'exit DOS, BIOS mode 3' in text
        result=next(line for line in text.splitlines() if line.startswith('end frame'))
        print(prefix.name,result)
        fields={k:int(v) for k,v in (token.split('=') for token in result.split()[1:])}
        assert fields['peak'] < (399708 if turbo else 238632)
        if mode in ('perfect','sunrise'):
            assert fields['frame']==15546
            assert fields['gifts']==(1000 if mode=='perfect' else 999)
            assert min(fields['energy'],fields['magic'])>0
        else:
            assert 0 in (fields['energy'],fields['magic'])
        if mode=='hungry': assert not fields['energy'] and fields['magic']
        if mode=='pause':
            assert not fields['magic'] and fields['energy']
            assert 'retry energy=32 magic=32 hits=0 score=0 best=75' in text
        check_homes(Path(str(prefix)+"1.vram").read_bytes(),0)
        panel={'perfect':3,'sunrise':2}.get(mode,0 if not fields['energy'] else 1)
        for frame,pic in ([(9999,panel),(9998,4)] if mode=='pause' else [(9999,panel)]):
            raw=Path(str(prefix)+str(frame)+'.vram').read_bytes()
            if pic in (2,3):
                score=int(next(line for line in text.splitlines() if line.startswith('route=')).split('score=')[1])
                verify_counters(raw,fields,score)
            expected=(out/f'p{pic}.bin').read_bytes()
            for j in range(44):
                y=j+78
                p=8192*(y%2)+80*(y//2)+8
                assert raw[p:p+64]==expected[j*64:(j+1)*64]
print("All requested CGA checks passed.")


