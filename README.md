# Midnight Express

**[Release notes](RELEASE.md)** · **[Playing guide](PLAY.TXT)** · **[Audio and build notes](Soundtrack.md)**

![Midnight Express running in EGA mode under DOSBox Staging](Flight.png)

Pass 1,000 homes with energy and magic left to see sunrise. Deliver to all 1,000 for the Perfect Night ending. See [PLAY.TXT](PLAY.TXT) for controls, scoring and sound card settings.

## Version 1.0 for DOS

Extract the ZIP and start PLAY.CMD in Windows with DOSBox Staging installed, or run SLEIGH.COM from the game directory in DOS. Pick one of the seven video choices and five sound options. See [Soundtrack.md](Soundtrack.md) for the four arrangements, rebuild command, timing measurements and tests.

The FAT12 data images NIGHT720.IMG and NIGHT360.IMG contain the same game and music. Use either disk with an existing DOS installation. The Windows launcher is in the ZIP.

Version 1.0 uses four existing Windows Media UI effects in launch, delivery, pickup and crash order. They are Windows Navigation Start, ding, Windows Information Bar and Windows Recycle. Pass four existing local WAV paths in that order to build.py to replace them. The packer resamples to unsigned 8-bit mono at 8 kHz and trims silence. The generated build and release directories are ignored by Git.

## Hardware setup

For the Gravis PC GamePad or a two-axis joystick, use game port A at 201h. Release the pad or center the stick before choosing sound. The game measures each axis independently and uses a 25% dead zone on each side of center. Use standard 2- or 4-button mode. J detects and centers the controller again. K disables it. The keyboard remains available throughout.

Any button starts or retries. Buttons 1 and 3 launch a present. Buttons 2 and 4 toggle pause. Steering supports diagonals. The game samples both axes in one bounded loop per active frame. Button edges are checked during foreground service, including on the pause and title screens.

Use `SLEIGH 44` for Tandy graphics and Roland MT-32 audio, or `SLEIGH 45` to use Tandy sound. DOSBox Staging uses automatic joystick selection. Connect a controller before starting the launcher.

After building, `python check_pad.py` tests the controller with simulated game-port signals. `python check_mtfx.py` verifies the MIDI bytes and captures the four hardware effects with the local ROMs. `python check_flight.py` scripts a Tandy and MT-32 run with simulated controller input. The latter two tests require NumPy and the local MT-32 ROMs.

The DOS menu accepts digits, Enter for each default or Esc to go back. `SLEIGH 23` chooses video 2 and sound 3 directly. PLAY.CMD asks first so DOSBox Staging starts with the correct machine, composite decoder and MIDI device. It passes the selection to DOS so the menu appears once. Staging uses EGA to preview option 6. Native DOS uses the ColorPlus driver for that choice.

| Key | Video | Path |
|---|---|---|
| 1 | CGA Composite (Old) | 640x200 burst, alternate phase patterns for early boards |
| 2 | CGA Composite (New) | 640x200 burst, original phase patterns |
| 3 | CGA 160x100 RGB | Direct attribute writes, highest speed, possible snow on original CGA |
| 4 | Tandy | BIOS 08h, packed 160x200, 16 colors |
| 5 | EGA/VGA | BIOS 0Dh, planar 320x200, 16 colors |
| 6 | Plantronics ColorPlus | BIOS 04h with bit 4 of 3DDh, dual-plane 320x200, 16 colors |
| 7 | CGA 160x100 RGB NO SNOW | Queue changed attributes and write during blanking |

[Native 320 artwork](wide_art.py) gives EGA and ColorPlus independent RGBI colors at all 320 horizontal positions. The title, terrain, actors, cottages, digits, panels and sunrise have their own artwork. The [planar renderer](wide.inc) uses a 32,000-byte packed work page with 160 bytes per row. Each four-pixel step keeps the original movement, landing zones and timing. The CGA and Tandy renderers retain their original artwork. CGA RGB remaps small labels so all five rows remain readable.

The title and background each occupy 32,000 bytes on disk. The 48,424-byte sprite bank mirrors the embedded assets from the first sleigh through the pause panel at twice the byte stride. The background reuses space occupied by the embedded graphics after adapter selection. The effects-only game fits its original 256 KiB free-memory budget. The selected soundtrack uses the song segment and moves the native bank above the DMA segment, requiring up to 320 KiB free.

