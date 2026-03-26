@echo off
REM 爆款视频复刻智能体 - 便携版启动脚本

echo.
echo ========================================
echo   爆款视频复刻智能体 - 便携版
echo ========================================
echo.

cd /d "%~dp0"

REM 检查Python
where python >nul 2>&1
if %errorlevel% neq 0 (
    echo 错误: 未找到Python!
    echo.
    echo 请安装Python 3.8或更高版本
    echo 下载地址: https://www.python.org/downloads/
    echo.
    pause
    exit /b 1
)

REM 检查依赖
if not exist "requirements_installed.flag" (
    echo 首次运行，安装依赖...
    python -m pip install --upgrade pip
    python -m pip install -r requirements.txt
    echo. > "requirements_installed.flag"
    echo 依赖安装完成!
)

REM 运行程序
echo.
echo 启动应用程序...
echo.
python run.py %*

echo.
if "%1"=="" pause
