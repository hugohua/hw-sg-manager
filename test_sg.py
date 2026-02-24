import os
from dotenv import load_dotenv
from huaweicloudsdkcore.auth.credentials import BasicCredentials
from huaweicloudsdkvpc.v3.region.vpc_region import VpcRegion
from huaweicloudsdkvpc.v3 import VpcClient

# V3 Security Group Models
from huaweicloudsdkvpc.v3 import CreateSecurityGroupRequest, CreateSecurityGroupOption
from huaweicloudsdkvpc.v3 import UpdateSecurityGroupRequest, UpdateSecurityGroupOption
from huaweicloudsdkvpc.v3 import CreateSecurityGroupRuleRequest, CreateSecurityGroupRuleOption

def main():
    load_dotenv()
    ak = os.getenv("AK")
    sk = os.getenv("SK")
    
    if not ak or not sk:
        print("未在 .env 文件中找到 AK/SK")
        return

    # 初始化认证信息
    # 华为云v3某些接口可能需要 project_id，但在大多数支持全局 endpoint 的情况下
    # BasicCredentials 默认可能会尝试拉取或者只需要 region。
    # 我们可以先试着不传 project_id，让 SDK 自己处理。
    credentials = BasicCredentials(ak, sk, "0760edae1d80d2262ffd01afdc459868") # if project id is needed we'd have to find it. Let's start without it if possible, but actually we can just pass empty string if it's auto-retrieved, or use GlobalCredentials.
    # Wait, passing project_id as empty string could fail if strictly required. Let me just use BasicCredentials(ak, sk).
    credentials = BasicCredentials(ak, sk)

    region_id = "cn-south-1"
    print(f"初始化 VPC 客户端, 区域: {region_id}")
    client = VpcClient.new_builder() \
        .with_credentials(credentials) \
        .with_region(VpcRegion.value_of(region_id)) \
        .build()

    sg_id = None
    try:
        # --- 步骤 1: 创建安全组 ---
        print("\n--- 开始创建安全组 ---")
        request = CreateSecurityGroupRequest()
        sg_option = CreateSecurityGroupOption(
            name="test-auto-sg",
            description="Created by HuaweiCloud Python SDK"
        )
        request.body = {"security_group": sg_option}
        response = client.create_security_group(request)
        sg_id = response.security_group.id
        print(f"✅ 安全组创建成功! ID: {sg_id}, 名称: {response.security_group.name}")
        
        # --- 步骤 2: 修改安全组 ---
        print("\n--- 开始修改安全组 ---")
        update_request = UpdateSecurityGroupRequest(security_group_id=sg_id)
        update_option = UpdateSecurityGroupOption(
            name="test-auto-sg-renamed",
            description="Updated description via SDK"
        )
        update_request.body = {"security_group": update_option}
        update_response = client.update_security_group(update_request)
        print(f"✅ 安全组修改成功! 新名称: {update_response.security_group.name}, 新描述: {update_response.security_group.description}")

        # --- 步骤 3: 增加安全组规则 ---
        print("\n--- 开始添加安全组规则 ---")
        rule_request = CreateSecurityGroupRuleRequest()
        rule_option = CreateSecurityGroupRuleOption(
            security_group_id=sg_id,
            direction="ingress",
            ethertype="IPv4",
            protocol="tcp",
            multiport="80",
            action="allow",
            remote_ip_prefix="0.0.0.0/0",
            description="Allow HTTP"
        )
        rule_request.body = {"security_group_rule": rule_option}
        rule_response = client.create_security_group_rule(rule_request)
        print(f"✅ 安全组规则添加成功! 规则ID: {rule_response.security_group_rule.id}")

    except Exception as e:
        print(f"❌ 操作失败: {e}")

if __name__ == "__main__":
    main()
