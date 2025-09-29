# -*- coding: utf-8 -*-
"""
简化版许可证验证服务器
只使用Flask和SQLite，不依赖Flask-SQLAlchemy
"""

from flask import Flask, request, jsonify, render_template_string
import sqlite3
import json
import time
from datetime import datetime, timedelta
import os

app = Flask(__name__)

# 数据库文件路径
DB_PATH = "license_server.db"


def init_database():
    """初始化数据库"""
    conn = sqlite3.connect(DB_PATH)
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
    print("数据库初始化完成")


def get_db_connection():
    """获取数据库连接"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # 使结果可以像字典一样访问
    return conn


@app.route('/api/verify', methods=['POST'])
def verify_license():
    """验证许可证"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'status': 'error', 'message': '无效的请求数据'}), 400

        machine_fingerprint = data.get('machine_fingerprint')
        license_type = data.get('license_type')
        app_name = data.get('app_name', 'Unknown')
        app_version = data.get('version', '1.0.0')

        if not machine_fingerprint or not license_type:
            return jsonify({'status': 'error', 'message': '缺少必要参数'}), 400

        conn = get_db_connection()
        cursor = conn.cursor()

        # 记录验证日志
        cursor.execute('''
            INSERT INTO verify_log (machine_fingerprint, ip_address, user_agent, app_version, result)
            VALUES (?, ?, ?, ?, ?)
        ''', (machine_fingerprint, request.remote_addr, request.headers.get('User-Agent', ''), app_version, 'unknown'))

        # 检查黑名单
        cursor.execute('SELECT reason FROM blacklist_entry WHERE machine_fingerprint = ?', (machine_fingerprint,))
        blacklist_entry = cursor.fetchone()

        if blacklist_entry:
            cursor.execute('UPDATE verify_log SET result = ? WHERE rowid = last_insert_rowid()', ('blacklisted',))
            conn.commit()
            conn.close()
            return jsonify({
                'status': 'error',
                'message': f'许可证已被列入黑名单: {blacklist_entry["reason"]}'
            }), 403

        # 查找许可证记录
        cursor.execute('SELECT * FROM license_record WHERE machine_fingerprint = ?', (machine_fingerprint,))
        license_record = cursor.fetchone()

        if not license_record:
            cursor.execute('UPDATE verify_log SET result = ? WHERE rowid = last_insert_rowid()', ('not_found',))
            conn.commit()
            conn.close()
            return jsonify({
                'status': 'error',
                'message': '许可证记录不存在'
            }), 404

        # 检查许可证状态
        if license_record['status'] != 'active':
            cursor.execute('UPDATE verify_log SET result = ? WHERE rowid = last_insert_rowid()', ('suspended',))
            conn.commit()
            conn.close()
            return jsonify({
                'status': 'error',
                'message': f'许可证状态异常: {license_record["status"]}'
            }), 403

        # 检查过期时间
        expires_at = datetime.fromisoformat(license_record['expires_at'])
        current_time = datetime.now()

        if expires_at <= current_time:
            cursor.execute('UPDATE license_record SET status = ? WHERE id = ?', ('expired', license_record['id']))
            cursor.execute('UPDATE verify_log SET result = ? WHERE rowid = last_insert_rowid()', ('expired',))
            conn.commit()
            conn.close()
            return jsonify({
                'status': 'error',
                'message': '许可证已过期'
            }), 403

        # 检查许可证类型匹配
        if license_record['license_type'] != license_type:
            cursor.execute('UPDATE verify_log SET result = ? WHERE rowid = last_insert_rowid()', ('type_mismatch',))
            conn.commit()
            conn.close()
            return jsonify({
                'status': 'error',
                'message': '许可证类型不匹配'
            }), 403

        # 验证成功，更新记录
        cursor.execute('''
            UPDATE license_record
            SET last_verify_at = CURRENT_TIMESTAMP, verify_count = verify_count + 1
            WHERE id = ?
        ''', (license_record['id'],))

        cursor.execute('UPDATE verify_log SET result = ? WHERE rowid = last_insert_rowid()', ('success',))
        conn.commit()

        # 计算剩余天数
        remaining_seconds = (expires_at - current_time).total_seconds()
        remaining_days = remaining_seconds / 86400

        conn.close()

        return jsonify({
            'status': 'success',
            'message': '验证成功',
            'license_type': license_record['license_type'],
            'remaining_days': remaining_days,
            'expires_at': license_record['expires_at']
        })

    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'服务器内部错误: {str(e)}'
        }), 500


