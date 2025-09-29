# -*- coding: utf-8 -*-
"""
许可证管理器 - 核心认证系统
支持试用/标准/专业三种模式的分层验证
"""

import os
import time
import json
import requests
from datetime import datetime, timedelta
from enum import Enum
from typing import Dict, List, Tuple, Optional

from .machine_fingerprint import get_machine_fingerprint, get_simple_machine_id
from .crypto_utils import TimeAnchor, decrypt_license, verify_file_integrity
from .config import auth_config


class LicenseType(Enum):
    """许可证类型"""
    TRIAL = "trial"          # 试用版
    STANDARD = "standard"    # 标准版
    PROFESSIONAL = "professional"  # 专业版


class AuthResult:
    """认证结果"""
    def __init__(self, success: bool, license_type: LicenseType = None,
                 message: str = "", remaining_days: float = 0,
                 features: List[str] = None, need_online_verify: bool = False):
        self.success = success
        self.license_type = license_type
        self.message = message
        self.remaining_days = remaining_days
        self.features = features or []
        self.need_online_verify = need_online_verify


class LicenseManager:
    """
    许可证管理器
    支持混合模式验证：离线 + 定期联网
    """

    def __init__(self, license_file: str = "license.lic",
                 server_url: str = None,
                 app_name: str = "MyApp"):
        self.license_file = license_file
        self.server_url = server_url or auth_config.config["server"]["default_verify_url"]
        self.app_name = app_name
        self.time_anchor = TimeAnchor(f".{app_name}_time_anchor")
        self.machine_fingerprint = get_machine_fingerprint()

        # 功能权限配置
        self.feature_matrix = {
            LicenseType.TRIAL: [
                "basic_features",
                "watermark"  # 试用版有水印
            ],
            LicenseType.STANDARD: [
                "basic_features",
                "advanced_features",
                "export_hd"
            ],
            LicenseType.PROFESSIONAL: [
                "basic_features",
                "advanced_features",
                "export_hd",
                "batch_processing",
                "api_access",
                "priority_support"
            ]
        }

        # 验证间隔配置（从配置文件读取）
        self.online_verify_intervals = {
            LicenseType.TRIAL: auth_config.get_online_verify_interval('trial'),
            LicenseType.STANDARD: auth_config.get_online_verify_interval('standard'),
            LicenseType.PROFESSIONAL: auth_config.get_online_verify_interval('professional')
        }

    def verify_license(self) -> AuthResult:
        """
        主验证入口
        返回认证结果
        """
        try:
            # 1. 时间锚点验证
            time_valid, usage_days, time_msg = self.time_anchor.verify_time()
            if not time_valid:
                return AuthResult(False, message=f"时间验证失败: {time_msg}")

            # 2. 检查是否有许可证文件
            if not os.path.exists(self.license_file):
                # 没有许可证，启用试用模式
                return self._start_trial_mode(usage_days)

            # 3. 解密并验证许可证
            license_data = self._load_license()
            if not license_data:
                return AuthResult(False, message="许可证文件损坏")

            # 4. 基础许可证验证
            basic_result = self._verify_basic_license(license_data, usage_days)
            if not basic_result.success:
                return basic_result

            # 5. 检查是否需要联网验证
            if self._need_online_verification(license_data):
                online_result = self._verify_online(license_data)
                if not online_result.success:
                    # 联网验证失败，但允许离线宽限期
                    if self._in_offline_grace_period(license_data):
                        return AuthResult(
                            True,
                            basic_result.license_type,
                            "离线模式（宽限期内）",
                            basic_result.remaining_days,
                            basic_result.features,
                            need_online_verify=True
                        )
                    else:
                        return online_result

            return basic_result

        except Exception as e:
            return AuthResult(False, message=f"认证过程出错: {str(e)}")

    def _start_trial_mode(self, usage_days: float) -> AuthResult:
        """启动试用模式"""
        trial_period = auth_config.get_trial_period_days()  # 从配置文件读取试用期

        if usage_days > trial_period:
            return AuthResult(
                False,
                message=f"试用期已结束（{trial_period}天）。请购买正式许可证。"
            )

        remaining_days = trial_period - usage_days
        features = self.feature_matrix[LicenseType.TRIAL]

        return AuthResult(
            True,
            LicenseType.TRIAL,
            f"试用模式，剩余 {remaining_days:.1f} 天",
            remaining_days,
            features
        )

    def _load_license(self) -> Optional[Dict]:
        """加载并解密许可证"""
        try:
            with open(self.license_file, 'r', encoding='utf-8') as f:
                encrypted_license = f.read().strip()

            # 尝试解密
            license_data = decrypt_license(encrypted_license, self.machine_fingerprint)

            # 验证必要字段
            required_fields = ['type', 'machine_fingerprint', 'expires', 'issued']
            for field in required_fields:
                if field not in license_data:
                    raise ValueError(f"许可证缺少必要字段: {field}")

            return license_data

        except Exception as e:
            print(f"许可证加载失败: {e}")
            return None

    def _verify_basic_license(self, license_data: Dict, usage_days: float) -> AuthResult:
        """基础许可证验证"""
        try:
            # 检查机器绑定
            if license_data['machine_fingerprint'] != self.machine_fingerprint:
                return AuthResult(False, message="许可证与当前机器不匹配")

            # 检查许可证类型
            license_type_str = license_data['type']
            try:
                license_type = LicenseType(license_type_str)
            except ValueError:
                return AuthResult(False, message=f"无效的许可证类型: {license_type_str}")

            # 检查过期时间
            expires = license_data['expires']
            current_time = time.time()

            if expires <= current_time:
                return AuthResult(False, message="许可证已过期")

            # 计算剩余时间
            remaining_seconds = expires - current_time
            remaining_days = remaining_seconds / 86400

            # 获取可用功能
            features = self.feature_matrix[license_type]

            return AuthResult(
                True,
                license_type,
                f"{license_type.value.title()} 许可证有效",
                remaining_days,
                features
            )

        except Exception as e:
            return AuthResult(False, message=f"许可证验证失败: {str(e)}")

    def _need_online_verification(self, license_data: Dict) -> bool:
        """检查是否需要联网验证"""
        if not self.server_url:
            return False

        license_type = LicenseType(license_data['type'])
        verify_interval = self.online_verify_intervals.get(license_type)

        if verify_interval is None:
            return False  # 试用版不需要联网

        # 检查上次联网验证时间
        last_online_verify = license_data.get('last_online_verify', 0)
        current_time = time.time()

        return (current_time - last_online_verify) > verify_interval

    def _verify_online(self, license_data: Dict) -> AuthResult:
        """联网验证"""
        try:
            if not self.server_url:
                return AuthResult(False, message="未配置验证服务器")

            # 构建验证请求
            verify_data = {
                'machine_fingerprint': self.machine_fingerprint,
                'license_type': license_data['type'],
                'app_name': self.app_name,
                'version': '1.0.0'
            }

            # 发送验证请求
            response = requests.post(
                f"{self.server_url}/verify",
                json=verify_data,
                timeout=10
            )

            if response.status_code == 200:
                result = response.json()
                if result.get('status') == 'success':
                    # 更新本地许可证的联网验证时间
                    license_data['last_online_verify'] = time.time()
                    self._save_license(license_data)
                    return AuthResult(True, message="联网验证成功")
                else:
                    return AuthResult(False, message=f"服务器验证失败: {result.get('message')}")
            else:
                return AuthResult(False, message=f"服务器错误: {response.status_code}")

        except requests.exceptions.Timeout:
            return AuthResult(False, message="联网验证超时")
        except requests.exceptions.ConnectionError:
            return AuthResult(False, message="无法连接到验证服务器")
        except Exception as e:
            return AuthResult(False, message=f"联网验证出错: {str(e)}")

    def _in_offline_grace_period(self, license_data: Dict) -> bool:
        """检查是否在离线宽限期内"""
        license_type = LicenseType(license_data['type'])
        last_online_verify = license_data.get('last_online_verify', 0)
        current_time = time.time()

        # 宽限期配置（从配置文件读取）
        grace_periods = {
            LicenseType.STANDARD: auth_config.get_offline_grace_period('standard'),
            LicenseType.PROFESSIONAL: auth_config.get_offline_grace_period('professional')
        }

        grace_period = grace_periods.get(license_type, 0)
        return (current_time - last_online_verify) <= grace_period

    def _save_license(self, license_data: Dict):
        """保存许可证（用于更新联网验证时间等）"""
        try:
            from .crypto_utils import encrypt_license
            encrypted_license = encrypt_license(license_data, self.machine_fingerprint)
            with open(self.license_file, 'w', encoding='utf-8') as f:
                f.write(encrypted_license)
        except Exception as e:
            print(f"保存许可证失败: {e}")

    def get_license_info(self) -> Dict:
        """获取许可证详细信息"""
        result = self.verify_license()

        return {
            'valid': result.success,
            'type': result.license_type.value if result.license_type else None,
            'message': result.message,
            'remaining_days': result.remaining_days,
            'features': result.features,
            'need_online_verify': result.need_online_verify,
            'machine_fingerprint': self.machine_fingerprint
        }

    def has_feature(self, feature_name: str) -> bool:
        """检查是否有指定功能"""
        result = self.verify_license()
        return result.success and feature_name in result.features

    def check_watermark_needed(self) -> bool:
        """检查是否需要显示水印"""
        if not auth_config.is_watermark_enabled():
            return False  # 配置文件中禁用了水印
        return self.has_feature("watermark")


if __name__ == "__main__":
    # 测试代码
    manager = LicenseManager()
    info = manager.get_license_info()

    print("=== 许可证信息 ===")
    print(f"有效性: {info['valid']}")
    print(f"类型: {info['type']}")
    print(f"消息: {info['message']}")
    print(f"剩余天数: {info['remaining_days']:.1f}")
    print(f"可用功能: {info['features']}")
    print(f"需要联网验证: {info['need_online_verify']}")
    print(f"机器指纹: {info['machine_fingerprint'][:16]}...")