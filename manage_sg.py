import os
import sys
import json
from dotenv import load_dotenv
from huaweicloudsdkcore.auth.credentials import BasicCredentials
from huaweicloudsdkvpc.v3.region.vpc_region import VpcRegion
from huaweicloudsdkvpc.v3 import VpcClient
from huaweicloudsdkvpc.v3 import CreateSecurityGroupRuleRequest, CreateSecurityGroupRuleOption
from huaweicloudsdkvpc.v3 import ListSecurityGroupRulesRequest

# 读取配置文件
def load_config():
    config_path = os.path.join(os.path.dirname(__file__), 'config.json')
    if not os.path.exists(config_path):
        print(f"❌ 找不到配置文件: {config_path}")
        sys.exit(1)
    with open(config_path, 'r', encoding='utf-8') as f:
        return json.load(f)

CONFIG = load_config()

# 默认安全组 ID (请将此 ID 替换为您绑定的 ECS 服务器的实际安全组 ID)
# 也可以通过 .env 文件中的 TARGET_SG_ID 获取
TARGET_SG_ID = os.getenv("TARGET_SG_ID", "")
REGION_ID = CONFIG.get("region_id", "cn-south-1")

# 要求放通的端口规则定义
REQUIRED_RULES = CONFIG.get("rules", [])

# (Rules loaded from config.json)

def init_client():
    load_dotenv()
    ak = os.getenv("AK")
    sk = os.getenv("SK")
    if not ak or not sk:
        print("未找到 AK/SK，请配置 .env 文件")
        sys.exit(1)
        
    global TARGET_SG_ID
    if not TARGET_SG_ID:
        TARGET_SG_ID = os.getenv("TARGET_SG_ID")
        if not TARGET_SG_ID:
             print("请在 .env 文件中设置 TARGET_SG_ID (目标安全组ID)")
             sys.exit(1)

    credentials = BasicCredentials(ak, sk)
    return VpcClient.new_builder() \
        .with_credentials(credentials) \
        .with_region(VpcRegion.value_of(REGION_ID)) \
        .build()

def create_rules_if_not_exist(client):
    """
    检查规则是否已存在，如果不存在则一次性创建。
    （暂不支持 API 直接 enable/disable，SDK v3 似乎通过添加/删除来控制，
      或者如果有原生的 enabled 属性我们尝试依赖它）
    """
    print(f"--- 正在检查/创建规则 (SG ID: {TARGET_SG_ID}) ---")
    
    # 1. 获取现有规则
    from huaweicloudsdkvpc.v3 import ShowSecurityGroupRequest
    try:
        request = ShowSecurityGroupRequest(security_group_id=TARGET_SG_ID)
        response = client.show_security_group(request)
        existing_rules = response.security_group.security_group_rules
    except Exception as e:
        print(f"❌ 获取原始安全组规则失败: {e}")
        return

    # 提取现有规则的描述列表以方便对比
    existing_descs = [r.description for r in existing_rules if r.description]

    # 2. 遍历我们需要的规则，看看是否需要创建
    for rule_def in REQUIRED_RULES:
        if rule_def["desc"] in existing_descs:
            print(f"✅ 规则已存在: {rule_def['desc']}, 跳过创建。")
            continue

        # 如果不存在，调用 API 创建
        try:
            print(f"➕ 正在创建规则: {rule_def['desc']} ({rule_def['protocol'].upper()} {rule_def['multiport']})")
            req = CreateSecurityGroupRuleRequest()
            # 默认允许 0.0.0.0/0
            opt = CreateSecurityGroupRuleOption(
                security_group_id=TARGET_SG_ID,
                direction="ingress",
                ethertype="IPv4",
                protocol=rule_def["protocol"],
                multiport=rule_def["multiport"],
                action="allow",
                remote_ip_prefix="0.0.0.0/0",
                description=rule_def["desc"]
            )
            req.body = {"security_group_rule": opt}
            client.create_security_group_rule(req)
            print(f"   创建成功!")
        except Exception as e:
            print(f"   ❌ 创建失败 {rule_def['desc']}: {e}")

def remove_rules(client):
    """关闭规则: 从安全组中删除我们管理的所有 RustDesk 和 EasyTier 规则"""
    print(f"--- 正在关闭/删除规则 (SG ID: {TARGET_SG_ID}) ---")
    # 1. 获取现有规则
    from huaweicloudsdkvpc.v3 import ShowSecurityGroupRequest
    try:
        request = ShowSecurityGroupRequest(security_group_id=TARGET_SG_ID)
        response = client.show_security_group(request)
        existing_rules = response.security_group.security_group_rules
    except Exception as e:
        print(f"❌ 获取原始安全组规则失败: {e}")
        return

    # 找出所有与我们预定义的描述匹配的规则的 ID
    rule_descs_to_manage = [r["desc"] for r in REQUIRED_RULES]
    rules_to_delete = [r for r in existing_rules if r.description in rule_descs_to_manage]

    if not rules_to_delete:
        print("✅ 当前安全组中没找到相关的 RustDesk/EasyTier 规则。")
        return

    # 华为云对安全组规则的修改通常是通过删减来实现状态切换（VPC中没有单纯的停用某条规则属性）
    from huaweicloudsdkvpc.v3 import DeleteSecurityGroupRuleRequest
    for r in rules_to_delete:
        try:
            print(f"➖ 正在删除/关闭规则: {r.description} (ID: {r.id})")
            del_req = DeleteSecurityGroupRuleRequest(security_group_rule_id=r.id)
            client.delete_security_group_rule(del_req)
        except Exception as e:
            print(f"   ❌ 删除失败: {e}")
    print("✅ 关闭完成。")

def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ["on", "off"]:
        print("用法: python manage_sg.py [on|off]")
        print("  on  : 开启 (一次性创建好所有所需规则)")
        print("  off : 关闭 (删除相关规则)")
        sys.exit(1)
        
    client = init_client()
    action = sys.argv[1]

    if action == "on":
        create_rules_if_not_exist(client)
    elif action == "off":
        remove_rules(client)

if __name__ == "__main__":
    main()
