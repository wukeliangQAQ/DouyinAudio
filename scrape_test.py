"""抖音博主内容抓取脚本 - Selenium 自动化方案"""
import json
import time
import sys
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager


def create_driver():
    """创建 Chrome driver，使用默认用户配置文件（保留登录态）"""
    options = Options()
    options.add_argument("--user-data-dir=C:\\Users\\root\\AppData\\Local\\Google\\Chrome\\User Data")
    options.add_argument("--profile-directory=Default")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)
    options.add_argument("--window-size=1280,900")
    options.add_argument("--disable-gpu")
    
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    return driver


def scrape_user_page(driver, sec_user_id, max_scroll=10):
    """滚动博主主页，提取视频数据"""
    url = f"https://www.douyin.com/user/{sec_user_id}"
    print(f"[INFO] 访问: {url}")
    driver.get(url)
    time.sleep(8)  # 等待 JS 渲染
    
    current_url = driver.current_url
    page_title = driver.title
    print(f"[INFO] 当前URL: {current_url}")
    print(f"[INFO] 页面标题: {page_title}")
    
    driver.save_screenshot("research/page_screenshot.png")
    print("[INFO] 截图: research/page_screenshot.png")
    
    # 检查页面内容
    page_text = driver.find_element(By.TAG_NAME, "body").text[:2000]
    print(f"[INFO] 页面可见文本(前2000字符):\n{page_text}")
    
    # 尝试多种选择器查找视频
    selectors = [
        '[data-e2e="user-post-item"]',
        '[data-e2e="user-post-list"] li',
        'div[class*="video"]',
        'div[class*="post"]',
        'ul[class*="list"] li',
    ]
    
    video_items = []
    for sel in selectors:
        try:
            items = driver.find_elements(By.CSS_SELECTOR, sel)
            print(f"[INFO] 选择器 '{sel}' -> {len(items)} 个元素")
            if items:
                video_items = items
                break
        except:
            pass
    
    # 提取视频标题/文案
    videos = []
    for item in video_items[:10]:
        try:
            text = item.text.strip()
            if text and len(text) > 5:
                videos.append({"text": text[:200]})
        except:
            pass
    
    return {
        "url": current_url,
        "title": page_title,
        "video_count_found": len(video_items),
        "sample_videos": videos[:5],
        "login_required": "login" in current_url.lower() or "passport" in current_url.lower()
    }


if __name__ == "__main__":
    sec_user_id = sys.argv[1] if len(sys.argv) > 1 else "xieyajun737588"
    driver = None
    try:
        driver = create_driver()
        result = scrape_user_page(driver, sec_user_id)
        print(f"\n=== 结果 ===")
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except Exception as e:
        print(f"[ERROR] {e}")
        import traceback
        traceback.print_exc()
    finally:
        if driver:
            driver.quit()
            print("[INFO] 浏览器已关闭")
