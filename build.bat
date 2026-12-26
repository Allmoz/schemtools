@echo off
for /d /r "src" %%d in (__pycache__) do @if exist "%%d" rd /s /q "%%d"
py -m zipapp src -p "/usr/bin/env python3" -c -o "schemtools.pyz"
