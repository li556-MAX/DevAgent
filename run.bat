@echo off
chcp 65001 >nul 2>&1
title DevAgent - 本地开发智能助手

echo ============================================
echo   DevAgent 一键启动脚本
echo ============================================
echo.

:: 检查 Python 环境
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python 未安装或不在 PATH 中
    echo 请安装 Python 3.8+ 并添加到系统 PATH
    pause
    exit /b 1
)

:: 检查虚拟环境
if not exist "venv" (
    echo [INFO] 首次运行，正在创建虚拟环境...
    python -m venv venv
    if errorlevel 1 (
        echo [ERROR] 创建虚拟环境失败
        pause
        exit /b 1
    )
    echo [OK] 虚拟环境创建成功
)

:: 激活虚拟环境
call venv\Scripts\activate.bat

:: 安装依赖
echo [INFO] 检查依赖...
pip install -r requirements.txt --quiet 2>nul

:: 检查 .env 配置
if not exist ".env" (
    echo.
    echo [WARN] 未检测到 .env 配置文件
    echo [INFO] 已生成 .env.example 模板，请复制为 .env 并填写配置：
    echo       copy .env.example .env
    echo.
    if not exist ".env.example" (
        python -c "from utils.env_loader import generate_env_example; generate_env_example()"
    )
)

:: 启动程序
echo.
python main.py

:: 退出
echo.
pause
