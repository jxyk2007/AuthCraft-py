# AuthCraft-py | 分层验证混合模式认证系统

<div align="center">

[![Python Version](https://img.shields.io/badge/python-3.7%2B-blue.svg)](https://python.org)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey.svg)](https://github.com/yourusername/AuthCraft-py)

*一个轻量级、安全的Python软件授权认证系统*

[English](#english) | [中文](#中文)

</div>

---

## 中文

### 📖 项目简介

AuthCraft-py 是一个功能强大的Python软件授权认证系统，专为开发者提供灵活、安全的许可证管理方案。通过分层授权与混合验证机制，完美平衡用户体验与版权保护需求。

### ✨ 核心特性

#### 🔐 多重安全防护
- **机器绑定** - 基于MAC地址、CPU ID、主板序列号等硬件信息生成唯一指纹
- **时间锚点系统** - 防止系统时间回调绕过试用期限制
- **AES-256加密** - 许可证文件采用军用级加密标准
- **硬件时间戳** - 使用CPU性能计数器作为备用时钟验证
- **防篡改机制** - 数字签名确保许可证文件完整性

#### 📊 三层授权模式
1. **试用版 (TRIAL)**
   - 7天免费试用期
   - 纯离线验证，无需联网
   - 功能完整但带水印标识
   - 时间锚点防止倒退攻击

2. **标准版 (STANDARD)**
   - 离线使用30天 + 每15天联网校时一次
   - 严格的机器绑定验证
   - 完整功能无任何限制
   - 支持硬件指纹验证

3. **专业版 (PROFESSIONAL)**
   - 离线使用7天 + 每3天联网验证
   - 支持多机器授权使用
   - 解锁所有高级功能
   - 云端黑名单实时检查

#### 🌐 混合验证机制
- **离线基础验证** - 核心功能无需依赖网络连接
- **定期联网校时** - 确保系统时间准确性
- **宽限期模式** - 网络异常时提供离线缓冲期
- **功能分级控制** - 根据许可证类型动态控制功能访问权限

### 🚀 快速开始

#### 环境要求
- Python 3.7 或更高版本
- Windows / Linux / macOS 系统

#### 安装依赖
```bash
pip install cryptography>=3.4.8 requests>=2.28.0
```

#### 基本用法示例

```python
from auth import LicenseManager

# 创建许可证管理器
license_manager = LicenseManager(
    license_file="my_app.lic",
    server_url="http://your-server.com/api",  # 可选的验证服务器
    app_name="MyAwesomeApp"
)

# 验证许可证
auth_result = license_manager.verify_license()

if auth_result.success:
    print(f"✅ 认证成功: {auth_result.license_type.value}")
    print(f"⏰ 剩余天数: {auth_result.remaining_days:.1f}")
    print(f"🔧 可用功能: {', '.join(auth_result.features)}")
else:
    print(f"❌ 认证失败: {auth_result.message}")
```

#### 功能权限检查

```python
# 检查特定功能访问权限
if license_manager.has_feature("advanced_features"):
    # 执行高级功能逻辑
    perform_advanced_operation()
else:
    show_upgrade_prompt("需要标准版或专业版许可证")

# 检查是否需要显示水印
if license_manager.check_watermark_needed():
    add_watermark_to_output()
```

#### 装饰器集成方式

```python
def require_license(feature_name):
    def decorator(func):
        def wrapper(*args, **kwargs):
            if license_manager.has_feature(feature_name):
                return func(*args, **kwargs)
            else:
                raise PermissionError(f"功能 '{feature_name}' 需要相应许可证")
        return wrapper
    return decorator

@require_license("batch_processing")
def batch_convert_videos():
    """批量视频转换功能 - 需要专业版许可证"""
    # 批量处理逻辑
    pass
```

### 🛠️ 许可证生成

#### 交互式生成器
```bash
python -m auth.license_generator
```

#### 编程方式生成

```python
from auth import LicenseGenerator, LicenseType
from auth.machine_fingerprint import get_machine_fingerprint

# 创建许可证生成器
generator = LicenseGenerator(master_key="your_secure_master_key")

# 获取目标机器指纹
machine_fp = get_machine_fingerprint()

# 生成标准版许可证
license_data = generator.create_standard_license(
    machine_fingerprint=machine_fp,
    days=365,
    user_info={
        "name": "张三",
        "email": "user@example.com", 
        "company": "示例公司",
        "purchase_date": "2024-01-01"
    }
)

# 保存许可证文件
generator.save_license_to_file(license_data, "user_license.lic")
```

### 📁 项目结构

```
AuthCraft-py/
├── auth/                          # 核心认证模块
│   ├── __init__.py               # 模块导出接口
│   ├── license_manager.py        # 许可证管理器核心
│   ├── machine_fingerprint.py    # 机器指纹生成器
│   ├── crypto_utils.py          # 加密工具和时间锚点
│   ├── license_generator.py     # 许可证生成器
│   └── config.py               # 配置管理器
├── server/                       # 可选验证服务器
│   ├── app.py                   # Flask验证服务
│   ├── simple_server.py         # 简化服务器实现
│   └── docker-compose.yml       # Docker部署配置
├── example_usage.py             # 完整集成示例
├── demo_complete.py             # 演示程序
├── admin_panel.py               # 管理面板GUI
└── requirements.txt             # 依赖库清单
```

### 📊 功能权限对照表

| 功能模块 | 试用版 | 标准版 | 专业版 |
|----------|--------|--------|--------|
| 基础功能 | ✅ | ✅ | ✅ |
| 水印显示 | ✅ | ❌ | ❌ |
| 高级功能 | ❌ | ✅ | ✅ |
| 高清导出 | ❌ | ✅ | ✅ |
| 批量处理 | ❌ | ❌ | ✅ |
| API接口 | ❌ | ❌ | ✅ |
| 优先支持 | ❌ | ❌ | ✅ |
| 多机器授权 | ❌ | ❌ | ✅ |

### 🔒 安全机制详解

#### 时间篡改防护
1. **时间锚点链** - 记录应用每次运行时间，只允许时间前进
2. **硬件时间戳** - 使用CPU性能计数器交叉验证系统时间
3. **文件时间戳检查** - 监控关键文件修改时间异常
4. **网络时间同步** - 定期与服务器校对真实时间

#### 许可证保护机制
1. **严格机器绑定** - 许可证与特定硬件配置绑定
2. **AES-256加密** - 使用机器指纹派生的密钥加密许可证
3. **数字签名验证** - 防止许可证内容被恶意篡改
4. **在线状态验证** - 定期联网检查许可证有效性和黑名单状态

### 🚢 部署建议

#### 客户端集成步骤
1. 应用启动时立即调用 `verify_license()` 进行认证
2. 在关键功能入口使用 `has_feature()` 检查权限
3. 定期后台检查许可证状态变化
4. 优雅处理认证失败的各种情况

#### 服务端验证部署（可选）

启动验证服务器：
```bash
cd server
python start_server.py
# 或使用Docker
docker-compose up --build
```

示例验证服务端代码：
```python
from flask import Flask, request, jsonify

app = Flask(__name__)

@app.route('/verify', methods=['POST'])
def verify_license():
    data = request.json
    machine_fp = data.get('machine_fingerprint')
    license_type = data.get('license_type')
    
    # 查询许可证数据库进行验证
    if is_valid_license(machine_fp, license_type):
        return jsonify({
            'status': 'success',
            'message': '许可证验证通过',
            'server_time': time.time()
        })
    else:
        return jsonify({
            'status': 'failed', 
            'message': '许可证验证失败'
        }), 403
```

### ❓ 常见问题解答

#### Q: 如何获取用户的机器指纹？
**A:** 用户可运行以下命令获取：
```bash
python -c "from auth.machine_fingerprint import get_machine_fingerprint; print(get_machine_fingerprint())"
```

#### Q: 用户更换硬件设备后许可证失效怎么办？
**A:** 可以重新生成新的许可证，或者实现许可证迁移功能允许用户申请迁移。

#### Q: 网络验证服务器故障时用户能否继续使用？
**A:** 系统内置宽限期机制，短期网络异常不会影响正常使用。

#### Q: 如何进一步提升防破解能力？
**A:** 建议结合代码混淆、加壳、反调试等技术，但请注意没有绝对安全的防护。

### 📄 开源协议

本项目采用 MIT 开源协议，允许自由修改和商业使用。

### 🤝 技术支持

- 🐛 问题反馈：[GitHub Issues](https://github.com/yourusername/AuthCraft-py/issues)
- 📧 商务合作：contact@yourcompany.com
- 📖 详细文档：[Wiki](https://github.com/yourusername/AuthCraft-py/wiki)

---

## English

### 📖 Project Overview

AuthCraft-py is a powerful Python software licensing authentication system designed to provide developers with flexible and secure license management solutions. Through layered authorization and hybrid verification mechanisms, it perfectly balances user experience with copyright protection needs.

### ✨ Key Features

#### 🔐 Multi-layer Security Protection
- **Machine Binding** - Generate unique fingerprints based on MAC address, CPU ID, motherboard serial number and other hardware information
- **Time Anchor System** - Prevent system time rollback to bypass trial period restrictions
- **AES-256 Encryption** - License files use military-grade encryption standards
- **Hardware Timestamps** - Use CPU performance counters as backup clock verification
- **Anti-tampering Mechanism** - Digital signatures ensure license file integrity

#### 📊 Three-tier Authorization Modes
1. **Trial Version (TRIAL)**
   - 7-day free trial period
   - Pure offline verification, no internet required
   - Full functionality with watermark identification
   - Time anchor prevents rollback attacks

2. **Standard Version (STANDARD)**
   - Offline use for 30 days + online verification every 15 days
   - Strict machine binding verification
   - Complete functionality without any restrictions
   - Supports hardware fingerprint verification

3. **Professional Version (PROFESSIONAL)**
   - Offline use for 7 days + online verification every 3 days
   - Supports multi-machine authorization
   - Unlocks all advanced features
   - Real-time cloud blacklist checking

#### 🌐 Hybrid Verification Mechanism
- **Offline Basic Verification** - Core functions without network dependency
- **Periodic Online Time Sync** - Ensures system time accuracy
- **Grace Period Mode** - Provides offline buffer during network anomalies
- **Feature-level Control** - Dynamically controls feature access based on license type

### 🚀 Quick Start

#### System Requirements
- Python 3.7 or higher
- Windows / Linux / macOS systems

#### Install Dependencies
```bash
pip install cryptography>=3.4.8 requests>=2.28.0
```

#### Basic Usage Example

```python
from auth import LicenseManager

# Create license manager
license_manager = LicenseManager(
    license_file="my_app.lic",
    server_url="http://your-server.com/api",  # Optional verification server
    app_name="MyAwesomeApp"
)

# Verify license
auth_result = license_manager.verify_license()

if auth_result.success:
    print(f"✅ Authentication successful: {auth_result.license_type.value}")
    print(f"⏰ Remaining days: {auth_result.remaining_days:.1f}")
    print(f"🔧 Available features: {', '.join(auth_result.features)}")
else:
    print(f"❌ Authentication failed: {auth_result.message}")
```

#### Feature Permission Checking

```python
# Check specific feature access permissions
if license_manager.has_feature("advanced_features"):
    # Execute advanced feature logic
    perform_advanced_operation()
else:
    show_upgrade_prompt("Standard or Professional license required")

# Check if watermark is needed
if license_manager.check_watermark_needed():
    add_watermark_to_output()
```

#### Decorator Integration

```python
def require_license(feature_name):
    def decorator(func):
        def wrapper(*args, **kwargs):
            if license_manager.has_feature(feature_name):
                return func(*args, **kwargs)
            else:
                raise PermissionError(f"Feature '{feature_name}' requires appropriate license")
        return wrapper
    return decorator

@require_license("batch_processing")
def batch_convert_videos():
    """Batch video conversion - requires Professional license"""
    # Batch processing logic
    pass
```

### 🛠️ License Generation

#### Interactive Generator
```bash
python -m auth.license_generator
```

#### Programmatic Generation

```python
from auth import LicenseGenerator, LicenseType
from auth.machine_fingerprint import get_machine_fingerprint

# Create license generator
generator = LicenseGenerator(master_key="your_secure_master_key")

# Get target machine fingerprint
machine_fp = get_machine_fingerprint()

# Generate standard license
license_data = generator.create_standard_license(
    machine_fingerprint=machine_fp,
    days=365,
    user_info={
        "name": "John Doe",
        "email": "user@example.com",
        "company": "Example Corp",
        "purchase_date": "2024-01-01"
    }
)

# Save license file
generator.save_license_to_file(license_data, "user_license.lic")
```

### 📁 Project Structure

```
AuthCraft-py/
├── auth/                          # Core authentication module
│   ├── __init__.py               # Module export interface
│   ├── license_manager.py        # License manager core
│   ├── machine_fingerprint.py    # Machine fingerprint generator
│   ├── crypto_utils.py          # Encryption utilities and time anchor
│   ├── license_generator.py     # License generator
│   └── config.py               # Configuration manager
├── server/                       # Optional verification server
│   ├── app.py                   # Flask verification service
│   ├── simple_server.py         # Simplified server implementation
│   └── docker-compose.yml       # Docker deployment config
├── example_usage.py             # Complete integration example
├── demo_complete.py             # Demo program
├── admin_panel.py               # Management panel GUI
└── requirements.txt             # Dependencies list
```

### 📊 Feature Permission Matrix

| Feature Module | Trial | Standard | Professional |
|----------------|-------|----------|--------------|
| Basic Features | ✅ | ✅ | ✅ |
| Watermark Display | ✅ | ❌ | ❌ |
| Advanced Features | ❌ | ✅ | ✅ |
| HD Export | ❌ | ✅ | ✅ |
| Batch Processing | ❌ | ❌ | ✅ |
| API Access | ❌ | ❌ | ✅ |
| Priority Support | ❌ | ❌ | ✅ |
| Multi-machine Auth | ❌ | ❌ | ✅ |

### 🔒 Security Mechanism Details

#### Time Tampering Protection
1. **Time Anchor Chain** - Records application runtime, only allows time progression
2. **Hardware Timestamps** - Cross-verifies system time using CPU performance counters
3. **File Timestamp Check** - Monitors critical file modification time anomalies
4. **Network Time Sync** - Periodically synchronizes with server for real time

#### License Protection Mechanisms
1. **Strict Machine Binding** - License bound to specific hardware configuration
2. **AES-256 Encryption** - Encrypts license using machine fingerprint-derived keys
3. **Digital Signature Verification** - Prevents malicious license content tampering
4. **Online Status Verification** - Periodically checks license validity and blacklist status

### 🚢 Deployment Recommendations

#### Client Integration Steps
1. Call `verify_license()` immediately upon application startup
2. Use `has_feature()` at critical feature entry points to check permissions
3. Periodically check license status changes in background
4. Gracefully handle various authentication failure scenarios

#### Server Verification Deployment (Optional)

Start verification server:
```bash
cd server
python start_server.py
# Or use Docker
docker-compose up --build
```

Example verification server code:
```python
from flask import Flask, request, jsonify

app = Flask(__name__)

@app.route('/verify', methods=['POST'])
def verify_license():
    data = request.json
    machine_fp = data.get('machine_fingerprint')
    license_type = data.get('license_type')
    
    # Query license database for verification
    if is_valid_license(machine_fp, license_type):
        return jsonify({
            'status': 'success',
            'message': 'License verification passed',
            'server_time': time.time()
        })
    else:
        return jsonify({
            'status': 'failed',
            'message': 'License verification failed'
        }), 403
```

### ❓ Frequently Asked Questions

#### Q: How to get user's machine fingerprint?
**A:** Users can run the following command:
```bash
python -c "from auth.machine_fingerprint import get_machine_fingerprint; print(get_machine_fingerprint())"
```

#### Q: What happens when users change hardware and license becomes invalid?
**A:** You can regenerate a new license or implement license migration functionality to allow users to request migration.

#### Q: Can users continue using when network verification server fails?
**A:** The system has built-in grace period mechanism, short-term network anomalies won't affect normal usage.

#### Q: How to further enhance anti-cracking capabilities?
**A:** Consider combining with code obfuscation, packing, anti-debugging techniques, but note that no protection is absolutely secure.

### 📄 Open Source License

This project uses the MIT open source license, allowing free modification and commercial use.

### 🤝 Technical Support

- 🐛 Bug Reports: [GitHub Issues](https://github.com/yourusername/AuthCraft-py/issues)
- 📧 Business Cooperation: contact@yourcompany.com
- 📖 Detailed Documentation: [Wiki](https://github.com/yourusername/AuthCraft-py/wiki)

---

<div align="center">

**⭐ If this project helps you, please give it a star! ⭐**

**如果这个项目对您有帮助，请给个星标支持！**

</div>