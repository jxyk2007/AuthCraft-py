# -*- coding: utf-8 -*-
"""
许可证验证服务器
提供联网验证、黑名单检查、远程控制等功能
"""

from flask import Flask, request, jsonify, render_template_string

# 兼容不同版本的Flask-SQLAlchemy导入
try:
    from flask_sqlalchemy import SQLAlchemy
except ImportError:
    try:
        from flask.ext.sqlalchemy import SQLAlchemy
    except ImportError:
        print("Flask-SQLAlchemy未正确安装，请运行: pip install Flask-SQLAlchemy")
        exit(1)
import sqlite3
import hashlib
import time
import json
from datetime import datetime, timedelta
import os

app = Flask(__name__)

# 配置数据库
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///license_server.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'your-secret-key-change-this-in-production'

db = SQLAlchemy(app)


# 数据库模型
class LicenseRecord(db.Model):
    """许可证记录"""
    id = db.Column(db.Integer, primary_key=True)
    machine_fingerprint = db.Column(db.String(128), unique=True, nullable=False)
    license_type = db.Column(db.String(32), nullable=False)  # trial, standard, professional
    status = db.Column(db.String(32), default='active')  # active, suspended, expired, blacklisted
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    expires_at = db.Column(db.DateTime, nullable=False)
    last_verify_at = db.Column(db.DateTime)
    verify_count = db.Column(db.Integer, default=0)
    user_info = db.Column(db.Text)  # JSON格式的用户信息
    notes = db.Column(db.Text)

    def to_dict(self):
        return {
            'id': self.id,
            'machine_fingerprint': self.machine_fingerprint,
            'license_type': self.license_type,
            'status': self.status,
            'created_at': self.created_at.isoformat(),
            'expires_at': self.expires_at.isoformat(),
            'last_verify_at': self.last_verify_at.isoformat() if self.last_verify_at else None,
            'verify_count': self.verify_count,
            'user_info': json.loads(self.user_info) if self.user_info else None,
            'notes': self.notes
        }


class VerifyLog(db.Model):
    """验证日志"""
    id = db.Column(db.Integer, primary_key=True)
    machine_fingerprint = db.Column(db.String(128), nullable=False)
    verify_time = db.Column(db.DateTime, default=datetime.utcnow)
    result = db.Column(db.String(32), nullable=False)  # success, failed, blacklisted
    ip_address = db.Column(db.String(45))
    user_agent = db.Column(db.Text)
    app_version = db.Column(db.String(32))


class BlacklistEntry(db.Model):
    """黑名单"""
    id = db.Column(db.Integer, primary_key=True)
    machine_fingerprint = db.Column(db.String(128), unique=True, nullable=False)
    reason = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    created_by = db.Column(db.String(64))


# API路由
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

        # 记录验证日志
        log_entry = VerifyLog(
            machine_fingerprint=machine_fingerprint,
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent', ''),
            app_version=app_version,
            result='unknown'
        )

        # 检查黑名单
        blacklist_entry = BlacklistEntry.query.filter_by(
            machine_fingerprint=machine_fingerprint
        ).first()

        if blacklist_entry:
            log_entry.result = 'blacklisted'
            db.session.add(log_entry)
            db.session.commit()
            return jsonify({
                'status': 'error',
                'message': f'许可证已被列入黑名单: {blacklist_entry.reason}'
            }), 403

        # 查找许可证记录
        license_record = LicenseRecord.query.filter_by(
            machine_fingerprint=machine_fingerprint
        ).first()

        if not license_record:
            log_entry.result = 'not_found'
            db.session.add(log_entry)
            db.session.commit()
            return jsonify({
                'status': 'error',
                'message': '许可证记录不存在'
            }), 404

        # 检查许可证状态
        if license_record.status != 'active':
            log_entry.result = 'suspended'
            db.session.add(log_entry)
            db.session.commit()
            return jsonify({
                'status': 'error',
                'message': f'许可证状态异常: {license_record.status}'
            }), 403

        # 检查过期时间
        current_time = datetime.utcnow()
        if license_record.expires_at <= current_time:
            license_record.status = 'expired'
            log_entry.result = 'expired'
            db.session.add(log_entry)
            db.session.commit()
            return jsonify({
                'status': 'error',
                'message': '许可证已过期'
            }), 403

        # 检查许可证类型匹配
        if license_record.license_type != license_type:
            log_entry.result = 'type_mismatch'
            db.session.add(log_entry)
            db.session.commit()
            return jsonify({
                'status': 'error',
                'message': '许可证类型不匹配'
            }), 403

        # 验证成功，更新记录
        license_record.last_verify_at = current_time
        license_record.verify_count += 1
        log_entry.result = 'success'

        db.session.add(log_entry)
        db.session.commit()

        # 计算剩余天数
        remaining_seconds = (license_record.expires_at - current_time).total_seconds()
        remaining_days = remaining_seconds / 86400

        return jsonify({
            'status': 'success',
            'message': '验证成功',
            'license_type': license_record.license_type,
            'remaining_days': remaining_days,
            'expires_at': license_record.expires_at.isoformat()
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

        # 检查是否已存在
        existing_record = LicenseRecord.query.filter_by(
            machine_fingerprint=machine_fingerprint
        ).first()

        if existing_record:
            return jsonify({
                'status': 'error',
                'message': '该机器已注册过许可证'
            }), 409

        # 创建新记录
        expires_at = datetime.utcnow() + timedelta(days=duration_days)
        new_record = LicenseRecord(
            machine_fingerprint=machine_fingerprint,
            license_type=license_type,
            expires_at=expires_at,
            user_info=json.dumps(user_info) if user_info else None
        )

        db.session.add(new_record)
        db.session.commit()

        return jsonify({
            'status': 'success',
            'message': '许可证注册成功',
            'license_id': new_record.id,
            'expires_at': expires_at.isoformat()
        })

    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'注册失败: {str(e)}'
        }), 500


