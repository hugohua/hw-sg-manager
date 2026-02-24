import os
import sys
import time
import requests
import subprocess
from dotenv import load_dotenv

load_dotenv()

BASE_URL = "http://localhost:30032"
TOKEN = os.getenv("API_TOKEN", "my-secret-token")
HEADERS = {"X-API-Token": TOKEN}

def test_status():
    print("-> 检查初始状态 (/api/sg/status)...")
    r = requests.get(f"{BASE_URL}/api/sg/status", headers=HEADERS)
    print(f"Status Code: {r.status_code}")
    print(f"Response: {r.json()}")
    return r.json()

def test_turn_on():
    print("-> 执行开启 (/api/sg/on)...")
    r = requests.post(f"{BASE_URL}/api/sg/on", headers=HEADERS)
    print(f"Status Code: {r.status_code}")
    print(f"Response: {r.json()}")

def test_turn_off():
    print("-> 执行手动关闭 (/api/sg/off)...")
    r = requests.post(f"{BASE_URL}/api/sg/off", headers=HEADERS)
    print(f"Status Code: {r.status_code}")
    print(f"Response: {r.json()}")

def main():
    print("====== 开始集成测试 (API) ======")
    status_data = test_status()
    
    # 初始化环境为关闭状态
    if status_data.get("data", {}).get("is_active"):
        print("\n当前状态为开启，正在清空规则进行纯净环境测试...")
        test_turn_off()
        time.sleep(2)
        
    print("\n--- 测试开启功能 ---")
    test_turn_on()
    time.sleep(2) # 等待云服务实际生效
    
    print("\n--- 验证是否成功开启 ---")
    status_data = test_status()
    assert status_data["data"]["is_active"] == True, "预期开启但实际未能开启"
    
    print("\n--- 测试自动关闭 (等待 8 秒钟) ---")
    # 由于我们在启动进程时设置了 AUTO_OFF_DELAY=5，这里等待 8 秒确保定时器已触发完毕
    # 这里用倒计时显示
    for i in range(8, 0, -1):
        sys.stdout.write(f"\r等待中...剩余 {i} 秒")
        sys.stdout.flush()
        time.sleep(1)
    print("")

    print("\n--- 验证定时器是否已自动关闭规则 ---")
    status_data = test_status()
    assert status_data["data"]["is_active"] == False, "预期已自动关闭，但目前规则依然存在!"

    print("\n✅ 所有 API 集成测试通过！自动关闭逻辑正常工作。")

if __name__ == "__main__":
    # 等待 Flask 服务启动
    time.sleep(3)
    main()
