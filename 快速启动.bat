@echo off
chcp 65001
echo.
echo =====================================================
echo               许可证认证系统快速启动
echo =====================================================
echo.
echo 请选择操作：
echo.
echo 1. 启动验证服务器
echo 2. 许可证生成器 (图形界面)
echo 3. 运行完整演示
echo 4. 管理后台工具
echo 5. 测试认证系统
echo 6. 查看帮助
echo 0. 退出
echo.
set /p choice=请输入选择 (0-6):

if "%choice%"=="1" goto start_server
if "%choice%"=="2" goto license_generator
if "%choice%"=="3" goto run_demo
if "%choice%"=="4" goto admin_tool
if "%choice%"=="5" goto test_system
if "%choice%"=="6" goto show_help
if "%choice%"=="0" goto exit
goto invalid_choice

:start_server
echo.
echo 启动验证服务器...
cd server
python simple_server.py
pause
goto menu

:license_generator
echo.
echo 启动许可证生成器...
python license_generator_ui.py
pause
goto menu

:run_demo
echo.
echo 运行完整演示...
python demo_complete.py
pause
goto menu

:admin_tool
echo.
echo 启动管理后台工具...
python simple_admin.py
pause
goto menu

:test_system
echo.
echo 测试认证系统...
python test_auth_system.py
pause
goto menu

:show_help
echo.
echo =====================================================
echo                     使用说明
echo =====================================================
echo.
echo 1. 启动验证服务器
echo    - 启动HTTP服务器用于联网验证
echo    - 访问地址: http://localhost:8080
echo    - 管理界面: http://localhost:8080/admin
echo.
echo 2. 许可证生成器 (图形界面)
echo    - 图形化界面生成许可证
echo    - 支持单个和批量生成
echo    - 用户信息管理
echo.
echo 3. 运行完整演示
echo    - 自动启动服务器并演示所有功能
echo    - 包含注册、验证、权限控制等
echo.
echo 4. 管理后台工具
echo    - 时间控制设置
echo    - 许可证生成
echo    - 配置管理
echo.
echo 5. 测试认证系统
echo    - 运行完整的测试套件
echo    - 验证系统功能正常
echo.
echo 6. 查看帮助
echo    - 显示此帮助信息
echo.
echo =====================================================
echo.
pause
goto menu

:invalid_choice
echo.
echo 无效选择，请重新输入
pause
goto menu

:menu
cls
goto :eof

:exit
echo.
echo 退出程序
exit /b 0