"""Reproduce the same eight seconds of play on all six DOS display drivers."""
from pathlib import Path
import struct
import subprocess
import wave

import numpy as np
from balance import HEIGHTS, distance, fall


def controls(count):
    y, cx, cane, roof, last = 63, 63, 0, 45, -6
    moves = bytearray()
    for n in range(1, count + 1):
        cy = HEIGHTS[cane]
        d = (int(y + 4 < cy) - int(y > cy + 4)) if cx <= 75 else 0
        y += 3 * d
        cx -= distance(n) - distance(n - 1)
        if cx < 0 or (6 <= cx <= 27 and -14 <= cy - y <= 20):
            cx, cane = 92, cane % 16 + 1
        age = fall(y)
        aim = distance(n + age) + 16 + (age + 1) // 2
        shoot = roof - aim <= 3 and n >= last + 6
        if shoot:
            roof += 38
            last = n
        moves.append((d < 0) + 2 * (d > 0) + 4 * shoot)
    return moves


def read_pages(work, mode):
    size = {5: 32000, 6: 32768}.get(mode, 16384)
    buf = np.fromfile(work / f'mode{mode}.bin', dtype=np.uint8)
    # The title is captured before the replay loop starts logging effects.
    ref = 32000 if mode >= 5 else 16384
    stride = ref + size
    data = buf[stride:].reshape(-1, stride + 2)
    assert len(data) == (work / 'moves.bin').stat().st_size + 1
    pages = np.vstack([buf[:stride], data[:, :stride]])
    return pages[:, :ref], pages[:, ref:], data[:, -2:].copy().view('<i2').ravel()


