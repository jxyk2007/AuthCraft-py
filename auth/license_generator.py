# -*- coding: utf-8 -*-
"""
许可证生成器 - 用于生成用户许可证文件
这个工具是给开发者使用的，用来为用户生成许可证
"""

import time
import json
from datetime import datetime, timedelta
from typing import List, Dict, Optional

from .machine_fingerprint import get_machine_fingerprint
from .crypto_utils import encrypt_license
from .license_manager import LicenseType
from .config import auth_config


class LicenseGenerator:
    """许可证生成器"""

    def __init__(self, master_key: str = "your_master_key_here"):
        self.master_key = master_key

    def generate_license(self,
                        machine_fingerprint: str,
                        license_type: LicenseType,
                        duration_days: int,
                        user_info: Dict = None,
                        custom_features: List[str] = None) -> str:
        """
        生成许可证

        Args:
            machine_fingerprint: 目标机器指纹
            license_type: 许可证类型
            duration_days: 有效期天数
            user_info: 用户信息（可选）
            custom_features: 自定义功能列表（可选）

        Returns:
            加密后的许可证字符串
        """

        current_time = time.time()
        expires_time = current_time + (duration_days * 24 * 3600)

        # 构建许可证数据
        license_data = {
            'type': license_type.value,
            'machine_fingerprint': machine_fingerprint,
            'issued': current_time,
            'expires': expires_time,
            'duration_days': duration_days,
            'generator_version': '1.0.0',
            'last_online_verify': current_time,  # 初始设为当前时间
        }

        # 添加用户信息
        if user_info:
            license_data['user_info'] = user_info

        # 添加自定义功能
        if custom_features:
            license_data['custom_features'] = custom_features

        # 添加安全签名
        license_data['signature'] = self._generate_signature(license_data)

        # 加密许可证
        encrypted_license = encrypt_license(license_data, machine_fingerprint)

        return encrypted_license

    def _generate_signature(self, license_data: Dict) -> str:
        """生成许可证签名"""
        import hashlib

        # 提取关键字段生成签名
        key_fields = [
            str(license_data.get('type', '')),
            str(license_data.get('machine_fingerprint', '')),
            str(license_data.get('issued', '')),
            str(license_data.get('expires', '')),
            self.master_key
        ]

        signature_data = '|'.join(key_fields).encode('utf-8')
        signature = hashlib.sha256(signature_data).hexdigest()

        return signature

    def create_trial_license(self, machine_fingerprint: str, days: int = None) -> str:
        """创建试用许可证"""
        if days is None:
            days = auth_config.get_trial_period_days()
        return self.generate_license(
            machine_fingerprint=machine_fingerprint,
            license_type=LicenseType.TRIAL,
            duration_days=days
        )

    def create_standard_license(self, machine_fingerprint: str, days: int = None,
                              user_info: Dict = None) -> str:
        """创建标准许可证"""
        if days is None:
            days = auth_config.get_default_license_days('standard')
        return self.generate_license(
            machine_fingerprint=machine_fingerprint,
            license_type=LicenseType.STANDARD,
            duration_days=days,
            user_info=user_info
        )

    def create_professional_license(self, machine_fingerprint: str, days: int = None,
                                  user_info: Dict = None,
                                  custom_features: List[str] = None) -> str:
        """创建专业许可证"""
        if days is None:
            days = auth_config.get_default_license_days('professional')
        return self.generate_license(
            machine_fingerprint=machine_fingerprint,
            license_type=LicenseType.PROFESSIONAL,
            duration_days=days,
            user_info=user_info,
            custom_features=custom_features
        )

    def save_license_to_file(self, encrypted_license: str,
                           filename: str = "license.lic") -> bool:
        """保存许可证到文件"""
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(encrypted_license)
            return True
        except Exception as e:
            print(f"保存许可证失败: {e}")
            return False

    def generate_license_info(self, machine_fingerprint: str,
                            license_type: LicenseType,
                            duration_days: int) -> Dict:
        """生成许可证信息摘要"""
        current_time = time.time()
        expires_time = current_time + (duration_days * 24 * 3600)

        return {
            'type': license_type.value,
            'machine_fingerprint': machine_fingerprint[:16] + "...",  # 部分显示
            'issued_date': datetime.fromtimestamp(current_time).strftime('%Y-%m-%d %H:%M:%S'),
            'expires_date': datetime.fromtimestamp(expires_time).strftime('%Y-%m-%d %H:%M:%S'),
            'duration_days': duration_days,
            'valid_until': expires_time
        }


def interactive_license_generator():
    """交互式许可证生成器"""
    print("=== 许可证生成器 ===")
    print()

    generator = LicenseGenerator()

    # 获取目标机器指纹
    print("请选择机器指纹获取方式:")
    print("1. 使用当前机器指纹")
    print("2. 手动输入机器指纹")

    choice = input("请选择 (1/2): ").strip()

    if choice == "1":
        machine_fingerprint = get_machine_fingerprint()
        print(f"当前机器指纹: {machine_fingerprint}")
    else:
        machine_fingerprint = input("请输入目标机器指纹: ").strip()
        if not machine_fingerprint:
            print("错误: 机器指纹不能为空")
            return

    print()

    # 选择许可证类型
    print("请选择许可证类型:")
    print("1. 试用版 (Trial) - 7天")
    print("2. 标准版 (Standard) - 自定义天数")
    print("3. 专业版 (Professional) - 自定义天数")

    type_choice = input("请选择 (1/2/3): ").strip()

    if type_choice == "1":
        license_type = LicenseType.TRIAL
        duration_days = 7
    elif type_choice == "2":
        license_type = LicenseType.STANDARD
        duration_days = int(input("请输入有效期天数: ").strip())
    elif type_choice == "3":
        license_type = LicenseType.PROFESSIONAL
        duration_days = int(input("请输入有效期天数: ").strip())
    else:
        print("错误: 无效选择")
        return

    print()

    # 用户信息
    user_info = {}
    if license_type != LicenseType.TRIAL:
        add_user_info = input("是否添加用户信息? (y/n): ").strip().lower()
        if add_user_info == 'y':
            user_info['name'] = input("用户姓名: ").strip()
            user_info['email'] = input("用户邮箱: ").strip()
            user_info['company'] = input("公司名称 (可选): ").strip()

    # 生成许可证
    try:
        encrypted_license = generator.generate_license(
            machine_fingerprint=machine_fingerprint,
            license_type=license_type,
            duration_days=duration_days,
            user_info=user_info if user_info else None
        )

        # 显示信息
        info = generator.generate_license_info(machine_fingerprint, license_type, duration_days)

        print("\n=== 许可证生成成功 ===")
        print(f"类型: {info['type']}")
        print(f"机器指纹: {info['machine_fingerprint']}")
        print(f"签发时间: {info['issued_date']}")
        print(f"过期时间: {info['expires_date']}")
        print(f"有效期: {info['duration_days']} 天")

        # 保存到文件
        filename = f"license_{license_type.value}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.lic"
        if generator.save_license_to_file(encrypted_license, filename):
            print(f"\n许可证已保存到: {filename}")

        print(f"\n加密后的许可证内容:")
        print(f"{encrypted_license}")

    except Exception as e:
        print(f"生成许可证失败: {e}")


if __name__ == "__main__":
    # 运行交互式生成器
    interactive_license_generator()