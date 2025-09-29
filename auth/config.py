# -*- coding: utf-8 -*-
"""
认证系统配置管理
允许后台灵活控制各种时间参数和验证策略
"""

import json
import os
from typing import Dict, Any


class AuthConfig:
    """认证系统配置管理器"""

    def __init__(self, config_file: str = "auth_config.json"):
        self.config_file = config_file
        self.config = self._load_config()

    def _load_config(self) -> Dict[str, Any]:
        """加载配置文件"""
        default_config = {
            # === 时间控制配置 ===
            "trial_period_days": 7,           # 试用期天数
            "default_standard_days": 365,     # 标准版默认天数
            "default_professional_days": 365, # 专业版默认天数

            # === 联网验证间隔（秒） ===
            "online_verify_intervals": {
                "trial": None,                 # 试用版不需要联网
                "standard": 1296000,          # 标准版15天 (15 * 24 * 3600)
                "professional": 259200        # 专业版3天 (3 * 24 * 3600)
            },

            # === 离线宽限期（秒） ===
            "offline_grace_periods": {
                "standard": 2592000,          # 标准版30天宽限
                "professional": 604800       # 专业版7天宽限
            },

            # === 时间验证配置 ===
            "time_validation": {
                "allow_time_drift_seconds": 300,    # 允许5分钟时间误差
                "hardware_time_tolerance_seconds": 86400,  # 硬件时间1天误差
                "max_time_jump_hours": 24           # 最大时间跳跃24小时
            },

            # === 许可证策略 ===
            "license_policies": {
                "enable_watermark_trial": True,     # 试用版是否显示水印
                "max_machines_per_license": {       # 每个许可证最大机器数
                    "trial": 1,
                    "standard": 1,
                    "professional": 3
                },
                "require_online_activation": {      # 是否需要在线激活
                    "trial": False,
                    "standard": False,
                    "professional": True
                }
            },

            # === 服务器配置 ===
            "server": {
                "default_verify_url": "http://localhost:8080/api",
                "timeout_seconds": 10,
                "retry_count": 3
            },

            # === 安全配置 ===
            "security": {
                "master_key": "change_this_in_production",
                "encryption_algorithm": "AES-256",
                "key_derivation_iterations": 100000
            },

            # === 功能开关 ===
            "features": {
                "enable_hardware_fingerprint": True,
                "enable_time_anchor": True,
                "enable_file_integrity_check": True,
                "strict_machine_binding": True
            }
        }

        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    loaded_config = json.load(f)
                    # 合并配置，保留默认值
                    default_config.update(loaded_config)
            except Exception as e:
                print(f"配置文件加载失败，使用默认配置: {e}")

        return default_config

    def save_config(self):
        """保存配置到文件"""
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"保存配置失败: {e}")
            return False

    # === 时间控制方法 ===

    def get_trial_period_days(self) -> int:
        """获取试用期天数"""
        return self.config["trial_period_days"]

    def set_trial_period_days(self, days: int):
        """设置试用期天数"""
        self.config["trial_period_days"] = days
        self.save_config()

    def get_default_license_days(self, license_type: str) -> int:
        """获取默认许可证天数"""
        key = f"default_{license_type}_days"
        return self.config.get(key, 365)

    def set_default_license_days(self, license_type: str, days: int):
        """设置默认许可证天数"""
        key = f"default_{license_type}_days"
        self.config[key] = days
        self.save_config()

    def get_online_verify_interval(self, license_type: str) -> int:
        """获取联网验证间隔（秒）"""
        return self.config["online_verify_intervals"].get(license_type)

    def set_online_verify_interval(self, license_type: str, seconds: int):
        """设置联网验证间隔"""
        self.config["online_verify_intervals"][license_type] = seconds
        self.save_config()

    def get_offline_grace_period(self, license_type: str) -> int:
        """获取离线宽限期（秒）"""
        return self.config["offline_grace_periods"].get(license_type, 0)

    def set_offline_grace_period(self, license_type: str, seconds: int):
        """设置离线宽限期"""
        self.config["offline_grace_periods"][license_type] = seconds
        self.save_config()

    # === 策略控制方法 ===

    def is_watermark_enabled(self) -> bool:
        """试用版是否显示水印"""
        return self.config["license_policies"]["enable_watermark_trial"]

    def get_max_machines(self, license_type: str) -> int:
        """获取许可证最大机器数"""
        return self.config["license_policies"]["max_machines_per_license"].get(license_type, 1)

    def require_online_activation(self, license_type: str) -> bool:
        """是否需要在线激活"""
        return self.config["license_policies"]["require_online_activation"].get(license_type, False)

    # === 便捷设置方法 ===

    def create_trial_config(self, days: int = 7):
        """创建试用版配置"""
        self.set_trial_period_days(days)
        return f"试用期设置为 {days} 天"

    def create_subscription_config(self, monthly_verify: bool = True):
        """创建订阅制配置（需要定期验证）"""
        if monthly_verify:
            self.set_online_verify_interval("standard", 30 * 24 * 3600)  # 30天
            self.set_online_verify_interval("professional", 7 * 24 * 3600)  # 7天
        return "订阅制配置已设置"

    def create_perpetual_config(self):
        """创建永久许可证配置（较少验证）"""
        self.set_online_verify_interval("standard", 90 * 24 * 3600)  # 90天
        self.set_online_verify_interval("professional", 30 * 24 * 3600)  # 30天
        return "永久许可证配置已设置"

    def get_config_summary(self) -> str:
        """获取配置摘要"""
        summary = f"""
=== 认证系统配置摘要 ===
试用期: {self.get_trial_period_days()} 天
标准版默认: {self.get_default_license_days('standard')} 天
专业版默认: {self.get_default_license_days('professional')} 天

联网验证间隔:
- 标准版: {self.get_online_verify_interval('standard') // 86400 if self.get_online_verify_interval('standard') else 0} 天
- 专业版: {self.get_online_verify_interval('professional') // 86400 if self.get_online_verify_interval('professional') else 0} 天

离线宽限期:
- 标准版: {self.get_offline_grace_period('standard') // 86400} 天
- 专业版: {self.get_offline_grace_period('professional') // 86400} 天

试用版水印: {'开启' if self.is_watermark_enabled() else '关闭'}
"""
        return summary


