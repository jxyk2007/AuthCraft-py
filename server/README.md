# 许可证验证服务器

## 概述

这是一个基于Flask的许可证验证服务器，提供联网验证、黑名单管理、统计分析等功能。

## 功能特性

### 🔐 核心验证功能
- **许可证验证** - 验证客户端许可证有效性
- **机器绑定** - 基于机器指纹的设备绑定
- **时间验证** - 检查许可证过期时间
- **状态管理** - 支持激活、暂停、过期、拉黑等状态

### 🛡️ 安全控制
- **黑名单系统** - 支持拉黑违规设备
- **验证日志** - 记录所有验证请求
- **IP跟踪** - 记录验证来源IP
- **防滥用** - 验证频率统计

### 📊 管理功能
- **Web管理界面** - 浏览器访问管理后台
- **许可证管理** - 查看、编辑、暂停许可证
- **统计分析** - 使用情况统计
- **批量操作** - 支持批量导入和管理

## 快速开始

### 1. 安装依赖

```bash
cd server
pip install -r requirements.txt
```

### 2. 启动服务器

```bash
python app.py
```

服务器将在 `http://localhost:8080` 启动

### 3. 访问管理界面

打开浏览器访问: `http://localhost:8080/admin`

## API接口

### 验证许可证

**POST** `/api/verify`

请求数据:
```json
{
    "machine_fingerprint": "设备指纹",
    "license_type": "许可证类型",
    "app_name": "应用名称",
    "version": "版本号"
}
```

响应数据:
```json
{
    "status": "success",
    "message": "验证成功",
    "license_type": "standard",
    "remaining_days": 300.5,
    "expires_at": "2024-12-31T23:59:59"
}
```

### 注册许可证

**POST** `/api/register`

请求数据:
```json
{
    "machine_fingerprint": "设备指纹",
    "license_type": "许可证类型",
    "duration_days": 365,
    "user_info": {
        "name": "用户名",
        "email": "邮箱"
    }
}
```

### 管理员接口

- **GET** `/api/admin/licenses` - 获取许可证列表
- **PUT** `/api/admin/license/<id>` - 更新许可证
- **POST** `/api/admin/blacklist` - 添加黑名单
- **GET** `/api/stats` - 获取统计信息

## 数据库结构

### license_record 表
- `id` - 主键
- `machine_fingerprint` - 机器指纹 (唯一)
- `license_type` - 许可证类型
- `status` - 状态 (active/suspended/expired/blacklisted)
- `created_at` - 创建时间
- `expires_at` - 过期时间
- `last_verify_at` - 最后验证时间
- `verify_count` - 验证次数
- `user_info` - 用户信息 (JSON)
- `notes` - 备注

### verify_log 表
- `id` - 主键
- `machine_fingerprint` - 机器指纹
- `verify_time` - 验证时间
- `result` - 验证结果
- `ip_address` - IP地址
- `user_agent` - 用户代理
- `app_version` - 应用版本

### blacklist_entry 表
- `id` - 主键
- `machine_fingerprint` - 机器指纹
- `reason` - 拉黑原因
- `created_at` - 创建时间
- `created_by` - 创建者

## 服务器管理

### 使用管理工具

```bash
python server_admin.py
```

管理工具功能:
1. 导入单个许可证
2. 批量导入许可证
3. 添加到黑名单
4. 从黑名单移除
5. 延长许可证
6. 列出许可证
7. 查看统计信息
8. 创建示例数据

### 批量导入许可证

创建JSON文件 `licenses.json`:

```json
[
    {
        "machine_fingerprint": "用户1的机器指纹",
        "license_type": "standard",
        "duration_days": 365,
        "user_info": {
            "name": "张三",
            "email": "zhangsan@example.com",
            "company": "示例公司"
        }
    },
    {
        "machine_fingerprint": "用户2的机器指纹",
        "license_type": "professional",
        "duration_days": 730,
        "user_info": {
            "name": "李四",
            "email": "lisi@example.com"
        }
    }
]
```

然后运行:
```bash
python server_admin.py
# 选择 "2. 批量导入许可证"
# 输入文件路径: licenses.json
```

## 部署到生产环境

### 1. 使用 Gunicorn (推荐)

```bash
# 安装 gunicorn
pip install gunicorn

# 启动服务器
gunicorn -w 4 -b 0.0.0.0:8080 app:app
```

### 2. 使用 Nginx 反向代理

创建 nginx 配置文件:

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:8080;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
```

### 3. 使用 Docker

创建 `Dockerfile`:

```dockerfile
FROM python:3.9-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

EXPOSE 8080
CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:8080", "app:app"]
```

构建和运行:

```bash
docker build -t license-server .
docker run -p 8080:8080 -v $(pwd)/license_server.db:/app/license_server.db license-server
```

### 4. 环境变量配置

支持的环境变量:

- `DATABASE_URL` - 数据库连接URL
- `SECRET_KEY` - Flask密钥
- `FLASK_ENV` - 运行环境 (production/development)

## 客户端配置

在客户端认证系统中设置服务器URL:

```python
from auth import LicenseManager

# 配置验证服务器URL
manager = LicenseManager(
    license_file="user_license.lic",
    server_url="http://your-server.com:8080/api",  # 你的服务器地址
    app_name="YourApp"
)

# 验证许可证（会自动进行联网验证）
result = manager.verify_license()
```

或者通过配置文件:

```python
from auth import auth_config

# 设置默认验证服务器
auth_config.config["server"]["default_verify_url"] = "http://your-server.com:8080/api"
auth_config.save_config()
```

## 安全建议

### 1. 生产环境配置
- 修改默认密钥 `SECRET_KEY`
- 使用HTTPS加密传输
- 配置防火墙限制访问
- 定期备份数据库

### 2. 数据库安全
- 定期备份 `license_server.db`
- 设置数据库访问权限
- 考虑使用PostgreSQL等生产级数据库

### 3. 监控和日志
- 监控验证频率异常
- 设置告警机制
- 定期清理过期日志

### 4. API安全
- 添加API密钥验证
- 限制请求频率
- 记录异常访问

## 故障排除

### 常见问题

1. **数据库连接失败**
   - 检查数据库文件权限
   - 确认数据库文件路径正确

2. **API验证失败**
   - 检查网络连接
   - 确认服务器地址配置正确
   - 查看服务器日志

3. **管理界面无法访问**
   - 检查防火墙设置
   - 确认端口8080未被占用

### 日志查看

```bash
# 查看验证日志
python -c "
import sqlite3
conn = sqlite3.connect('license_server.db')
cursor = conn.cursor()
cursor.execute('SELECT * FROM verify_log ORDER BY verify_time DESC LIMIT 10')
for row in cursor.fetchall():
    print(row)
conn.close()
"
```

## 许可证

MIT License - 可自由修改和商用

## 技术支持

如有问题请检查:
1. 服务器日志
2. 数据库状态
3. 网络连接
4. 防火墙设置