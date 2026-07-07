"""抖音博主视频数据抓取 - CDP 网络拦截方案

利用 Selenium + Chrome DevTools Protocol 拦截真实的浏览器 API 响应，
完全绕过 API 签名问题。使用用户已有的 Chrome 登录态。
"""
import json
import time
import sys
import os
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager


def create_driver(port=9222):
    """创建带 CDP 的 Chrome driver"""
    options = Options()
    options.add_argument(f"--remote-debugging-port={port}")
    # 使用用户默认配置文件
    options.add_argument("--user-data-dir=C:\\Users\\root\\AppData\\Local\\Google\\Chrome\\User Data")
    options.add_argument("--profile-directory=Default")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)
    options.add_argument("--window-size=1280,900")
    
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    return driver


def enable_network_capture(driver):
    """通过 CDP 启用网络请求拦截"""
    driver.execute_cdp_cmd("Network.enable", {})
    captured = []
    
    def capture_response(response):
        try:
            url = response.get("response", {}).get("url", "")
            if "user/profile/other" in url or "aweme/v1/web" in url:
                request_id = response.get("requestId", "")
                try:
                    body = driver.execute_cdp_cmd("Network.getResponseBody", {"requestId": request_id})
                    captured.append({
                        "url": url,
                        "body": body.get("body", "")[:5000]
                    })
                    print(f"[CDP] 捕获 API 响应: {url[:80]}... ({len(body.get('body', ''))} bytes)")
                except:
                    captured.append({
                        "url": url,
                        "body": "无法获取 body"
                    })
        except Exception as e:
            pass
    
    driver.execute_cdp_cmd("Network.responseReceived", {})
    # 设置回调
    driver.request_interceptor = capture_response
    return captured


def scrape_user_data(sec_user_id):
    """通过真实浏览器访问博主页面并提取数据"""
    driver = None
    try:
        driver = create_driver()
        
        # 先访问抖音首页确保登录态有效
        print("[INFO] 访问抖音首页...")
        driver.get("https://www.douyin.com")
        time.sleep(5)
        
        # 保存截图
        driver.save_screenshot("research/home_screenshot.png")
        print("[INFO] 首页截图: research/home_screenshot.png")
        
        # 访问博主页面
        url = f"https://www.douyin.com/user/{sec_user_id}"
        print(f"[INFO] 访问博主页: {url}")
        driver.get(url)
        time.sleep(8)
        
        driver.save_screenshot("research/user_screenshot.png")
        print("[INFO] 博主页截图: research/user_screenshot.png")
        
        # 检查当前 URL 和页面标题
        print(f"[INFO] 当前URL: {driver.current_url}")
        print(f"[INFO] 页面标题: {driver.title[:200]}")
        
        # 尝试滚动加载更多内容
        for i in range(5):
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(2)
            print(f"[INFO] 滚动 {i+1}/5")
        
        # 提取页面文本
        body_text = driver.find_element(By.TAG_NAME, "body").text
        print(f"\n[INFO] 页面可见文本 (前3000字符):")
        print(body_text[:3000])
        
        # 保存完整 HTML 用于分析
        html_source = driver.page_source
        html_path = "research/user_page.html"
        os.makedirs("research", exist_ok=True)
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(html_source)
        print(f"\n[INFO] 完整 HTML 已保存: {html_path}")
        
        # 提取可能的视频链接
        from selenium.webdriver.common.by import By
        links = driver.find_elements(By.TAG_NAME, "a")
        video_links = [l.get_attribute("href") for l in links if l.get_attribute("href") and "video" in l.get_attribute("href")]
        print(f"\n[INFO] 找到 {len(video_links)} 个视频链接:")
        for vl in video_links[:10]:
            print(f"  - {vl}")
        
        return {
            "status": "ok",
            "url": driver.current_url,
            "title": driver.title,
            "video_links_count": len(video_links),
            "video_links": video_links[:10]
        }
        
    except Exception as e:
        print(f"[ERROR] {e}")
        import traceback
        traceback.print_exc()
        return {"status": "error", "error": str(e)}
    finally:
        if driver:
            print("\n[INFO] 5 秒后关闭浏览器...")
            time.sleep(5)
            driver.quit()


if __name__ == "__main__":
    sec_user_id = sys.argv[1] if len(sys.argv) > 1 else "xieyajun737588"
    result = scrape_user_data(sec_user_id)
    print(f"\n=== 最终结果 ===")
    print(json.dumps(result, ensure_ascii=False, indent=2))
