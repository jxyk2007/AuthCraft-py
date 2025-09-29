# -*- coding: utf-8 -*-
"""
加密解密工具模块
提供AES加密和时间锚点验证
"""

import os
import time
import json
import hashlib
import platform
from datetime import datetime, timedelta
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64


class TimeAnchor:
    """时间锚点系统 - 防止时间篡改"""

    def __init__(self, anchor_file=".time_anchor"):
        self.anchor_file = anchor_file
        self.hardware_time_base = self._get_hardware_time_base()

    def _get_hardware_time_base(self):
        """获取硬件时间基准（CPU性能计数器等）"""
        try:
            if platform.system() == "Windows":
                import ctypes
                # 使用Windows性能计数器
                freq = ctypes.c_longlong()
                counter = ctypes.c_longlong()
                ctypes.windll.kernel32.QueryPerformanceFrequency(ctypes.byref(freq))
                ctypes.windll.kernel32.QueryPerformanceCounter(ctypes.byref(counter))
                return counter.value / freq.value
            else:
                # Linux使用系统启动时间
                with open('/proc/uptime', 'r') as f:
                    return float(f.read().split()[0])
        except:
            return time.time()

    def init_anchor(self):
        """初始化时间锚点"""
        anchor_data = {
            'first_run': time.time(),
            'last_check': time.time(),
            'hardware_base': self.hardware_time_base,
            'check_count': 1
        }

        with open(self.anchor_file, 'wb') as f:
            encrypted_data = self._encrypt_anchor_data(anchor_data)
            f.write(encrypted_data)

        return anchor_data

    def verify_time(self):
        """
        验证时间完整性
        返回: (is_valid, current_usage_days, error_message)
        """
        if not os.path.exists(self.anchor_file):
            anchor_data = self.init_anchor()
            return True, 0, "时间锚点已初始化"

        try:
            with open(self.anchor_file, 'rb') as f:
                encrypted_data = f.read()
                anchor_data = self._decrypt_anchor_data(encrypted_data)
        except:
            return False, 0, "时间锚点数据损坏"

        current_time = time.time()
        last_check = anchor_data['last_check']
        first_run = anchor_data['first_run']

        # 检查时间是否倒退
        if current_time < last_check - 300:  # 允许5分钟误差
            return False, 0, "检测到系统时间被篡改"

        # 检查硬件时间是否一致
        current_hardware_time = self._get_hardware_time_base()
        expected_hardware_diff = current_time - anchor_data['first_run']
        actual_hardware_diff = current_hardware_time - anchor_data['hardware_base']

        # 硬件时间差异检查（允许一定误差）
        if abs(expected_hardware_diff - actual_hardware_diff) > 86400:  # 1天误差
            return False, 0, "检测到硬件时间异常"

        # 更新锚点
        anchor_data['last_check'] = current_time
        anchor_data['check_count'] += 1

        with open(self.anchor_file, 'wb') as f:
            encrypted_data = self._encrypt_anchor_data(anchor_data)
            f.write(encrypted_data)

        usage_days = (current_time - first_run) / 86400
        return True, usage_days, "时间验证通过"

    def _encrypt_anchor_data(self, data):
        """加密锚点数据"""
        key = self._derive_key_from_machine()
        fernet = Fernet(key)
        json_data = json.dumps(data).encode()
        return fernet.encrypt(json_data)

    def _decrypt_anchor_data(self, encrypted_data):
        """解密锚点数据"""
        key = self._derive_key_from_machine()
        fernet = Fernet(key)
        json_data = fernet.decrypt(encrypted_data)
        return json.loads(json_data.decode())

    def _derive_key_from_machine(self):
        """从机器信息派生密钥"""
        from .machine_fingerprint import get_simple_machine_id
        machine_id = get_simple_machine_id()

        # 使用PBKDF2从机器ID派生密钥
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=b'time_anchor_salt_2024',
            iterations=100000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(machine_id.encode()))
        return key


def generate_license_key(machine_fingerprint, salt="license_salt_2024"):
    """从机器指纹生成许可证密钥"""
    data = f"{machine_fingerprint}{salt}".encode()
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt.encode(),
        iterations=100000,
    )
    key = base64.urlsafe_b64encode(kdf.derive(data))
    return key


def encrypt_license(license_data, machine_fingerprint):
    """加密许可证数据"""
    key = generate_license_key(machine_fingerprint)
    fernet = Fernet(key)

    # 将许可证数据转为JSON字符串
    json_data = json.dumps(license_data, ensure_ascii=False).encode('utf-8')

    # 加密
    encrypted_data = fernet.encrypt(json_data)

    # 返回base64编码的字符串
    return base64.b64encode(encrypted_data).decode('ascii')


def decrypt_license(encrypted_license, machine_fingerprint):
    """解密许可证数据"""
    try:
        key = generate_license_key(machine_fingerprint)
        fernet = Fernet(key)

        # 解码base64
        encrypted_data = base64.b64decode(encrypted_license.encode('ascii'))

        # 解密
        json_data = fernet.decrypt(encrypted_data)

        # 解析JSON
        license_data = json.loads(json_data.decode('utf-8'))

        return license_data
    except Exception as e:
        raise ValueError(f"许可证解密失败: {str(e)}")


def verify_file_integrity(file_path):
    """验证文件完整性（检查文件时间戳）"""
    try:
        stat = os.stat(file_path)
        current_time = time.time()

        # 如果文件修改时间大于当前时间，说明时间被篡改
        if stat.st_mtime > current_time + 300:  # 允许5分钟误差
            return False, "文件时间戳异常，疑似时间篡改"

        return True, "文件完整性验证通过"
    except:
        return False, "文件验证失败"


if __name__ == "__main__":
    # 测试时间锚点
    anchor = TimeAnchor()
    valid, days, msg = anchor.verify_time()
    print(f"时间验证: {valid}, 使用天数: {days:.2f}, 消息: {msg}")

    # 测试加密解密
    from machine_fingerprint import get_machine_fingerprint
    fingerprint = get_machine_fingerprint()

    test_data = {"type": "trial", "expires": time.time() + 86400}
    encrypted = encrypt_license(test_data, fingerprint)
    decrypted = decrypt_license(encrypted, fingerprint)

    print(f"加密测试成功: {test_data == decrypted}")