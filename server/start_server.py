# -*- coding: utf-8 -*-
"""
服务器启动脚本
提供开发和生产环境的启动选项
"""

import os
import sys
import subprocess
import argparse


def start_development():
    """启动开发服务器"""
    print("启动开发服务器...")
    print("访问地址: http://localhost:8080")
    print("管理界面: http://localhost:8080/admin")
    print("按 Ctrl+C 停止服务器")

    try:
        subprocess.run([sys.executable, "app.py"], cwd=os.path.dirname(__file__))
    except KeyboardInterrupt:
        print("\n服务器已停止")


def start_production():
    """启动生产服务器"""
    try:
        import gunicorn
    except ImportError:
        print("请先安装 gunicorn: pip install gunicorn")
        return

    print("启动生产服务器...")
    print("访问地址: http://localhost:8080")
    print("按 Ctrl+C 停止服务器")

    try:
        subprocess.run([
            "gunicorn",
            "-w", "4",  # 4个工作进程
            "-b", "0.0.0.0:8080",  # 绑定所有IP的8080端口
            "--access-logfile", "access.log",  # 访问日志
            "--error-logfile", "error.log",   # 错误日志
            "app:app"
        ], cwd=os.path.dirname(__file__))
    except KeyboardInterrupt:
        print("\n服务器已停止")
    except FileNotFoundError:
        print("gunicorn 未找到，请确认已正确安装")


def check_dependencies():
    """检查依赖"""
    required_packages = [
        ('flask', 'Flask'),
        ('flask_sqlalchemy', 'Flask-SQLAlchemy')
    ]
    missing_packages = []

    for package, display_name in required_packages:
        try:
            if package == 'flask_sqlalchemy':
                # 尝试不同的导入方式
                try:
                    import flask_sqlalchemy
                except ImportError:
                    from flask_sqlalchemy import SQLAlchemy
            else:
                __import__(package)
        except ImportError:
            missing_packages.append(display_name)

    if missing_packages:
        print(f"缺少依赖包: {', '.join(missing_packages)}")
        print("请运行: pip install -r requirements.txt")
        return False

    return True


def init_database():
    """初始化数据库"""
    print("初始化数据库...")

    try:
        from app import app, db
        with app.app_context():
            db.create_all()
        print("数据库初始化完成")
    except Exception as e:
        print(f"数据库初始化失败: {e}")


def show_status():
    """显示服务器状态"""
    db_path = "license_server.db"

    if os.path.exists(db_path):
        print(f"数据库文件: {db_path} (存在)")

        # 显示数据库统计
        try:
            import sqlite3
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()

            cursor.execute("SELECT COUNT(*) FROM license_record")
            license_count = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM blacklist_entry")
            blacklist_count = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM verify_log WHERE date(verify_time) = date('now')")
            today_verifies = cursor.fetchone()[0]

            print(f"许可证数量: {license_count}")
            print(f"黑名单数量: {blacklist_count}")
            print(f"今日验证: {today_verifies}")

            conn.close()
        except Exception as e:
            print(f"读取数据库统计失败: {e}")
    else:
        print(f"数据库文件: {db_path} (不存在)")

    # 检查端口占用
    try:
        import socket
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        result = sock.connect_ex(('localhost', 8080))
        sock.close()

        if result == 0:
            print("端口8080: 已被占用")
        else:
            print("端口8080: 可用")
    except Exception:
        print("端口8080: 检查失败")


def main():
    parser = argparse.ArgumentParser(description='许可证验证服务器启动器')
    parser.add_argument('mode', choices=['dev', 'prod', 'init', 'status', 'admin'],
                       help='启动模式')

    args = parser.parse_args()

    if args.mode == 'init':
        if check_dependencies():
            init_database()

    elif args.mode == 'status':
        show_status()

    elif args.mode == 'admin':
        print("启动服务器管理工具...")
        subprocess.run([sys.executable, "server_admin.py"])

    elif args.mode == 'dev':
        if check_dependencies():
            start_development()

    elif args.mode == 'prod':
        if check_dependencies():
            start_production()


if __name__ == "__main__":
    if len(sys.argv) == 1:
        print("许可证验证服务器")
        print("=" * 40)
        print("用法:")
        print("  python start_server.py dev     - 开发模式启动")
        print("  python start_server.py prod    - 生产模式启动")
        print("  python start_server.py init    - 初始化数据库")
        print("  python start_server.py status  - 查看服务器状态")
        print("  python start_server.py admin   - 启动管理工具")
        print()
        print("首次使用请先运行: python start_server.py init")
    else:
        main()