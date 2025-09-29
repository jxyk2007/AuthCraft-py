# -*- coding: utf-8 -*-
"""
服务器和客户端联网验证演示
展示完整的联网验证流程
"""

import sys
import os
import threading
import time
import subprocess
from datetime import datetime, timedelta

# 添加auth模块到路径
sys.path.append(os.path.dirname(__file__))

from auth import LicenseManager, LicenseGenerator, get_machine_fingerprint


def start_demo_server():
    """启动演示服务器"""
    print("正在启动演示服务器...")

    # 切换到server目录
    server_dir = os.path.join(os.path.dirname(__file__), "server")
    os.chdir(server_dir)

    try:
        # 初始化数据库
        subprocess.run([sys.executable, "start_server.py", "init"],
                      capture_output=True, check=True)

        # 启动服务器（后台运行）
        process = subprocess.Popen([sys.executable, "app.py"],
                                 stdout=subprocess.PIPE,
                                 stderr=subprocess.PIPE)

        # 等待服务器启动
        print("等待服务器启动...")
        time.sleep(3)

        return process

    except Exception as e:
        print(f"启动服务器失败: {e}")
        return None


def demo_server_management():
    """演示服务器管理"""
    print("\n=== 服务器管理演示 ===")

    # 导入当前机器到服务器数据库
    machine_fp = get_machine_fingerprint()
    print(f"当前机器指纹: {machine_fp[:32]}...")

    # 使用服务器管理工具导入许可证
    server_dir = os.path.join(os.path.dirname(__file__), "server")

    try:
        # 导入标准版许可证到服务器
        from server.server_admin import ServerAdmin
        admin = ServerAdmin(os.path.join(server_dir, "license_server.db"))

        success = admin.import_license(
            machine_fingerprint=machine_fp,
            license_type="standard",
            duration_days=365,
            user_info={
                "name": "演示用户",
                "email": "demo@example.com",
                "company": "演示公司"
            }
        )

        if success:
            print("许可证已导入到服务器数据库")
        else:
            print("许可证导入失败（可能已存在）")

        # 显示服务器统计
        print("\n服务器统计信息:")
        admin.get_statistics()

    except Exception as e:
        print(f"服务器管理失败: {e}")


def demo_client_verification():
    """演示客户端验证"""
    print("\n=== 客户端验证演示 ===")

    # 创建本地许可证文件（标准版）
    machine_fp = get_machine_fingerprint()
    generator = LicenseGenerator()

    # 生成与服务器匹配的许可证
    license_data = generator.create_standard_license(
        machine_fingerprint=machine_fp,
        days=365,
        user_info={
            "name": "演示用户",
            "email": "demo@example.com"
        }
    )

    # 保存许可证文件
    license_file = "demo_server_client.lic"
    generator.save_license_to_file(license_data, license_file)
    print(f"本地许可证文件已生成: {license_file}")

    # 创建许可证管理器（配置服务器URL）
    manager = LicenseManager(
        license_file=license_file,
        server_url="http://localhost:8080/api",
        app_name="DemoApp"
    )

    print("\n开始验证流程...")

    # 第一次验证（应该会联网验证）
    print("\n1. 首次验证（联网）:")
    result1 = manager.verify_license()
    print(f"   认证状态: {'成功' if result1.success else '失败'}")
    print(f"   许可证类型: {result1.license_type.value if result1.license_type else 'N/A'}")
    print(f"   剩余天数: {result1.remaining_days:.1f}")
    print(f"   需要联网验证: {result1.need_online_verify}")
    print(f"   消息: {result1.message}")

    # 第二次验证（短时间内，应该不需要联网）
    print("\n2. 短时间内再次验证（离线）:")
    result2 = manager.verify_license()
    print(f"   认证状态: {'成功' if result2.success else '失败'}")
    print(f"   需要联网验证: {result2.need_online_verify}")
    print(f"   消息: {result2.message}")

    # 显示功能权限
    print(f"\n3. 功能权限检查:")
    print(f"   基础功能: {'可用' if manager.has_feature('basic_features') else '不可用'}")
    print(f"   高级功能: {'可用' if manager.has_feature('advanced_features') else '不可用'}")
    print(f"   高清导出: {'可用' if manager.has_feature('export_hd') else '不可用'}")
    print(f"   需要水印: {'是' if manager.check_watermark_needed() else '否'}")

    return license_file


def demo_blacklist_scenario():
    """演示黑名单场景"""
    print("\n=== 黑名单演示 ===")

    machine_fp = get_machine_fingerprint()
    server_dir = os.path.join(os.path.dirname(__file__), "server")

    try:
        from server.server_admin import ServerAdmin
        admin = ServerAdmin(os.path.join(server_dir, "license_server.db"))

        # 添加到黑名单
        print("1. 将当前机器添加到黑名单...")
        admin.add_to_blacklist(machine_fp, "演示黑名单功能")

        # 尝试验证（应该失败）
        print("2. 尝试验证（应该被拒绝）...")
        manager = LicenseManager(
            license_file="demo_server_client.lic",
            server_url="http://localhost:8080/api",
            app_name="DemoApp"
        )

        result = manager.verify_license()
        print(f"   认证状态: {'成功' if result.success else '失败'}")
        print(f"   消息: {result.message}")

        # 从黑名单移除
        print("3. 从黑名单移除...")
        admin.remove_from_blacklist(machine_fp)

        # 再次验证（应该成功）
        print("4. 再次验证（应该成功）...")
        result = manager.verify_license()
        print(f"   认证状态: {'成功' if result.success else '失败'}")
        print(f"   消息: {result.message}")

    except Exception as e:
        print(f"黑名单演示失败: {e}")


def cleanup_demo_files():
    """清理演示文件"""
    files_to_remove = [
        "demo_server_client.lic",
        ".DemoApp_time_anchor",
        "auth_config.json"
    ]

    for file_path in files_to_remove:
        if os.path.exists(file_path):
            os.remove(file_path)
            print(f"清理文件: {file_path}")


def main():
    """主演示流程"""
    print("=== 许可证服务器和客户端联网验证演示 ===")
    print("此演示将展示完整的联网验证流程\n")

    # 检查依赖
    try:
        import flask
        import flask_sqlalchemy
    except ImportError:
        print("缺少服务器依赖，请先安装:")
        print("cd server && pip install -r requirements.txt")
        return

    # 启动演示服务器
    server_process = start_demo_server()
    if not server_process:
        print("服务器启动失败，演示终止")
        return

    try:
        # 演示服务器管理
        demo_server_management()

        # 演示客户端验证
        license_file = demo_client_verification()

        # 演示黑名单功能
        demo_blacklist_scenario()

        print(f"\n=== 演示完成 ===")
        print("您可以访问 http://localhost:8080/admin 查看Web管理界面")
        print("按回车键结束演示...")
        input()

    except KeyboardInterrupt:
        print("\n演示被中断")

    finally:
        # 停止服务器
        if server_process:
            server_process.terminate()
            server_process.wait()
            print("演示服务器已停止")

        # 清理演示文件
        cleanup_demo_files()


if __name__ == "__main__":
    main()