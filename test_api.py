"""直接用 requests 调用抖音 API，完全模拟浏览器请求"""
import requests
import json
import time
import sys
import os

COOKIE_FILE = "research/cookie.txt"

if not os.path.exists(COOKIE_FILE):
    print("请先将 Cookie 保存到 research/cookie.txt")
    sys.exit(1)

COOKIE = open(COOKIE_FILE, "r", encoding="utf-8").read().strip()

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Referer": "https://www.douyin.com/",
    "sec-ch-ua": '"Chromium";v="130", "Google Chrome";v="130", "Not?A_Brand";v="99"',
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": '"Windows"',
}

def test_api():
    sec_user_id = "xieyajun737588"
    
    # 测试端点
    tests = [
        {
            "name": "用户信息 API",
            "url": f"https://www.douyin.com/aweme/v1/web/user/profile/other/?sec_user_id={sec_user_id}&publish_video_strategy_type=2",
        },
        {
            "name": "作品列表 API",
            "url": f"https://www.douyin.com/aweme/v1/web/aweme/post/?sec_user_id={sec_user_id}&count=5&max_cursor=0&publish_video_strategy_type=2",
        },
        {
            "name": "iesdouyin 用户信息",
            "url": f"https://www.iesdouyin.com/web/api/v2/user/info/?sec_uid={sec_user_id}",
        },
    ]
    
    for t in tests:
        print(f"\n{'='*60}")
        print(f"[TEST] {t['name']}")
        print(f"URL: {t['url'][:100]}...")
        try:
            resp = requests.get(t["url"], headers={**HEADERS, "Cookie": COOKIE}, timeout=15)
            print(f"状态码: {resp.status_code}, 长度: {len(resp.text)} bytes")
            if resp.text.strip():
                try:
                    data = resp.json()
                    s = json.dumps(data, ensure_ascii=False)[:1500]
                    print(f"JSON 响应: {s}")
                except:
                    print(f"文本响应 (前500): {resp.text[:500]}")
            else:
                print("❌ 响应为空 — 反爬拦截")
        except Exception as e:
            print(f"❌ 请求失败: {e}")
        time.sleep(2)

if __name__ == "__main__":
    test_api()
