@echo off
echo ============================================
echo  Video Compressor -- PyInstaller Build
echo ============================================

REM Make sure PyInstaller is installed
pip show pyinstaller >nul 2>&1
if errorlevel 1 (
    echo Installing PyInstaller...
    pip install pyinstaller
)

REM Run the build
pyinstaller build.spec --clean

echo.
echo ============================================
echo  Build complete!  Output: dist\VideoCompressor.exe
echo ============================================
pause
