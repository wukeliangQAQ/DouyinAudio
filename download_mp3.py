"""仅下载 MP3 - 可中断续跑"""
import json, os, time, requests
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

INPUT = "research/langjiuxin_audio.json"
DIR = "downloads/audio"
HEADERS = {
    "Referer": "https://www.douyin.com/",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}
os.makedirs(DIR, exist_ok=True)

with open(INPUT, encoding="utf-8") as f:
    videos = json.load(f)

to_dl = [v for v in videos if not Path(DIR, f"{v['id']}.mp3").exists()
         or Path(DIR, f"{v['id']}.mp3").stat().st_size < 1000]

print(f"总 {len(videos)} 条 | 需下载 {len(to_dl)} 条 | 已跳过 {len(videos)-len(to_dl)} 条")

def dl(v):
    path = Path(DIR, f"{v['id']}.mp3")
    for attempt in range(3):
        try:
            r = requests.get(v['mp3'], headers=HEADERS, timeout=60)
            if r.status_code == 200:
                path.write_bytes(r.content)
                return True
            time.sleep(2)
        except:
            time.sleep(3)
    return False

ok = 0; fail = 0
with ThreadPoolExecutor(4) as pool:
    futures = {pool.submit(dl, v): v for v in to_dl}
    for i, f in enumerate(as_completed(futures)):
        if f.result(): ok += 1
        else: fail += 1; print(f"  ❌ {futures[f]['id']}")
        if (i+1) % 20 == 0:
            print(f"  进度 {i+1}/{len(to_dl)} (✅{ok} ❌{fail})")

print(f"\n完成: ✅{ok} ❌{fail} | 文件数: {len(list(Path(DIR).glob('*.mp3')))}")
