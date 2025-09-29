# -*- coding: utf-8 -*-
"""
机器指纹生成模块
结合多种硬件信息生成唯一标识
"""

import uuid
import platform
import hashlib
import subprocess
import re


def get_cpu_info():
    """获取CPU信息"""
    try:
        if platform.system() == "Windows":
            result = subprocess.run(
                ["wmic", "cpu", "get", "ProcessorId"],
                capture_output=True, text=True, timeout=5
            )
            cpu_id = re.findall(r'\w+', result.stdout)
            return cpu_id[1] if len(cpu_id) > 1 else "unknown"
        else:
            # Linux/Mac
            with open('/proc/cpuinfo', 'r') as f:
                for line in f:
                    if 'serial' in line.lower():
                        return line.split(':')[1].strip()
        return "unknown"
    except:
        return "unknown"


def get_motherboard_serial():
    """获取主板序列号"""
    try:
        if platform.system() == "Windows":
            result = subprocess.run(
                ["wmic", "baseboard", "get", "SerialNumber"],
                capture_output=True, text=True, timeout=5
            )
            serial = re.findall(r'\w+', result.stdout)
            return serial[1] if len(serial) > 1 else "unknown"
        else:
            result = subprocess.run(
                ["dmidecode", "-s", "baseboard-serial-number"],
                capture_output=True, text=True, timeout=5
            )
            return result.stdout.strip() or "unknown"
    except:
        return "unknown"


def get_disk_serial():
    """获取硬盘序列号"""
    try:
        if platform.system() == "Windows":
            result = subprocess.run(
                ["wmic", "diskdrive", "get", "SerialNumber"],
                capture_output=True, text=True, timeout=5
            )
            serials = re.findall(r'\w+', result.stdout)
            return serials[1] if len(serials) > 1 else "unknown"
        else:
            result = subprocess.run(
                ["lsblk", "-d", "-o", "SERIAL"],
                capture_output=True, text=True, timeout=5
            )
            lines = result.stdout.strip().split('\n')
            return lines[1] if len(lines) > 1 else "unknown"
    except:
        return "unknown"


def get_machine_fingerprint():
    """
    生成机器指纹
    结合MAC地址、CPU ID、主板序列号等信息
    """
    # 基础信息
    mac_address = ':'.join(['{:02x}'.format((uuid.getnode() >> i) & 0xff)
                           for i in range(0, 8*6, 8)][::-1])

    # 硬件信息
    cpu_id = get_cpu_info()
    motherboard_serial = get_motherboard_serial()
    disk_serial = get_disk_serial()

    # 系统信息
    hostname = platform.node()
    system_info = f"{platform.system()}-{platform.release()}"

    # 组合所有信息
    fingerprint_data = f"{mac_address}|{cpu_id}|{motherboard_serial}|{disk_serial}|{hostname}|{system_info}"

    # 生成SHA256哈希
    fingerprint = hashlib.sha256(fingerprint_data.encode('utf-8')).hexdigest()

    return fingerprint


def get_simple_machine_id():
    """获取简化的机器ID（兼容模式）"""
    mac_address = ':'.join(['{:02x}'.format((uuid.getnode() >> i) & 0xff)
                           for i in range(0, 8*6, 8)][::-1])
    return hashlib.md5(mac_address.encode()).hexdigest()


if __name__ == "__main__":
    print("机器指纹:", get_machine_fingerprint())
    print("简化机器ID:", get_simple_machine_id())