@app.route('/api/admin/licenses', methods=['GET'])
def list_licenses():
    """列出所有许可证（管理员接口）"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        status_filter = request.args.get('status')

        query = LicenseRecord.query
        if status_filter:
            query = query.filter_by(status=status_filter)

        pagination = query.paginate(
            page=page, per_page=per_page, error_out=False
        )

        licenses = [record.to_dict() for record in pagination.items]

        return jsonify({
            'status': 'success',
            'licenses': licenses,
            'total': pagination.total,
            'pages': pagination.pages,
            'current_page': page
        })

    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'查询失败: {str(e)}'
        }), 500


@app.route('/api/admin/license/<int:license_id>', methods=['PUT'])
def update_license(license_id):
    """更新许可证状态（管理员接口）"""
    try:
        data = request.get_json()
        license_record = LicenseRecord.query.get_or_404(license_id)

        # 可更新的字段
        if 'status' in data:
            license_record.status = data['status']
        if 'expires_at' in data:
            license_record.expires_at = datetime.fromisoformat(data['expires_at'])
        if 'notes' in data:
            license_record.notes = data['notes']

        db.session.commit()

        return jsonify({
            'status': 'success',
            'message': '许可证更新成功',
            'license': license_record.to_dict()
        })

    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'更新失败: {str(e)}'
        }), 500


@app.route('/api/admin/blacklist', methods=['POST'])
def add_to_blacklist():
    """添加到黑名单"""
    try:
        data = request.get_json()
        machine_fingerprint = data.get('machine_fingerprint')
        reason = data.get('reason', '违反使用条款')

        if not machine_fingerprint:
            return jsonify({'status': 'error', 'message': '缺少机器指纹'}), 400

        # 检查是否已在黑名单
        existing_entry = BlacklistEntry.query.filter_by(
            machine_fingerprint=machine_fingerprint
        ).first()

        if existing_entry:
            return jsonify({
                'status': 'error',
                'message': '该机器已在黑名单中'
            }), 409

        # 添加到黑名单
        blacklist_entry = BlacklistEntry(
            machine_fingerprint=machine_fingerprint,
            reason=reason,
            created_by='admin'
        )

        # 同时更新许可证状态
        license_record = LicenseRecord.query.filter_by(
            machine_fingerprint=machine_fingerprint
        ).first()
        if license_record:
            license_record.status = 'blacklisted'

        db.session.add(blacklist_entry)
        db.session.commit()

        return jsonify({
            'status': 'success',
            'message': '已添加到黑名单'
        })

    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'添加失败: {str(e)}'
        }), 500


@app.route('/api/stats', methods=['GET'])
def get_statistics():
    """获取统计信息"""
    try:
        total_licenses = LicenseRecord.query.count()
        active_licenses = LicenseRecord.query.filter_by(status='active').count()
        expired_licenses = LicenseRecord.query.filter_by(status='expired').count()
        blacklisted_count = BlacklistEntry.query.count()

        # 今日验证次数
        today = datetime.utcnow().date()
        today_verifies = VerifyLog.query.filter(
            VerifyLog.verify_time >= today
        ).count()

        # 按许可证类型统计
        license_types = db.session.query(
            LicenseRecord.license_type,
            db.func.count(LicenseRecord.id)
        ).group_by(LicenseRecord.license_type).all()

        type_stats = {license_type: count for license_type, count in license_types}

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


# 简单的Web管理界面
@app.route('/admin')
def admin_dashboard():
    """管理员仪表板"""
    return render_template_string(ADMIN_TEMPLATE)


# 初始化数据库
@app.before_first_request
def create_tables():
    db.create_all()


# HTML模板
ADMIN_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head>
    <title>许可证管理后台</title>
    <meta charset="utf-8">
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; }
        .container { max-width: 1200px; margin: 0 auto; }
        .stats { display: flex; gap: 20px; margin: 20px 0; }
        .stat-card { background: #f5f5f5; padding: 15px; border-radius: 5px; flex: 1; }
        .license-list { margin: 20px 0; }
        table { width: 100%; border-collapse: collapse; }
        th, td { border: 1px solid #ddd; padding: 8px; text-align: left; }
        th { background-color: #f2f2f2; }
        .btn { padding: 5px 10px; margin: 2px; border: none; border-radius: 3px; cursor: pointer; }
        .btn-danger { background: #dc3545; color: white; }
        .btn-success { background: #28a745; color: white; }
        .btn-warning { background: #ffc107; color: black; }
    </style>
</head>
<body>
    <div class="container">
        <h1>许可证管理后台</h1>

        <div class="stats" id="stats">
            <div class="stat-card">
                <h3>总许可证</h3>
                <p id="total-licenses">加载中...</p>
            </div>
            <div class="stat-card">
                <h3>活跃许可证</h3>
                <p id="active-licenses">加载中...</p>
            </div>
            <div class="stat-card">
                <h3>今日验证</h3>
                <p id="today-verifies">加载中...</p>
            </div>
            <div class="stat-card">
                <h3>黑名单数量</h3>
                <p id="blacklisted-count">加载中...</p>
            </div>
        </div>

        <div class="license-list">
            <h2>许可证列表</h2>
            <table id="license-table">
                <thead>
                    <tr>
                        <th>ID</th>
                        <th>机器指纹</th>
                        <th>类型</th>
                        <th>状态</th>
                        <th>过期时间</th>
                        <th>验证次数</th>
                        <th>操作</th>
                    </tr>
                </thead>
                <tbody id="license-tbody">
                    <tr><td colspan="7">加载中...</td></tr>
                </tbody>
            </table>
        </div>
    </div>

    <script>
        // 加载统计信息
        function loadStats() {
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
                .catch(error => console.error('加载统计失败:', error));
        }

        // 加载许可证列表
        function loadLicenses() {
            fetch('/api/admin/licenses')
                .then(response => response.json())
                .then(data => {
                    if (data.status === 'success') {
                        const tbody = document.getElementById('license-tbody');
                        tbody.innerHTML = '';

                        data.licenses.forEach(license => {
                            const row = tbody.insertRow();
                            row.innerHTML = `
                                <td>${license.id}</td>
                                <td>${license.machine_fingerprint.substring(0, 16)}...</td>
                                <td>${license.license_type}</td>
                                <td>${license.status}</td>
                                <td>${new Date(license.expires_at).toLocaleDateString()}</td>
                                <td>${license.verify_count}</td>
                                <td>
                                    <button class="btn btn-warning" onclick="suspendLicense(${license.id})">暂停</button>
                                    <button class="btn btn-danger" onclick="blacklistLicense('${license.machine_fingerprint}')">拉黑</button>
                                </td>
                            `;
                        });
                    }
                })
                .catch(error => console.error('加载许可证失败:', error));
        }

        // 暂停许可证
        function suspendLicense(licenseId) {
            if (confirm('确定要暂停这个许可证吗？')) {
                fetch(`/api/admin/license/${licenseId}`, {
                    method: 'PUT',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ status: 'suspended' })
                })
                .then(response => response.json())
                .then(data => {
                    if (data.status === 'success') {
                        alert('许可证已暂停');
                        loadLicenses();
                    } else {
                        alert('操作失败: ' + data.message);
                    }
                });
            }
        }

        // 拉黑许可证
        function blacklistLicense(machineFingerprint) {
            const reason = prompt('请输入拉黑原因:');
            if (reason) {
                fetch('/api/admin/blacklist', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        machine_fingerprint: machineFingerprint,
                        reason: reason
                    })
                })
                .then(response => response.json())
                .then(data => {
                    if (data.status === 'success') {
                        alert('已添加到黑名单');
                        loadLicenses();
                        loadStats();
                    } else {
                        alert('操作失败: ' + data.message);
                    }
                });
            }
        }

        // 页面加载完成后执行
        document.addEventListener('DOMContentLoaded', function() {
            loadStats();
            loadLicenses();

            // 每30秒刷新一次
            setInterval(function() {
                loadStats();
                loadLicenses();
            }, 30000);
        });
    </script>
</body>
</html>
'''


if __name__ == '__main__':
    # 创建数据库表
    with app.app_context():
        db.create_all()

    # 启动服务器
    app.run(host='0.0.0.0', port=8080, debug=True)