# -*- coding: utf-8 -*-
"""
服务器端管理工具
用于批量导入许可证、管理黑名单等
"""

import sqlite3
import json
import sys
import os
from datetime import datetime, timedelta

# 添加父目录到路径
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from auth import LicenseGenerator, get_machine_fingerprint


class ServerAdmin:
    """服务器管理工具"""

    def __init__(self, db_path="license_server.db"):
        self.db_path = db_path
        self.init_database()

    def init_database(self):
        """初始化数据库"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # 创建许可证记录表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS license_record (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                machine_fingerprint TEXT UNIQUE NOT NULL,
                license_type TEXT NOT NULL,
                status TEXT DEFAULT 'active',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                expires_at TIMESTAMP NOT NULL,
                last_verify_at TIMESTAMP,
                verify_count INTEGER DEFAULT 0,
                user_info TEXT,
                notes TEXT
            )
        ''')

        # 创建验证日志表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS verify_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                machine_fingerprint TEXT NOT NULL,
                verify_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                result TEXT NOT NULL,
                ip_address TEXT,
                user_agent TEXT,
                app_version TEXT
            )
        ''')

        # 创建黑名单表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS blacklist_entry (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                machine_fingerprint TEXT UNIQUE NOT NULL,
                reason TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                created_by TEXT
            )
        ''')

        conn.commit()
        conn.close()

    def import_license(self, machine_fingerprint, license_type, duration_days, user_info=None):
        """导入许可证到数据库"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        expires_at = datetime.now() + timedelta(days=duration_days)

        try:
            cursor.execute('''
                INSERT INTO license_record
                (machine_fingerprint, license_type, expires_at, user_info)
                VALUES (?, ?, ?, ?)
            ''', (
                machine_fingerprint,
                license_type,
                expires_at.isoformat(),
                json.dumps(user_info) if user_info else None
            ))

            conn.commit()
            print(f"许可证导入成功: {machine_fingerprint[:16]}... ({license_type}, {duration_days}天)")
            return True

        except sqlite3.IntegrityError:
            print(f"许可证已存在: {machine_fingerprint[:16]}...")
            return False
        except Exception as e:
            print(f"导入失败: {e}")
            return False
        finally:
            conn.close()

    def batch_import_from_file(self, file_path):
        """从文件批量导入许可证"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            success_count = 0
            for item in data:
                if self.import_license(
                    item['machine_fingerprint'],
                    item['license_type'],
                    item['duration_days'],
                    item.get('user_info')
                ):
                    success_count += 1

            print(f"批量导入完成: {success_count}/{len(data)} 成功")

        except Exception as e:
            print(f"批量导入失败: {e}")

    def add_to_blacklist(self, machine_fingerprint, reason="违反使用条款"):
        """添加到黑名单"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        try:
            # 添加到黑名单
            cursor.execute('''
                INSERT INTO blacklist_entry (machine_fingerprint, reason, created_by)
                VALUES (?, ?, ?)
            ''', (machine_fingerprint, reason, 'admin'))

            # 更新许可证状态
            cursor.execute('''
                UPDATE license_record
                SET status = 'blacklisted'
                WHERE machine_fingerprint = ?
            ''', (machine_fingerprint,))

            conn.commit()
            print(f"已添加到黑名单: {machine_fingerprint[:16]}...")
            return True

        except sqlite3.IntegrityError:
            print(f"已在黑名单中: {machine_fingerprint[:16]}...")
            return False
        except Exception as e:
            print(f"添加黑名单失败: {e}")
            return False
        finally:
            conn.close()

    def remove_from_blacklist(self, machine_fingerprint):
        """从黑名单移除"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        try:
            cursor.execute('''
                DELETE FROM blacklist_entry
                WHERE machine_fingerprint = ?
            ''', (machine_fingerprint,))

            cursor.execute('''
                UPDATE license_record
                SET status = 'active'
                WHERE machine_fingerprint = ?
            ''', (machine_fingerprint,))

            conn.commit()
            print(f"已从黑名单移除: {machine_fingerprint[:16]}...")
            return True

        except Exception as e:
            print(f"移除黑名单失败: {e}")
            return False
        finally:
            conn.close()

    def extend_license(self, machine_fingerprint, extend_days):
        """延长许可证"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        try:
            cursor.execute('''
                UPDATE license_record
                SET expires_at = datetime(expires_at, '+{} days')
                WHERE machine_fingerprint = ?
            '''.format(extend_days), (machine_fingerprint,))

            if cursor.rowcount > 0:
                conn.commit()
                print(f"许可证已延长 {extend_days} 天: {machine_fingerprint[:16]}...")
                return True
            else:
                print(f"许可证不存在: {machine_fingerprint[:16]}...")
                return False

        except Exception as e:
            print(f"延长许可证失败: {e}")
            return False
        finally:
            conn.close()

    def list_licenses(self, status=None, limit=50):
        """列出许可证"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        try:
            if status:
                cursor.execute('''
                    SELECT machine_fingerprint, license_type, status, expires_at, verify_count
                    FROM license_record
                    WHERE status = ?
                    ORDER BY created_at DESC
                    LIMIT ?
                ''', (status, limit))
            else:
                cursor.execute('''
                    SELECT machine_fingerprint, license_type, status, expires_at, verify_count
                    FROM license_record
                    ORDER BY created_at DESC
                    LIMIT ?
                ''', (limit,))

            results = cursor.fetchall()

            print(f"\n许可证列表 (前{len(results)}条):")
            print("-" * 80)
            print(f"{'机器指纹':<20} {'类型':<12} {'状态':<10} {'过期时间':<20} {'验证次数':<8}")
            print("-" * 80)

            for row in results:
                fingerprint, license_type, status, expires_at, verify_count = row
                print(f"{fingerprint[:16]+'...':<20} {license_type:<12} {status:<10} {expires_at:<20} {verify_count:<8}")

        except Exception as e:
            print(f"列出许可证失败: {e}")
        finally:
            conn.close()

    def get_statistics(self):
        """获取统计信息"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        try:
            # 总许可证数
            cursor.execute('SELECT COUNT(*) FROM license_record')
            total_licenses = cursor.fetchone()[0]

            # 按状态统计
            cursor.execute('''
                SELECT status, COUNT(*) FROM license_record GROUP BY status
            ''')
            status_stats = dict(cursor.fetchall())

            # 按类型统计
            cursor.execute('''
                SELECT license_type, COUNT(*) FROM license_record GROUP BY license_type
            ''')
            type_stats = dict(cursor.fetchall())

            # 黑名单数量
            cursor.execute('SELECT COUNT(*) FROM blacklist_entry')
            blacklist_count = cursor.fetchone()[0]

            # 今日验证次数
            cursor.execute('''
                SELECT COUNT(*) FROM verify_log
                WHERE date(verify_time) = date('now')
            ''')
            today_verifies = cursor.fetchone()[0]

            print(f"\n=== 服务器统计信息 ===")
            print(f"总许可证数: {total_licenses}")
            print(f"黑名单数量: {blacklist_count}")
            print(f"今日验证: {today_verifies}")
            print(f"\n按状态统计:")
            for status, count in status_stats.items():
                print(f"  {status}: {count}")
            print(f"\n按类型统计:")
            for license_type, count in type_stats.items():
                print(f"  {license_type}: {count}")

        except Exception as e:
            print(f"获取统计失败: {e}")
        finally:
            conn.close()


