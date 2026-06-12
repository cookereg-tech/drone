@echo off
REM FlightDeck build script - produces dist\FlightDeck.exe (single file, windowed)
REM Run from the project root on Windows with Python 3.11+ on PATH.

echo === Installing dependencies ===
pip install -r requirements.txt || goto :error

echo === Generating icon ===
python scripts\generate_icon.py || goto :error

echo === Building FlightDeck.exe ===
pyinstaller --noconfirm --clean ^
    --onefile --windowed ^
    --name FlightDeck ^
    --icon assets\flightdeck.ico ^
    --add-data "assets\flightdeck.ico;assets" ^
    main.py || goto :error

echo.
echo Build complete: dist\FlightDeck.exe
echo (The app creates its "data" folder next to the exe on first run.)
goto :eof

:error
echo Build failed.
exit /b 1
