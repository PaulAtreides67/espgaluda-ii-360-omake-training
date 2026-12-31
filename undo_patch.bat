@echo off
rem Puts the original files back. Drag the game folder onto this file.
call "%~dp0omake_patch.bat" "%~1" --undo