@app.route('/api/register', methods=['POST'])
def register_license():
    """注册新许可证"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'status': 'error', 'message': '无效的请求数据'}), 400

        machine_fingerprint = data.get('machine_fingerprint')
        license_type = data.get('license_type', 'trial')
        duration_days = data.get('duration_days', 7)
        user_info = data.get('user_info', {})

        if not machine_fingerprint:
            return jsonify({'status': 'error', 'message': '缺少机器指纹'}), 400

        conn = get_db_connection()
        cursor = conn.cursor()

        # 检查是否已存在
        cursor.execute('SELECT id FROM license_record WHERE machine_fingerprint = ?', (machine_fingerprint,))
        existing_record = cursor.fetchone()

        if existing_record:
            conn.close()
            return jsonify({
                'status': 'error',
                'message': '该机器已注册过许可证'
            }), 409

        # 创建新记录
        expires_at = (datetime.now() + timedelta(days=duration_days)).isoformat()
        cursor.execute('''
            INSERT INTO license_record
            (machine_fingerprint, license_type, expires_at, user_info)
            VALUES (?, ?, ?, ?)
        ''', (machine_fingerprint, license_type, expires_at, json.dumps(user_info) if user_info else None))

        license_id = cursor.lastrowid
        conn.commit()
        conn.close()

        return jsonify({
            'status': 'success',
            'message': '许可证注册成功',
            'license_id': license_id,
            'expires_at': expires_at
        })

    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'注册失败: {str(e)}'
        }), 500


@app.route('/api/stats', methods=['GET'])
def get_statistics():
    """获取统计信息"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # 基本统计
        cursor.execute('SELECT COUNT(*) FROM license_record')
        total_licenses = cursor.fetchone()[0]

        cursor.execute('SELECT COUNT(*) FROM license_record WHERE status = "active"')
        active_licenses = cursor.fetchone()[0]

        cursor.execute('SELECT COUNT(*) FROM license_record WHERE status = "expired"')
        expired_licenses = cursor.fetchone()[0]

        cursor.execute('SELECT COUNT(*) FROM blacklist_entry')
        blacklisted_count = cursor.fetchone()[0]

        # 今日验证次数
        cursor.execute('SELECT COUNT(*) FROM verify_log WHERE date(verify_time) = date("now")')
        today_verifies = cursor.fetchone()[0]

        # 按许可证类型统计
        cursor.execute('SELECT license_type, COUNT(*) FROM license_record GROUP BY license_type')
        type_stats = dict(cursor.fetchall())

        conn.close()

        return jsonify({
            'status': 'success',
            'statistics': {
                'total_licenses': total_licenses,
                'active_licenses': active_licenses,
                'expired_licenses': expired_licenses,
                'blacklisted_count': blacklisted_count,
                'today_verifies': today_verifies,
                'license_types': type_stats
            }
        })

    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'统计失败: {str(e)}'
        }), 500


@app.route('/admin')
def admin_dashboard():
    """简化的管理界面"""
    return render_template_string(SIMPLE_ADMIN_TEMPLATE)


# 简化的管理界面模板
SIMPLE_ADMIN_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head>
    <title>许可证管理后台</title>
    <meta charset="utf-8">
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; }
        .container { max-width: 1000px; margin: 0 auto; }
        .stats { display: flex; gap: 20px; margin: 20px 0; }
        .stat-card { background: #f5f5f5; padding: 15px; border-radius: 5px; flex: 1; text-align: center; }
        .stat-card h3 { margin: 0 0 10px 0; color: #333; }
        .stat-card p { margin: 0; font-size: 24px; font-weight: bold; color: #007bff; }
        .section { margin: 30px 0; }
        .btn { padding: 8px 16px; margin: 5px; border: none; border-radius: 4px; cursor: pointer; }
        .btn-primary { background: #007bff; color: white; }
        .btn-success { background: #28a745; color: white; }
        .btn:hover { opacity: 0.8; }
        .log-container { max-height: 300px; overflow-y: auto; border: 1px solid #ddd; padding: 10px; background: #f9f9f9; }
        .log-entry { margin: 5px 0; font-family: monospace; font-size: 12px; }
    </style>
</head>
<body>
    <div class="container">
        <h1>许可证管理后台</h1>

        <div class="stats" id="stats">
            <div class="stat-card">
                <h3>总许可证</h3>
                <p id="total-licenses">-</p>
            </div>
            <div class="stat-card">
                <h3>活跃许可证</h3>
                <p id="active-licenses">-</p>
            </div>
            <div class="stat-card">
                <h3>今日验证</h3>
                <p id="today-verifies">-</p>
            </div>
            <div class="stat-card">
                <h3>黑名单</h3>
                <p id="blacklisted-count">-</p>
            </div>
        </div>

        <div class="section">
            <h2>快速操作</h2>
            <button class="btn btn-primary" onclick="refreshStats()">刷新统计</button>
            <button class="btn btn-success" onclick="showApiInfo()">API信息</button>
        </div>

        <div class="section">
            <h2>服务器状态</h2>
            <p>服务器运行正常</p>
            <p>数据库: SQLite</p>
            <p>API端点: /api/verify, /api/register, /api/stats</p>
        </div>

        <div class="section">
            <h2>使用说明</h2>
            <p>1. 使用 /api/register 注册新许可证</p>
            <p>2. 使用 /api/verify 验证许可证</p>
            <p>3. 使用服务器管理工具进行批量操作</p>
        </div>
    </div>

    <script>
        function refreshStats() {
            fetch('/api/stats')
                .then(response => response.json())
                .then(data => {
                    if (data.status === 'success') {
                        const stats = data.statistics;
                        document.getElementById('total-licenses').textContent = stats.total_licenses;
                        document.getElementById('active-licenses').textContent = stats.active_licenses;
                        document.getElementById('today-verifies').textContent = stats.today_verifies;
                        document.getElementById('blacklisted-count').textContent = stats.blacklisted_count;
                    }
                })
                .catch(error => {
                    console.error('加载统计失败:', error);
                    alert('加载统计失败');
                });
        }

        function showApiInfo() {
            alert('API端点:\\n\\n/api/verify - POST - 验证许可证\\n/api/register - POST - 注册许可证\\n/api/stats - GET - 获取统计\\n\\n详细文档请查看 server/README.md');
        }

        // 页面加载时刷新统计
        document.addEventListener('DOMContentLoaded', refreshStats);

        // 每30秒自动刷新
        setInterval(refreshStats, 30000);
    </script>
</body>
</html>
'''


if __name__ == '__main__':
    # 初始化数据库
    init_database()

    print("启动简化版许可证验证服务器...")
    print("访问地址: http://localhost:8080")
    print("管理界面: http://localhost:8080/admin")
    print("按 Ctrl+C 停止服务器")

    # 启动服务器
    app.run(host='0.0.0.0', port=8080, debug=True)