def interactive_admin():
    """交互式管理界面"""
    admin = ServerAdmin()

    while True:
        print("\n" + "="*50)
        print("服务器端管理工具")
        print("="*50)
        print("1. 导入单个许可证")
        print("2. 批量导入许可证")
        print("3. 添加到黑名单")
        print("4. 从黑名单移除")
        print("5. 延长许可证")
        print("6. 列出许可证")
        print("7. 查看统计信息")
        print("8. 创建示例数据")
        print("0. 退出")

        choice = input("\n请选择操作 (0-8): ").strip()

        if choice == "1":
            machine_fp = input("机器指纹: ").strip()
            license_type = input("许可证类型 (trial/standard/professional): ").strip()
            days = int(input("有效期天数: "))
            admin.import_license(machine_fp, license_type, days)

        elif choice == "2":
            file_path = input("JSON文件路径: ").strip()
            admin.batch_import_from_file(file_path)

        elif choice == "3":
            machine_fp = input("机器指纹: ").strip()
            reason = input("拉黑原因: ").strip()
            admin.add_to_blacklist(machine_fp, reason)

        elif choice == "4":
            machine_fp = input("机器指纹: ").strip()
            admin.remove_from_blacklist(machine_fp)

        elif choice == "5":
            machine_fp = input("机器指纹: ").strip()
            days = int(input("延长天数: "))
            admin.extend_license(machine_fp, days)

        elif choice == "6":
            status = input("状态过滤 (可选): ").strip() or None
            admin.list_licenses(status)

        elif choice == "7":
            admin.get_statistics()

        elif choice == "8":
            create_sample_data(admin)

        elif choice == "0":
            print("退出管理工具")
            break

        else:
            print("无效选择")


def create_sample_data(admin):
    """创建示例数据"""
    print("创建示例数据...")

    # 示例许可证
    sample_licenses = [
        {
            "machine_fingerprint": "sample_machine_001_" + "0" * 32,
            "license_type": "trial",
            "duration_days": 7,
            "user_info": {"name": "测试用户1", "email": "test1@example.com"}
        },
        {
            "machine_fingerprint": "sample_machine_002_" + "1" * 32,
            "license_type": "standard",
            "duration_days": 365,
            "user_info": {"name": "测试用户2", "email": "test2@example.com"}
        },
        {
            "machine_fingerprint": "sample_machine_003_" + "2" * 32,
            "license_type": "professional",
            "duration_days": 365,
            "user_info": {"name": "测试用户3", "email": "test3@example.com"}
        }
    ]

    for license_data in sample_licenses:
        admin.import_license(
            license_data["machine_fingerprint"],
            license_data["license_type"],
            license_data["duration_days"],
            license_data["user_info"]
        )

    print("示例数据创建完成")


if __name__ == "__main__":
    interactive_admin()