# 全局配置实例
auth_config = AuthConfig()


def interactive_config_manager():
    """交互式配置管理器"""
    print("=== 认证系统配置管理器 ===")

    while True:
        print("\n请选择操作:")
        print("1. 查看当前配置")
        print("2. 设置试用期天数")
        print("3. 设置标准版天数")
        print("4. 设置专业版天数")
        print("5. 设置联网验证间隔")
        print("6. 快速配置模板")
        print("7. 保存并退出")
        print("0. 退出不保存")

        choice = input("\n请选择 (0-7): ").strip()

        if choice == "1":
            print(auth_config.get_config_summary())

        elif choice == "2":
            days = int(input("请输入试用期天数: "))
            auth_config.set_trial_period_days(days)
            print(f"✅ 试用期已设置为 {days} 天")

        elif choice == "3":
            days = int(input("请输入标准版默认天数: "))
            auth_config.set_default_license_days("standard", days)
            print(f"✅ 标准版默认天数已设置为 {days} 天")

        elif choice == "4":
            days = int(input("请输入专业版默认天数: "))
            auth_config.set_default_license_days("professional", days)
            print(f"✅ 专业版默认天数已设置为 {days} 天")

        elif choice == "5":
            print("设置联网验证间隔:")
            print("1. 标准版")
            print("2. 专业版")
            type_choice = input("选择类型 (1/2): ").strip()

            days = int(input("请输入验证间隔天数: "))
            seconds = days * 24 * 3600

            if type_choice == "1":
                auth_config.set_online_verify_interval("standard", seconds)
                print(f"✅ 标准版联网验证间隔已设置为 {days} 天")
            elif type_choice == "2":
                auth_config.set_online_verify_interval("professional", seconds)
                print(f"✅ 专业版联网验证间隔已设置为 {days} 天")

        elif choice == "6":
            print("快速配置模板:")
            print("1. 订阅制（需要定期验证）")
            print("2. 永久许可证（较少验证）")
            print("3. 严格模式（频繁验证）")

            template = input("选择模板 (1-3): ").strip()

            if template == "1":
                print(auth_config.create_subscription_config())
            elif template == "2":
                print(auth_config.create_perpetual_config())
            elif template == "3":
                auth_config.set_online_verify_interval("standard", 7 * 24 * 3600)  # 7天
                auth_config.set_online_verify_interval("professional", 3 * 24 * 3600)  # 3天
                print("✅ 严格模式配置已设置")

        elif choice == "7":
            auth_config.save_config()
            print("✅ 配置已保存")
            break

        elif choice == "0":
            print("退出不保存")
            break


if __name__ == "__main__":
    interactive_config_manager()