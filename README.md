# Commando · From the C64 SID to the arcade Z80

Could the arcade version of *Commando* play Rob Hubbard’s Commodore 64 theme and still have room for the gunfire?

The answer fits in **one 16 KiB sound ROM**. The arcade Z80 runs a new sequencer and the two Yamaha YM2203 chips generate the music live. The main game program stays untouched.

The World set still sends command `$21` for gameplay music. The sound driver now plays the first of the three C64 subtunes. The arcade opening jingle, later-area tracks and gameplay effects remain in place.

## Listen to the theme

The [sound ROM](cm02_Hubbard_Z80.bin) is ready to play. Extract the ZIP, open a terminal in the project folder and install the Python player dependencies once.

```sh
python -m pip install -r requirements.txt
```

On Windows, double-click [Play.bat](Play.bat). On any platform, you can launch the player with this command.

```sh
python player/commando_sound_player.py --experimental --roms cm02_Hubbard_Z80.bin
```

The theme starts automatically. Press **Space** to stop, select **Game start** and press **Enter** to hear the arcade jingle hand over to the C64 theme.

Try muting **4, 5 and 6** together. You’ll hear how much of the instrument sound comes from the second Yamaha chip. To isolate one complete voice, leave just **1 + 4**, **2 + 5** or **3 + 6** audible. Keys **7** and **8** toggle the sound effects on each chip.

### Try it in MAME

1. Make a separate copy of your World `commando.zip` and keep the original intact.
2. Copy `cm02_Hubbard_Z80.bin` to a temporary folder and rename the copy to `cm02.9f`.
3. Replace `cm02.9f` at the root of the test archive. Launch the World set using that archive.

MAME will report a checksum mismatch because it expects Capcom’s original sound program. Both files are 16,384 bytes.

| Sound ROM | CRC32 |
|---|---|
| Capcom World original | `F9CC4A74` |
| C64 theme replacement | `73EF5E7F` |

## How it works

We ran Hubbard’s 6510 music player in Python and traced its writes to the SID. That captured what happens *between* notes, including pulse-width sweeps, vibrato, slides and short bursts of noise. The Z80 recreates these effects using the arcade hardware. It needs neither a C64 emulator nor a recording during playback.

**Three voices, six FM channels.** Each SID voice drives one four-operator channel on each Yamaha chip. The first chip supplies the lower harmonics and the second adds upper harmonics. The chips’ separate sound generators handle the arcade effects.

**Finding room.** The [pattern packer](compact.py) combines common note lengths and instrument selections into short codes. That shrinks 1,290 bytes of pattern data to 772. Including the order lists, pointers and header, the song occupies 966 bytes. We also reclaimed space at `$1B89` because the World game routine at `$8674` returns before sending effect command `$0C`. The sound driver now ignores that command.

**Keeping time.** The board generates about 238.55 sound interrupts per second. The [Z80 sequencer](driver.asm) adds 131 to a counter on each interrupt. Whenever it reaches 625, the driver subtracts 625 and advances the music. This averages 50 updates per second. Updating the three voices on successive interrupts spreads the work over about 8.4 ms.

### Why the bells were so difficult

The C64 routine at `$535E` can add an octave before looking up a frequency. For some high bell notes, the index runs past the frequency table into **changing player RAM**. The same written note can therefore ring differently on successive strikes.

The Z80 uses pattern position, repeat count and note timing to approximate those pitches. The [bell test](check_bells.py) follows two complete loops. All 1,842 comparable bell updates per loop fell within one semitone of the SID reference.

## Rebuild from source

This step is optional. The [builder](build.py) uses Python 3, the supplied `driver.hex`, your original World `commando.zip` and the matching 4,222-byte `Commando.sid`. It checks both inputs and refuses to overwrite an existing output file.

```sh
python build.py commando.zip Commando.sid rebuilt.bin
```

If you edit [driver.asm](driver.asm), install `pyz80==1.3.0` and run `python assemble.py` before rebuilding. For the optional checks, run the following commands from the project folder.

```sh
python -m pip install z80==1.2.0 py65
python verify.py commando.zip Commando.sid rebuilt.bin
python check_pitch.py Commando.sid rebuilt.bin
python check_bells.py Commando.sid rebuilt.bin
python check_ending.py Commando.sid rebuilt.bin
```

## What the tests showed

- All 3,217 note attacks matched the source patterns. The three voices return to the start after 3,936 rows, or 3 minutes 56.16 seconds.
- The [mix test](mix_check.py) measured the replacement theme at −26.5 LUFS and the arcade original at −26.6 LUFS. The scripted effects produced identical audio samples.
- The theme and short effects test stayed within the emulated interrupt budget. The opening handover and sustained effects stress test exceeded it on some interrupts. See the [timing results](results.txt).

The theme played in MAME. The final volume adjustment was verified in the software model. Testing on an original PCB remains open.

## Trying this with another game

Trace the command that starts the music and find out which channels the effects use. Measure the busiest interrupt while both play together. A tune that fits in ROM can still take too long to play.

Record each voice separately, too. That exposed a vibrato bug here. We were adding a small adjustment to the high byte of the Yamaha pitch word and accidentally changing octaves. Every note in the sequence was correct, so checking the notes alone had missed it.

## Credits

Capcom created the original arcade game. Rob Hubbard composed the Commodore 64 theme. This project builds on the [Commando disassembly](https://github.com/mikeybabes/commando).

All rights remain with their respective owners. For a public source release, omit original ROMs, SID files and generated ROM images. Rights-holder concerns will be reviewed promptly and disputed material removed or amended as appropriate.
