"""多进程并行转录 - 4 workers"""
import json, time, os
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor, as_completed

AUDIO_DIR = Path("downloads/audio")
OUT_DIR = Path("downloads/transcripts")
JSON_PATH = "research/langjiuxin_audio.json"
WORKERS = 4  # 并行进程数

os.makedirs(OUT_DIR, exist_ok=True)

with open(JSON_PATH, encoding="utf-8") as f:
    videos = json.load(f)

# 收集待转录任务
tasks = []
for v in videos:
    mp3 = AUDIO_DIR / (v["id"] + ".mp3")
    txt = OUT_DIR / (v["id"] + ".txt")
    if mp3.exists() and not txt.exists():
        tasks.append({"id": v["id"], "title": v.get("title", ""), "mp3": str(mp3), "txt": str(txt)})

print("总 {} | 已转录 {} | 待转录 {}".format(
    len(videos),
    sum(1 for v in videos if (OUT_DIR / (v["id"] + ".txt")).exists()),
    len(tasks)))
print("并行: {} workers | 预估: {} min\n".format(WORKERS, round(len(tasks) * 3 / WORKERS / 60, 1)))


def transcribe_one(task):
    """单个转录任务（在子进程中运行）"""
    from faster_whisper import WhisperModel
    tid, ttl, mp3_path, txt_path = task["id"], task["title"], task["mp3"], task["txt"]
    try:
        model = WhisperModel("tiny", device="cpu", compute_type="int8")
        t0 = time.time()
        segs, info = model.transcribe(mp3_path, language="zh", beam_size=5, vad_filter=True)
        text = " ".join(s.text for s in segs)
        elapsed = time.time() - t0
        Path(txt_path).write_text(ttl + "\n" + "=" * 50 + "\n" + text, encoding="utf-8")
        return {"ok": True, "id": tid, "chars": len(text), "sec": elapsed}
    except Exception as e:
        return {"ok": False, "id": tid, "err": str(e)[:80]}


if __name__ == "__main__":
    ok = 0
    fail = 0
    start = time.time()

    with ProcessPoolExecutor(max_workers=WORKERS) as pool:
        futures = {pool.submit(transcribe_one, t): t for t in tasks}
        for i, f in enumerate(as_completed(futures)):
            r = f.result()
            if r["ok"]:
                ok += 1
                eta = (len(tasks) - ok) * (time.time() - start) / ok
                print("[{}/{}] {}s {}字 | 剩{}min | {}".format(
                    ok, len(tasks), int(r["sec"]), r["chars"],
                    int(eta / 60), futures[f]["title"][:40]))
            else:
                fail += 1
                print("[FAIL] {} {}".format(r["id"], r["err"]))

    total = time.time() - start
    Path("downloads/transcripts/_COMPLETED.txt").write_text(
        "done: {} ok, {} fail, {}min".format(ok, fail, int(total / 60)))
    print("\nDone: {} ok {} fail in {}min".format(ok, fail, int(total / 60)))
