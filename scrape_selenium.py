"""用 Selenium + Chrome 登录态直接提取博主页面数据"""
import json, time, sys, os, re
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

SEC_USER_ID = "MS4wLjABAAAA1evhptMgOfYyjNNcE2frmJs-c3ThwflFdCwLFukfHIg"
USER_URL = f"https://www.douyin.com/user/{SEC_USER_ID}"

def create_driver():
    options = Options()
    options.add_argument("--user-data-dir=C:\\Users\\root\\AppData\\Local\\Google\\Chrome\\User Data")
    options.add_argument("--profile-directory=Default")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)
    options.add_argument("--window-size=1280,900")
    options.add_argument("--no-first-run")
    options.add_argument("--no-default-browser-check")
    
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    return driver

def main():
    driver = None
    try:
        driver = create_driver()
        print("[INFO] Chrome 已启动")
        
        # 先访问抖音首页
        driver.get("https://www.douyin.com")
        print("[INFO] 等待首页加载...")
        time.sleep(6)
        
        # 检查登录状态
        page_text = driver.find_element(By.TAG_NAME, "body").text
        is_logged_in = "登录" not in page_text[:500] and "login" not in driver.current_url.lower()
        print(f"[INFO] 登录状态: {'已登录' if is_logged_in else '需登录'}")

        # 访问博主页面
        print(f"[INFO] 访问: {USER_URL}")
        driver.get(USER_URL)
        time.sleep(8)
        
        # 滚动加载视频
        for i in range(8):
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(2)
        
        # 截图
        os.makedirs("research", exist_ok=True)
        driver.save_screenshot("research/user_page.png")
        print("[INFO] 截图: research/user_page.png")
        
        # 提取页面文本
        body = driver.find_element(By.TAG_NAME, "body").text
        print(f"\n[INFO] 页面可见文本 (前2000字):\n{body[:2000]}")
        
        # 尝试提取视频信息
        # 抖音使用 data-e2e 属性
        items = driver.find_elements(By.CSS_SELECTOR, '[data-e2e="user-post-item"]')
        if not items:
            items = driver.find_elements(By.CSS_SELECTOR, 'div[class*="video"], div[class*="post"], li[class*="item"]')
        
        videos = []
        for item in items[:20]:
            try:
                text = item.text.strip()
                if text and len(text) > 10:
                    # 尝试找链接
                    links = item.find_elements(By.TAG_NAME, "a")
                    hrefs = [l.get_attribute("href") for l in links if l.get_attribute("href")]
                    videos.append({"text": text[:300], "links": hrefs[:3]})
            except:
                pass
        
        print(f"\n[INFO] 找到 {len(videos)} 条视频数据")
        for v in videos[:5]:
            print(f"  - {v['text'][:100]}...")
            for l in v['links']:
                print(f"    链接: {l}")
        
        # 尝试从 window.__INITIAL_STATE__ 提取数据
        try:
            init_state = driver.execute_script("return window.__INITIAL_STATE__ || {};")
            if init_state:
                print(f"\n[INFO] 找到 __INITIAL_STATE__ (keys: {list(init_state.keys())[:10]})")
                # 保存到文件
                with open("research/initial_state.json", "w", encoding="utf-8") as f:
                    json.dump(init_state, f, ensure_ascii=False, indent=2)
                print("[INFO] 已保存: research/initial_state.json")
        except Exception as e:
            print(f"[INFO] __INITIAL_STATE__ 未找到: {e}")
        
        # 尝试从 SSRed 数据提取
        try:
            scripts = driver.find_elements(By.TAG_NAME, "script")
            for script in scripts:
                inner = script.get_attribute("innerHTML") or ""
                if "self.__next_f" in inner or "RENDER_DATA" in inner or '"aweme_list"' in inner:
                    print(f"[INFO] 找到 SSR 数据脚本 ({len(inner)} chars)")
                    with open("research/ssr_data.txt", "w", encoding="utf-8") as f:
                        f.write(inner)
                    print("[INFO] 已保存: research/ssr_data.txt")
                    break
        except Exception as e:
            print(f"[INFO] SSR 数据查找出错: {e}")
        
        # 打印页面 URL 确认
        print(f"\n[INFO] 最终 URL: {driver.current_url}")
        print(f"[INFO] 页面标题: {driver.title[:200]}")
        
        return {"status": "ok", "videos_found": len(videos)}
        
    except Exception as e:
        print(f"[ERROR] {e}")
        import traceback; traceback.print_exc()
        return {"status": "error", "error": str(e)}
    finally:
        if driver:
            time.sleep(3)
            driver.quit()
            print("[INFO] 浏览器已关闭")

if __name__ == "__main__":
    result = main()
    print(f"\n=== 结果 ===\n{json.dumps(result, ensure_ascii=False)}")
