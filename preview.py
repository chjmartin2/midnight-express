"""Decode a raw MartyPC video RAM capture with the adjacent CGA Image Studio."""
from pathlib import Path
from typing import *
import math,sys
from PIL import Image
lines=Path(__file__).resolve().parents[2]/'CGA Image Studio/Source/cga_v167.py'
code=lines.read_text(encoding='utf8')
# Import only the standalone decoder functions on a headless build host.
import ast
for n in ast.parse(code).body:
    if isinstance(n,(ast.ClassDef,ast.FunctionDef)) and n.name in ('_ReCompositeContextPy','_re_byte_clamp') or isinstance(n,ast.Assign) and getattr(n.targets[0],'id','').startswith('_RE_'):
        exec(compile(ast.Module(body=[n],type_ignores=[]),str(lines),'exec'))
def composite_context(new_cga=True):
    ctx=_ReCompositeContextPy()
    ctx.adjust(hue_offset_deg=0,saturation=100,brightness=0,contrast=100,sharpness=0,new_cga=new_cga)
    ctx.update_cga16_color(1)
    return ctx

if __name__=="__main__":
    ctx=composite_context("--old" not in sys.argv)
    for arg in sys.argv[1:]:
        if arg=='--old':continue
        path=Path(arg)
        vram=path.read_bytes()
        out=Image.new('RGB',(640,200))
        pixels=[]
        for y in range(200):
            p=y//2*80+(y%2)*8192
            scan=[15 if a&b else 0 for a in vram[p:p+80] for b in (128,64,32,16,8,4,2,1)]
            pixels.extend(t[:3] for t in ctx.decode_scanline_rgba(border=0,in_rgbi=scan))
        out.putdata(pixels)
        out.resize((640,480),Image.Resampling.NEAREST).save(path.with_suffix('.png'))
