# -*- coding: utf-8 -*-
"""
分层验证混合模式认证系统
支持试用/标准/专业三种授权模式
"""

from .license_manager import LicenseManager, LicenseType
from .machine_fingerprint import get_machine_fingerprint
from .crypto_utils import encrypt_license, decrypt_license
from .license_generator import LicenseGenerator
from .config import auth_config

__version__ = "1.0.0"
__all__ = [
    'LicenseManager',
    'LicenseType',
    'get_machine_fingerprint',
    'encrypt_license',
    'decrypt_license',
    'LicenseGenerator',
    'auth_config'
]