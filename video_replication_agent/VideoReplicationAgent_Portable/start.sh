#!/bin/bash
# 爆款视频复刻智能体 - 便携版启动脚本

echo ""
echo "========================================"
echo "   爆款视频复刻智能体 - 便携版"
echo "========================================"
echo ""

cd "$(dirname "$0")"

# 检查Python
if ! command -v python3 &> /dev/null && ! command -v python &> /dev/null; then
    echo "错误: 未找到Python!"
    echo ""
    echo "请安装Python 3.8或更高版本"
    echo "下载地址: https://www.python.org/downloads/"
    echo ""
    exit 1
fi

# 使用python3或python
if command -v python3 &> /dev/null; then
    PYTHON_CMD="python3"
else
    PYTHON_CMD="python"
fi

# 检查依赖
if [ ! -f "requirements_installed.flag" ]; then
    echo "首次运行，安装依赖..."
    $PYTHON_CMD -m pip install --upgrade pip
    $PYTHON_CMD -m pip install -r requirements.txt
    touch "requirements_installed.flag"
    echo "依赖安装完成!"
fi

# 运行程序
echo ""
echo "启动应用程序..."
echo ""
$PYTHON_CMD run.py "$@"

echo ""
