@echo off
chcp 65001 >nul
setlocal EnableDelayedExpansion

REM ========== 可配置：打包输出目录（最终可运行的程序将复制到此） ==========
set "OUTPUT_DIR=%~dp0release"

cd /d "%~dp0"

if not exist "qt_spy.pro" (
    echo 错误: 未找到 qt_spy.pro，请在 qt_spy 目录下执行本脚本。
    
    exit /b 1
)

if not defined QTDIR set "QTDIR=E:\Qt\5.15.2\mingw81_64"
if not defined MINGW set "MINGW=%QTDIR%\..\..\Tools\mingw810_64"
if not exist "%QTDIR%\bin\qmake.exe" (
    echo 错误: 未找到 Qt，请确认 QTDIR 指向 mingw81_64 目录。
    echo 当前 QTDIR=%QTDIR%
    echo 若 Qt 安装在其他路径，请先执行: set QTDIR=你的路径\5.15.2\mingw81_64
    
    exit /b 1
)
if not exist "%MINGW%\bin\g++.exe" (
    echo 错误: 未找到 MinGW，请确认存在: %MINGW%\bin\g++.exe
    
    exit /b 1
)

set "PATH=%MINGW%\bin;%QTDIR%\bin;%PATH%"

if not exist build mkdir build
cd build

echo [1/3] qmake ...
"%QTDIR%\bin\qmake.exe" ..\qt_spy.pro -spec win32-g++ CONFIG+=release
if errorlevel 1 (
    echo qmake 失败。
    
    exit /b 1
)

echo [2/3] make ...
mingw32-make
if errorlevel 1 (
    echo make 失败。
    
    exit /b 1
)

echo [3/3] 打包 Qt 依赖并复制到指定目录 ...
if not exist "release\qt_spy.exe" (
    echo 错误: 未生成 qt_spy.exe
    
    exit /b 1
)

REM 与之前一致：在 build 目录下用相对路径调用 windeployqt，便于其正确解析
"%QTDIR%\bin\windeployqt.exe" --release release\qt_spy.exe 2>nul
if errorlevel 1 (
    echo windeployqt 失败，改为手动复制 Qt 运行时...
    copy /Y "%QTDIR%\bin\Qt5Core.dll" release\ >nul
    copy /Y "%QTDIR%\bin\Qt5Gui.dll" release\ >nul
    copy /Y "%QTDIR%\bin\Qt5Network.dll" release\ >nul
    copy /Y "%QTDIR%\bin\Qt5Widgets.dll" release\ >nul
    if not exist release\platforms mkdir release\platforms
    copy /Y "%QTDIR%\plugins\platforms\qwindows.dll" release\platforms\ >nul
    copy /Y "%MINGW%\bin\libgcc_s_seh-1.dll" release\ >nul 2>nul
    copy /Y "%MINGW%\bin\libstdc++-6.dll" release\ >nul 2>nul
    copy /Y "%MINGW%\bin\libwinpthread-1.dll" release\ >nul 2>nul
    echo 手动复制完成。
)

REM 复制到指定输出目录（当前目录为 build，release 即 build\release）
set "BUILD_RELEASE=%~dp0build\release"
if not exist "%OUTPUT_DIR%" mkdir "%OUTPUT_DIR%"
echo 正在复制到: %OUTPUT_DIR%
xcopy /E /Y /Q "release\*" "%OUTPUT_DIR%\" >nul
if errorlevel 1 (
    echo 复制到输出目录失败。
    
    exit /b 1
)

echo.
echo ========== 打包完成 ==========
echo 可执行目录: %OUTPUT_DIR%
echo 运行: "%OUTPUT_DIR%\qt_spy.exe"
echo.
