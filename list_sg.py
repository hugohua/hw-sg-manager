import os
from dotenv import load_dotenv
from huaweicloudsdkcore.auth.credentials import BasicCredentials
from huaweicloudsdkvpc.v3.region.vpc_region import VpcRegion
from huaweicloudsdkvpc.v3 import VpcClient
from huaweicloudsdkvpc.v3 import ListSecurityGroupsRequest

def main():
    load_dotenv()
    ak = os.getenv("AK")
    sk = os.getenv("SK")
    
    if not ak or not sk:
        print("未在 .env 文件中找到 AK/SK")
        return

    credentials = BasicCredentials(ak, sk)

    # 用户指定了华南-广州区域
    region_id = "cn-south-1"  
    print(f"初始化 VPC 客户端, 区域: {region_id}")
    client = VpcClient.new_builder() \
        .with_credentials(credentials) \
        .with_region(VpcRegion.value_of(region_id)) \
        .build()

    try:
        print(f"\n--- 获取 {region_id} 的安全组列表 ---")
        request = ListSecurityGroupsRequest()
        response = client.list_security_groups(request)
        sgs = response.security_groups
        print(f"共找到 {len(sgs)} 个安全组:")
        for sg in sgs:
            print(f"- [ID: {sg.id}] 名称: {sg.name}, 描述: {sg.description}")

    except Exception as e:
        print(f"❌ 获取列表失败: {e}")

if __name__ == "__main__":
    main()
