import os
from flask import Flask, request, jsonify
from dotenv import load_dotenv

# 借用我们之前写好的 manage_sg 的核心逻辑
# 为此我们需要稍微改造 manage_sg.py 让其能够被 import 调用并返回结果
import manage_sg
import threading

load_dotenv()

app = Flask(__name__)

# 从配置文件获取设置，优先于环境变量 (如果在 env_file 里没配置的话)
API_TOKEN = os.getenv("API_TOKEN", manage_sg.CONFIG.get("api_token", "my-secret-token"))
# 从配置文件获取自动关闭的延迟时间（秒）
AUTO_OFF_DELAY = manage_sg.CONFIG.get("auto_off_delay_seconds", 3600)

# 用于存放定时器实例
auto_off_timer = None

def schedule_auto_off():
    global auto_off_timer
    
    # 如果已经有定时器在跑，取消它以重新计时
    if auto_off_timer is not None:
        auto_off_timer.cancel()
        
    def _turn_off_task():
        print(f"[{threading.current_thread().name}] 自动关闭安全组规则已触发({AUTO_OFF_DELAY}秒后)...")
        try:
            client = manage_sg.init_client()
            manage_sg.remove_rules(client)
            print("✅ 自动关闭成功。")
        except Exception as e:
            print(f"❌ 自动关闭失败: {str(e)}")

    auto_off_timer = threading.Timer(AUTO_OFF_DELAY, _turn_off_task)
    auto_off_timer.start()
    print(f"已启动自动关闭定时器：将在 {AUTO_OFF_DELAY} 秒后执行关闭操作。")

def require_auth(f):
    def decorated(*args, **kwargs):
        # 期待从 HTTP Header 中传入 Authorization: Bearer <TOKEN>
        # 或者简单的 Header  X-API-Token: <TOKEN>
        token = request.headers.get("X-API-Token")
        if not token or token != API_TOKEN:
            return jsonify({"status": "error", "message": "Unauthorized"}), 401
        return f(*args, **kwargs)
    decorated.__name__ = f.__name__
    return decorated

@app.route('/api/sg/status', methods=['GET'])
@require_auth
def get_status():
    try:
        client = manage_sg.init_client()
        # 利用 manage_sg 的变量获取当前规则
        from huaweicloudsdkvpc.v3 import ShowSecurityGroupRequest
        req = ShowSecurityGroupRequest(security_group_id=manage_sg.TARGET_SG_ID)
        resp = client.show_security_group(req)
        existing_rules = resp.security_group.security_group_rules
        
        # 判断相关规则是否存在
        rule_descs_to_manage = [r["desc"] for r in manage_sg.REQUIRED_RULES]
        found_rules = [r.description for r in existing_rules if r.description in rule_descs_to_manage]
        
        is_active = len(found_rules) > 0
        return jsonify({
            "status": "success", 
            "data": {
                "is_active": is_active,
                "active_rules_count": len(found_rules),
                "target_sg_id": manage_sg.TARGET_SG_ID
            }
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/sg/on', methods=['POST'])
@require_auth
def turn_on():
    try:
        client = manage_sg.init_client()
        manage_sg.create_rules_if_not_exist(client)
        # 安排 1 小时后的自动关闭
        schedule_auto_off()
        return jsonify({
            "status": "success", 
            "message": f"Security Group rules enabled. Auto-disable scheduled in {AUTO_OFF_DELAY} seconds."
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/sg/off', methods=['POST'])
@require_auth
def turn_off():
    global auto_off_timer
    try:
        # 手动关闭的话，取消已经跑着的定时器
        if auto_off_timer is not None:
            auto_off_timer.cancel()
            auto_off_timer = None
            
        client = manage_sg.init_client()
        manage_sg.remove_rules(client)
        return jsonify({"status": "success", "message": "Security Group rules disabled."})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

if __name__ == '__main__':
    # Flask 默认跑在 30032 端口
    app.run(host='0.0.0.0', port=30032)
