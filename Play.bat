@echo off
cd /d "%~dp0"
python player\commando_sound_player.py --roms cm02_Hubbard_Z80.bin --experimental
if errorlevel 1 pause
