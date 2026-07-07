"""
批量下载 MP3 → Whisper 转录 → 输出文本合集
特性：断点续跑、进度追踪、错误重试
"""
import json
import os
import sys
import time
import requests
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from faster_whisper import WhisperModel

# === 配置 ===
INPUT_JSON = "research/langjiuxin_audio.json"
DOWNLOAD_DIR = "downloads/audio"
OUTPUT_DIR = "downloads/transcripts"
FINAL_OUTPUT = "output/langjiuxin_all.txt"
MAX_PARALLEL_DOWNLOADS = 4
HEADERS = {
    "Referer": "https://www.douyin.com/",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}

os.makedirs(DOWNLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs("output", exist_ok=True)


def load_videos():
    with open(INPUT_JSON, "r", encoding="utf-8") as f:
        return json.load(f)


def download_one(video):
    """下载单个 MP3，跳过已存在的"""
    vid = video["id"]
    url = video["mp3"]
    path = Path(DOWNLOAD_DIR) / f"{vid}.mp3"

    if path.exists() and path.stat().st_size > 1000:
        return {"id": vid, "status": "skip", "size": path.stat().st_size}

    for attempt in range(3):
        try:
            resp = requests.get(url, headers=HEADERS, timeout=60, stream=True)
            if resp.status_code == 200:
                with open(path, "wb") as f:
                    for chunk in resp.iter_content(65536):
                        f.write(chunk)
                size = path.stat().st_size
                return {"id": vid, "status": "ok", "size": size}
            else:
                time.sleep(2)
        except Exception as e:
            if attempt == 2:
                return {"id": vid, "status": "fail", "error": str(e)}
            time.sleep(3)
    return {"id": vid, "status": "fail", "error": "max retries"}


def download_all(videos):
    """并行下载所有 MP3"""
    to_download = []
    for v in videos:
        path = Path(DOWNLOAD_DIR) / f"{v['id']}.mp3"
        if not path.exists() or path.stat().st_size < 1000:
            to_download.append(v)

    if not to_download:
        print(f"所有 {len(videos)} 个文件已下载")
        return

    print(f"需下载: {len(to_download)}/{len(videos)} 个")
    success = 0
    total_size = 0

    with ThreadPoolExecutor(max_workers=MAX_PARALLEL_DOWNLOADS) as pool:
        futures = {pool.submit(download_one, v): v for v in to_download}
        for i, f in enumerate(as_completed(futures)):
            r = f.result()
            if r["status"] in ("ok", "skip"):
                success += 1
                total_size += r["size"]
            else:
                print(f"  ❌ {r['id']}: {r.get('error', 'unknown')}")

            if (i + 1) % 10 == 0:
                print(f"  进度: {i+1}/{len(to_download)}")

    print(f"下载完成: {success}/{len(to_download)} ({total_size / 1024 / 1024:.0f} MB)")


def transcribe_all(videos):
    """逐条转录，跳过已有转录的"""
    # 加载模型（复用）
    print("加载 Whisper small 模型...")
    model = WhisperModel("small", device="cpu", compute_type="int8")

    to_transcribe = []
    for v in videos:
        out_path = Path(OUTPUT_DIR) / f"{v['id']}.txt"
        if not out_path.exists():
            to_transcribe.append(v)

    if not to_transcribe:
        print(f"全部 {len(videos)} 条已转录")
        return

    print(f"需转录: {len(to_transcribe)}/{len(videos)} 条")
    total_start = time.time()

    for i, v in enumerate(to_transcribe):
        vid = v["id"]
        mp3 = Path(DOWNLOAD_DIR) / f"{vid}.mp3"
        out = Path(OUTPUT_DIR) / f"{vid}.txt"

        if not mp3.exists() or mp3.stat().st_size < 1000:
            print(f"  [{i+1}/{len(to_transcribe)}] ❌ {vid}: 音频文件缺失")
            continue

        title = v.get("title", "")[:60]
        print(f"  [{i+1}/{len(to_transcribe)}] 🔄 {vid}: {title}")

        try:
            t0 = time.time()
            segments, info = model.transcribe(
                str(mp3), language="zh", beam_size=5, vad_filter=True
            )
            text = " ".join(seg.text for seg in segments)
            elapsed = time.time() - t0

            # 保存单个转录
            with open(out, "w", encoding="utf-8") as f:
                f.write(f"视频ID: {vid}\n")
                f.write(f"标题: {v.get('title', '')}\n")
                f.write(f"时长: {info.duration:.0f}s | 转录耗时: {elapsed:.0f}s\n")
                f.write(f"{'='*60}\n\n")
                f.write(text)

            chars = len(text)
            print(f"     ✅ {chars}字 | {elapsed:.0f}s | {info.duration:.0f}s音频")
        except Exception as e:
            print(f"     ❌ 错误: {e}")

    total_elapsed = time.time() - total_start
    print(f"\n转录完成！总耗时: {total_elapsed / 60:.0f} 分钟")


def compile_output(videos):
    """将所有转录合并为最终文本合集"""
    print("生成最终文本合集...")
    lines = []
    lines.append("朗九心 — 抖音故事合集")
    lines.append(f"共 {len(videos)} 条视频")
    lines.append(f"生成时间: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append("=" * 70)
    lines.append("")

    count = 0
    for v in videos:
        txt_path = Path(OUTPUT_DIR) / f"{v['id']}.txt"
        if txt_path.exists():
            content = txt_path.read_text(encoding="utf-8")
            lines.append(content)
            lines.append("\n" + "=" * 70 + "\n")
            count += 1

    with open(FINAL_OUTPUT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print(f"已合并 {count}/{len(videos)} 条 → {FINAL_OUTPUT}")
    print(f"文件大小: {Path(FINAL_OUTPUT).stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    print("=" * 60)
    print("朗九心 MP3 下载 → Whisper 转录流水线")
    print("=" * 60)

    videos = load_videos()
    print(f"加载: {len(videos)} 条")

    # Step 1: 下载
    print("\n📥 Step 1: 下载 MP3")
    download_all(videos)

    # 检查下载结果
    downloaded = sum(
        1 for v in videos
        if Path(DOWNLOAD_DIR, f"{v['id']}.mp3").exists()
        and Path(DOWNLOAD_DIR, f"{v['id']}.mp3").stat().st_size > 1000
    )
    print(f"\n已下载: {downloaded}/{len(videos)} 个文件")

    # Step 2: 转录
    if downloaded > 0:
        print("\n🎙️ Step 2: Whisper 转录")
        transcribe_all(videos)

    # Step 3: 合并
    transcribed = sum(
        1 for v in videos if Path(OUTPUT_DIR, f"{v['id']}.txt").exists()
    )
    if transcribed > 0:
        print("\n📄 Step 3: 合并文本")
        compile_output(videos)

    print("\n✅ 完成")
