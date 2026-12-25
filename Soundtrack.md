# Sleigh Ride | Midnight Express

The input is Chris's 43,089-byte slayride.mid. The game preloads the selected version before graphics setup. Each loops every 10,065 ticks of the existing clock (about 167.75 seconds), including the original pickup and ending rests. The music continues during pauses and retries. Esc restores DOS. Version 1.0 ships the four game streams.

| Sound key | Hardware | File | Bytes | Arrangement |
|---|---|---|---:|---|
| 1 | PC speaker | NIGHT.PIT | 20,130 | Single melody only on PIT channel 2, with priority for game effects |
| 2 | AdLib | NIGHT.OPL | 23,426 | Six OPL2 melodic voices and hardware percussion shared with effects |
| 3 | Sound Blaster | NIGHT.OPL | 23,426 | Same music with digital effects on DMA 1 |
| 4 | MT-32 | NIGHT.MT | 37,606 | Eight factory parts on channels 2 through 9 and percussion on 10 |
| 5 | Tandy | NIGHT.PSG | 14,676 | Melody, walking bass, short piano harmonies and noise percussion, plus separate PC speaker effects |

The MT-32 arrangement maps all 5,005 source attacks. It remaps the unsupported jingle percussion to maracas and moves the electric snare to the acoustic snare. The UART stream limits bursts to 18 bytes per tick. The busiest attacks can move up to three ticks. The standalone MT-32 MIDI uses the same event schedule at nominal 60 Hz. No ROMs are included. Use the standard MT-32 channel and preset settings.

The speaker interrupt reads one 16-bit PIT divisor per tick. A zero silences the gate. Unchanged values cost no port writes. Effects borrow the speaker while the cursor keeps moving, then the song resumes at its current position. No new timer, sample mixing, MIDI parsing or disk reads run in the interrupt.

The other three streams use a duration and count followed by bytes for PSG and MPU, or register/value pairs for OPL2. The foreground services those streams. The OPL2 path programs six patches during the opening rest. Sound selection 5 writes to C0h and should only be used with a compatible PSG.

## Roland game effects

The four effects use pairs of factory rhythm sounds over channel 10. The launch pairs a rim shot with a muted conga. A delivery combines a clap and tambourine. A pickup uses a short whistle and claves. A crash combines a low tom and electric snare. Each event has an independent release timer. The eight keys are separate from the music drums, and the player releases active pairs on exit. The cues run in the foreground with no new interrupt or samples. The standalone MIDI contains the music only.

## Four-voice Tandy arrangement

The lead follows the opening bells, brass, organ and strings one phrase at a time. Its timed writes and the noise track match the previous four-voice version. The walking bass still starts two octaves up to fit the PSG.

The original chromatic approach notes sometimes rub against the melody in this register. At about 0:34 the old bass played A-flat against G. The revised bass takes G from the piano under that same melody. Across the key changes, 48 bass notes move one semitone and one moves two semitones, each to a pitch class in the piano at that instant. Three early releases avoid clipping the next pickup. The seventh chords remain.

At conversion time, a backing voice can move one divider step toward a pure octave or fifth under a sustained lead. Each pitch stays within five cents of equal temperament. The Tandy player still sets a fixed period once per attack. All octave pairs now have exact divider ratios. The update requires no extra game-time computation.

The third oscillator takes one quiet note from a piano chord only when the melody and bass are both steady. These accents last 5 to 11 ticks and start at least 36 ticks apart. The noise generator follows selected percussion hits from the MIDI, using fixed noise rates independent of the third tone. Each hit fades in three ticks. The opening percussion break at 0:11.65 through 0:18.07 leaves all three pitched voices silent.

Run `python check_tandy.py "slayride.mid"` after building. The test decodes all 10,065 ticks and checks 430 lead attacks, 443 bass attacks, 186 harmony accents and 367 noise hits. All four voices overlap for 471 ticks (4.7% of the loop). The player sends at most 11 PSG bytes in a tick. The updated stream was tested with all six display modes and mounted from both disk sizes in DOSBox Staging.

## Single-note speaker arrangement

The speaker plays the same lead an octave lower. The solo continuation of the opening tune is carried over from the second MIDI channel. The last note of that pickup releases early to avoid a sustained speaker buzz. The music rests from 0:08.45 to 0:18.07. No accompanying bass, simulated percussion, chord fills or rapid note switching remain. The separate gameplay sound effects are unchanged.

Run `python check_speaker.py "slayride.mid"` to verify all 440 notes against the original note starts. Every attack lasts at least three 60 Hz ticks. The old reduction had 1,133 attacks, including 201 single-tick blips.

## Validation

Before the separate house artwork update, the stock-speed MartyPC 8088 run completed 1,000 deliveries in 15,546 active frames with 194,225 points. The busiest measured update and render took 210,908 clocks of a 238,632-clock frame budget. The music wrapped four times. A separate pause and retry test averaged 169,825 clocks per update with music and 169,015 with the same binary and NIGHT.PIT removed. The difference was 810 clocks or 0.34% of the frame budget over 198 frames. Those measurements cover the update and render window.

DOSBox Staging checked all 30 display and sound selections with effects and a moving music cursor. Both FAT12 disk sizes loaded in Tandy mode. The four score files are unchanged from the tuned Tandy release. Physical controller and Roland hardware tests are still pending.

## Rebuild

In this source directory run `python build.py "slayride.mid"` with Pillow, FFmpeg and NASM available. The four optional arguments after the MIDI are existing local effect recordings. Run `python smoke.py` for the DOSBox Staging checks. The project-specific MartyPC harness requires the original sibling checkouts and boot image.

The original Midnight Express vocal recording and its MIDI draft are separate from this build.