def packed(page):
    rows = np.arange(200)
    start = (rows % 2) * 8192 + (rows // 2) * 80
    return page[:, start[:, None] + np.arange(80)]


def dots(a):
    return np.stack([a >> 4, a & 15], axis=-1).reshape(*a.shape[:-1], -1)


def decode(work, mode):
    shadow, video, events = read_pages(work, mode)
    logical = dots(shadow.reshape(-1, 200, 160) if mode >= 5 else packed(shadow))
    if mode < 3:
        assert np.array_equal(video, shadow)
        return packed(video), events
    if mode == 3:
        assert np.all(video[:, :16000:2] == 222)
        pixels = dots(video[:, 1:16000:2].reshape(-1, 100, 80))
        expected = np.empty_like(pixels)
        for s, table in [(slice(0, 1), 'rtitle'), (slice(1, None), 'rfield')]:
            offsets = np.fromfile(work / (table + '.bin'), dtype='<u2', count=100)
            expected[s] = dots(shadow[s, offsets[:, None] + np.arange(80)])
    elif mode == 4:
        pixels = dots(packed(video))
        expected = logical
    elif mode == 5:
        planes = np.unpackbits(video.reshape(-1, 4, 200, 40), axis=-1)
        pixels = sum(planes[:, i] << i for i in range(4))
        expected = logical
    else:
        def pairs(page):
            a = packed(page)
            return ((a[..., None] >> np.array([6, 4, 2, 0], dtype='u1')) & 3).reshape(-1, 200, 320)
        rg, ib = pairs(video[:, :16384]), pairs(video[:, 16384:])
        pixels = (rg & 1) * 4 + (rg & 2) + (ib & 1) + (ib & 2) * 4
        expected = logical
    np.testing.assert_array_equal(pixels, expected, err_msg=f'mode {mode} video memory')
    return pixels, events


MODES = [
    ('CGA Composite  /  Old', '640 × 200', 'NTSC ARTIFACT COLOR'),
    ('CGA Composite  /  New', '640 × 200', 'NTSC ARTIFACT COLOR'),
    ('CGA RGB', '160 × 100', 'HALF-BLOCK TEXT'),
    ('Tandy', '160 × 200', 'PACKED PIXELS'),
    ('EGA / VGA', '320 × 200', 'NATIVE ART  /  FOUR PLANES'),
    ('Plantronics ColorPlus', '320 × 200', 'NATIVE ART  /  SIMULATED'),
]
RGBI = np.frombuffer(bytes.fromhex(
    '000000 0000aa 00aa00 00aaaa aa0000 aa00aa aa5500 aaaaaa '
    '555555 5555ff 55ff55 55ffff ff5555 ff55ff ffff55 ffffff'
), 'u1').reshape(16, 3)
TITLE = 30
FPS = 20


def composite(new_cga):
    from preview import composite_context
    ctx = composite_context(new_cga)
    # A group of four phase-aligned output dots depends on five source
    # dots to its left and six to its right. Reuse the reference decoder.
    lut = np.empty((32768, 4, 3), dtype='u1')
    for k in range(len(lut)):
        bits = [0]*3 + [15*int(b) for b in format(k, '015b')] + [0]*6
        lut[k] = np.array(ctx.decode_scanline_rgba(0, bits)[8:12])[:, :3]

    def scan(data):
        pad = np.pad(data.astype('u4'), ((0, 0), (1, 1)))
        b = (pad[:, :-2] << 16) + (pad[:, 1:-1] << 8) + pad[:, 2:]
        index = np.stack([b >> 6, b >> 2], axis=-1) & 32767
        return lut[index].reshape(200, 640, 3)

    return scan


def banner(mode):
    from PIL import Image, ImageDraw, ImageFont
    title, size, layout = MODES[mode - 1]
    im = Image.new('RGB', (1280, 120), '#0a1325')
    draw = ImageDraw.Draw(im)
    white, ice, gold = '#f5f9ff', '#79e6ff', '#ffd056'
    big = ImageFont.truetype('segoeuib.ttf', 53)
    small = ImageFont.truetype('consolab.ttf', 26)
    digits = ImageFont.truetype('consolab.ttf', 42)
    draw.text((32, 29), f'MIDNIGHT EXPRESS   /   MODE 0{mode} OF 06', ice, small, anchor='lm')
    draw.text((32, 73), title, white, big, anchor='lm')
    draw.text((1248, 30), layout, gold, small, anchor='rm')
    draw.text((1248, 77), size, white, digits, anchor='rm')
    for i in range(6):
        x = i * 1280 // 6
        draw.rectangle((x, 114, (i+1)*1280//6-4, 119), fill=gold if i+1 == mode else '#263755')
    return np.asarray(im)


def effects(work, events):
    # Single-cycle Sound Blaster DMA replaces the previous cue on each trigger.
    bank = (work / 'SLEIGH.FX').read_bytes()
    samples = np.zeros((TITLE + len(events)) * 8000 // FPS, dtype='<i2')
    for frame in np.flatnonzero(events >= 0):
        pos, last = struct.unpack_from('<HH', bank, 4 * int(events[frame]))
        pcm = (np.frombuffer(bank[pos:pos+last+1], 'u1').astype('i2') - 128) * 195
        start = (TITLE + frame) * 8000 // FPS
        tail = samples[start:]
        tail[:] = 0
        tail[:len(pcm)] = pcm[:len(tail)]
    samples[-160:] = samples[-160:] * np.linspace(1, 0, 160)
    with wave.open(str(work / 'modes.wav'), 'wb') as f:
        f.setparams((1, 2, 8000, 0, 'NONE', ''))
        f.writeframes(samples.tobytes() * len(MODES))


def movie(work):
    from PIL import Image
    pages = []
    for mode in range(1, 7):
        raster, events = decode(work, mode)
        if mode == 1:
            baseline = events
            assert (events == 1).sum() == 5
            effects(work, events)
        else:
            np.testing.assert_array_equal(events, baseline)
        if mode in (5, 6):
            differing = (raster[:, :, ::2] != raster[:, :, 1::2]).sum(axis=(1, 2))
            assert differing.min() > 500, "native detail lost"
            print("Independent adjacent pairs", differing.min(), differing.max())
            if mode == 6:
                np.testing.assert_array_equal(raster, pages[4])
        pages.append(raster)
        print('Mode', mode, 'verified', len(raster), 'frames', flush=True)
    target = work / 'Midnight-Express-Native-320.mp4'
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
           '-s', '1280x1080', '-framerate', str(FPS), '-i', 'pipe:0', '-i', work/'modes.wav',
           '-vf', 'scale=out_color_matrix=bt709,format=yuv420p', '-c:v', 'libx264',
           '-preset', 'veryfast', '-crf', '16', '-g', '40', '-colorspace', 'bt709',
           '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac',
           '-ar', '48000', '-b:a', '96k', '-movflags', '+faststart',
           '-metadata', 'title=Midnight Express | Six graphics modes', target]
    frame = np.empty((1080, 1280, 3), dtype='u1')
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as ff:
        for mode, raster in enumerate(pages, 1):
            frame[:120] = banner(mode)
            convert = composite(mode == 2) if mode <= 2 else RGBI.__getitem__
            for i, data in enumerate(raster):
                image = Image.fromarray(convert(data))
                frame[120:] = image.resize((1280, 960), Image.Resampling.NEAREST)
                for _ in range(TITLE if i == 0 else 1):
                    ff.stdin.write(frame)
        ff.stdin.close()
        if ff.wait():
            raise RuntimeError('Could not encode the comparison')
    print(target)


if __name__ == '__main__':
    movie(Path(__file__).resolve().parent / 'build')