EGA stores both alignments of each house in off-screen VRAM and copies four planes with write mode 1. ColorPlus keeps both planes of each house in RAM. The two-plane mapping follows the [ColorPlus notes](https://seasip.info/VintagePC/plantronics.html). Check red/green and blue/intensity ordering on the intended clone. Both planar paths and tweaked RGB can advance multiple simulation steps per redraw on slower hardware. Physical XT display rates remain unmeasured.

## Graphics comparison

Run `python smoke.py --modes` after building to make [the one-minute preview](mode_preview.py). It requires NumPy and the adjacent CGA Image Studio decoder in addition to the Windows test setup. Each 10-second section shows the title for 1.5 seconds and 170 gameplay frames at 20 fps. Identical controls produce five deliveries and three pickups in each section.

The diagnostic captures the game's output after each redraw in DOSBox Staging. It bypasses the frame wait, so the video does not measure hardware speed. The composite views use the old and new decoder profiles. CGA RGB reads text attributes, Tandy reads packed pixels, and EGA reads four planes. ColorPlus uses the two simulated planes in RAM. The test checks the decoded planar images against each other and their packed pages, and counts neighboring pixels that differ within each formerly doubled pair. The preview plays the existing Sound Blaster samples at the recorded frame boundaries. Run `python mode_preview.py` to re-encode the saved captures.

On 2026-12-24 the plain-sided houses passed the six-mode preview check. Both native drivers matched across 171 captured screens, with 4,233 to 4,594 horizontal pairs of different colors per screen. The three cottage colors share the same wall outline before and after delivery. Trees remain in the background. A physical ColorPlus check is still open.

## Display and timing

The code targets the 8086 instruction set, including the 8088. BIOS mode 6 and CGA mode control 1Ah enable the 640 by 200 one-bit raster with NTSC color burst. Art uses four phase-locked dots per color cell for 160 by 200 logical color positions. Every sprite moves in whole bytes. The background stays in place while the homes and pickups scroll. A RAM copy of the sky keeps sprite erasure off the display. Only small rectangles and the moving houses are transferred during play.

PIT channel 0 runs at 1,193,182 / 19,886 Hz. Every third tick advances play. Fractional carry chains the original BIOS clock handler. IRQ1 tracks make and break codes including individual Space presses. Esc restores the clock, interrupts and color text mode. Allow 256 KiB free, or 320 KiB with native 320-pixel graphics.

### Choosing CGA RGB timing

Both RGB choices use the same 16 colors and the same 80-column text mode, with two scanlines per character and blink off. With PC speaker audio, start fast RGB with `SLEIGH 31` or NO SNOW with `SLEIGH 71`. With MT-32, use `SLEIGH 34` or `SLEIGH 74`. The first six video numbers still select the same adapters.

Option 3 sends just the affected regions without waiting for retrace. Option 7 keeps an 8,000-byte mirror in the old title scratch space, queues changed cells and checks for vertical blanking at 3DAh before writing. Neither path reads the live text page. Both briefly turn off video during a full page replacement such as a restart.

MartyPC measured the following rates over 120 gameplay redraws with PC speaker audio. The PIT still advances play 20 times per second. The turbo test uses a modified system crystal and gives only an approximate indication of timing on a real 8 MHz machine.

| Emulated CPU | RGB before snow control | Previous NO SNOW | Option 3 now | Option 7 now |
|---|---:|---:|---:|---:|
| 4.77 MHz | 14.25 | 7.30 | 20 | 8.42 |
| 7.99 MHz | 20 | 11.09 | 20 | 12.06 |

Run `python check_snow.py` for option 7 or add `--fast` for option 3 in a Visual Studio x64 tools prompt with the local MartyPC setup. The test watches the start and end of live attribute stores in the shipping COM. Option 7 had no active-video overlaps or timeout fallbacks across 147,009 stores. On a physical card check the roofs and HUD while steering and firing, then pause and resume.

### Reducing redraws

All display paths skip unchanged meters, counters and clock fields. Overlapping sleigh rectangles are copied once. A stationary sleigh still updates when the animation changes or another sprite crosses it. New black pixels still erase old colors. The direct displays copy words where possible. The planar house stamps clear their trailing edge during normal scrolling, with a full clear when a jump exceeds the spare space. RGB skips the gaps between houses except after a full street clear.

Run `python smoke.py --frames` for a deterministic replay through all seven choices, including a comparison of both RGB outputs. The six visual styles in the preview remain the same. Use `python smoke.py --rate` for the time to execute 169 uncapped steps with the PC speaker at 4,000 DOSBox cycles. The previous and new counts in PIT ticks were 26 to 18 for both composite options and Tandy, 273 to 74 for EGA and 129 to 51 for simulated ColorPlus. These measure work per replay in DOSBox. Hardware frame rates depend on the adapter and CPU.

## Sound and music

The PC speaker uses PIT channel 2 with a short list of divisors measured from the four existing recordings. The AdLib effects use OPL2 hardware percussion. MT-32 sends percussion strikes and releases over MPU-401 UART at 330h on MIDI channel 10. DOSBox Staging can use the local MT-32 ROMs. No ROMs ship in the ZIP. The local profile disables Tandy sound so the DAC cannot displace the Sound Blaster on DMA 1.

The Sound Blaster driver handles 8-bit DMA 1 and IRQ 5 or 7. The sample bank sits at a physical 64 KiB boundary. DOSBox Staging's SB2 device passed the DSP reset, four separate playback completion interrupts and OPL2 timer probe. To repeat it, assemble `nasm -DSOUNDTEST -f bin soundtest.asm -o build/TEST.COM` from this directory. Run TEST.COM with SLEIGH.FX under DOSBox and inspect AUDIO.LOG. The expected result is `DSP +   DMA ++++   OPL +`.

## Survival tuning on 2026-12-24

Only active simulation frames count. Pausing freezes the town, resource drain and clock. A retry resets the difficulty and score while keeping the best score for this session. The HUD shows minutes and seconds, four digits each for delivered and passed homes, and six digits for points. A house counts as passed when it exits the left edge. A survivor who missed a house gets the regular sunrise. The special ending depends on successful deliveries to all 1,000 different homes.

A bow and warm windows confirm each drop. The pink house gets a red box with a gold bow, the blue house a mint box with a red bow, and the green house a purple box with a cyan bow. Undelivered homes keep the striped target.

| Flight time | Town speed | Energy per second | Magic per second |
|---|---:|---:|---:|
| Start | 1.00x | 3.17 | 3.17 |
| 1:00 | 1.50x | 4.33 | 4.33 |
| 2:00 | 2.00x | 6.35 | 6.35 |
| 3:00 | 2.50x | 10.99 | 14.38 |
| 6:00 | 2.59x | 11.40 | 19.00 |
| Final house | 2.81x | 12.35 | 20.59 |

The town accelerates by one starting speed every 120 seconds for the first three minutes. The slope then drops to 1/16 of that rate. Fractional steps accumulate in RAM. The largest displacement is three CGA bytes, covered by the trailing erase strip of each building. Both drains rise more sharply from 2:15. The late-game limits are measured per distance, so both gauges can still be sustained.

- Roof centers are 38 bytes apart. Magic drain is capped at 6,000/16,384 units per byte, averaging at most 13.92 between roofs. A delivery restores 15.
- A cane starts at x=92. Including two bytes of step overshoot, 94 bytes cost at most 20.66 energy at 3,600/16,384 units per byte. A cane restores 22.
- A miss costs three magic. Both gauges hold 32. Individual landing intervals vary with aim and steering. A reserve helps cover a late pickup.

### Simulated play

Run `python balance.py 1000`. Each modeled player holds x at 10, steers toward candy canes and aims once per roof. The average profile uses three frames of release timing scatter, a six-frame steering delay and a 12% chance of ignoring a new cane. The strong profile uses one frame, three frames and 1.5% respectively. Timing errors are Gaussian. These results describe seeded simulations. Human playtesting remains open.

| Profile | Mean run | Median | 10th to 90th percentiles | Successful throws | Canes caught |
|---|---:|---:|---:|---:|---:|
| Average | 61.8 s | 62.6 s | 16.8 to 105.3 s | 67.2% | 89.9% |
| Strong | 180.4 s | 179.9 s | 163.1 to 198.7 s | 93.8% | 98.7% |

Two additional scripts predict exact travel during each drop. One delivers to every house and one skips house 10. Both collect 577 canes and complete the route at frame 15,546, about 12:57 before the sunrise animation.

## Compiled game checks

| Scripted MartyPC run | Deliveries | Active frames | Score | Peak frame clocks |
|---|---:|---:|---:|---:|
| 4.773 MHz, Perfect Night | 1,000 | 15,546 | 194,225 | 207,869 |
| 7.994 MHz, Sunrise | 999 | 15,546 | 193,845 | 211,225 |

Both ended with 24 energy and 17 magic. The full stock-speed replay verified the [three rooftop gifts](Perfect-Night.png) against the sprite data. Both runs included the revised counter spacing and lettering. The planar house cache was added afterward. The crash, pause and retry checks passed on the updated build at both speeds.

The full-route probe supplies arrow and Space input at the same latches used by the IRQ1 handler. It checks each active frame against independent scroll and drain calculations. The shorter crash, pause and retry tests send keyboard events through the emulated Model F. Both configurations use GLaBIOS, CGA, simulated DRAM refresh and wait states. The 7.994 MHz test uses dynamic CGA clocking. The stock test uses cycle clocking.

Run `python verify.py` from a Visual Studio x64 Native Tools prompt after building. This uses the local CGA Image Studio checkout's MartyPC core, Rust toolchain, GLaBIOS and private DOS boot template. The disk distributed with the game contains no firmware or operating system. To select only the two crash tests at turbo speed, run `python verify.py 8 hungry pause`.

DOSBox Staging launched the release in composite graphics mode 06h with OPL2 and SB2 enabled. The current music timing tests are recorded in Soundtrack.md.

Run `python smoke.py` after building to check both DOS menu pages and all 35 combinations on the local Staging 0.83.0 installation. The diagnostic exercises all four effects and captures the title, starting HUD, moving actors and a simulated ending with clipped houses. It compares VRAM with the logical page, including all EGA planes. For ColorPlus it redirects the 32 KiB of video writes into ordinary RAM, since this Staging build lacks that adapter. This checks the bytes and addressing only. The full 1,000-house tests use the separate MartyPC harness.

On 2026-12-24 both setup pages and the original 24 pairings passed the diagnostic. Video 5 also passed with `SLEIGH_EGA_MACHINE=svga_s3`. The extracted Windows launcher selected Tandy + Sound Blaster against the diagnostic at the shipped cycle setting. A separate SB2 check reported all four completion interrupts. The startup and finish HUD checks cover both 0000 and 1000 with clear pixels on either side.
