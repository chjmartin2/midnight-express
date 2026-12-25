# Midnight Express

## Current Goal
Release Midnight Express v1.0 for DOS with both disk sizes and a seven-mode launch trailer.

## What Works Now
- Video 3 and 7 share the same RGB art. Option 7 passed 147,009 live attribute stores with no active-video overlap in MartyPC.
- Fast RGB reached 20 FPS at both test clocks. NO SNOW reached 8.42 FPS on the emulated XT and 12.06 in the turbo simulation.
- All house colors have plain sides before and after delivery. Checked all six display paths.
- PC speaker, Tandy PSG, AdLib and MT-32 loop in game. Sound Blaster uses FM plus DMA effects.
- Both FAT12 disk sizes verified. DOSBox Staging passed all 35 display/audio selections and both RGB menu paths.
- The 4.77 MHz MartyPC speaker run delivered to 1,000 homes. See Soundtrack.md for measurements.
- Four-channel Tandy playback passed all six display modes and both mounted disks in DOSBox Staging.
- Gravis and joystick input passed 28 simulated checks at each of two speeds. Keyboard stays active.
- Four Roland effects passed MIDI overlap, retrigger, tick wrap and shutdown tests with local ROMs.
- A simulated pad run in mode 44 started, steered, fired, paused, resumed, crashed and retried with the MT-32 song advancing.

## Active Experiments
Check RGB snow and responsiveness at 4.77 and 8 MHz on original hardware, plus joystick centering and effect levels.

## Next Release / Open Blockers
Check real Tandy audio routing, MPU-401 serial timing, ColorPlus and an original XT.

## Direction Changes
2026-12-24 | Adopted the existing Sleigh Ride MIDI for gameplay and added a 720 KiB disk alongside the 360 KiB image.

2026-12-24 | Tandy now uses only melody and bass. Removed the counterline, noise percussion and rest-filling notes.
2026-12-24 | PC speaker now plays just the melody and leaves room for the existing game effects.
2026-12-24 | Restored the third tone and noise for short, quiet accents while preserving the Tandy duet.
2026-12-24 | Revoiced 49 Tandy bass notes from the MIDI piano chords and refined the backing dividers.
2026-12-24 | Added game port A support and independent MT-32 effects with dedicated rhythm keys.
2026-12-24 | CGA RGB now queues changed colors in RAM and sends them during vertical blanking.
2026-12-24 | Restored fast RGB on 3, added NO SNOW on 7 and reduced redundant redraws across all modes.
2026-12-25 | Packaged v1.0 and captured seven video selections and five sound devices under emulation.
