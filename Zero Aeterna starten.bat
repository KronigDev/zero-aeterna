@echo off
rem The finished program if it has been built (tools/release/build.sh), otherwise the project itself.
if "%GODOT%"=="" set "GODOT=E:\tools\godot-4.8\Godot_v4.8-stable_win64.exe"
if exist "%~dp0.build\release\Zero Aeterna\Zero Aeterna.exe" (
	start "" "%~dp0.build\release\Zero Aeterna\Zero Aeterna.exe"
) else (
	start "" "%GODOT%" --path "%~dp0game"
)
