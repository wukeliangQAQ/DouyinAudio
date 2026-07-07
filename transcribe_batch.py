"""批量转录 - 后台运行，断点续跑"""
import json, time, os
from pathlib import Path
from faster_whisper import WhisperModel

AUDIO_DIR = Path("downloads/audio")
OUT_DIR = Path("downloads/transcripts")
JSON_PATH = "research/langjiuxin_audio.json"
os.makedirs(OUT_DIR, exist_ok=True)

with open(JSON_PATH, encoding="utf-8") as f:
    videos = json.load(f)

has_mp3 = 0
todo = []
for v in videos:
    mp3 = AUDIO_DIR / (v["id"] + ".mp3")
    txt = OUT_DIR / (v["id"] + ".txt")
    if mp3.exists():
        has_mp3 += 1
        if not txt.exists():
            todo.append(v)

print("总 {} | 有MP3 {} | 待转录 {}".format(len(videos), has_mp3, len(todo)))
print("预估: {} x ~3min = {}h".format(len(todo), round(len(todo) * 3 / 60, 1)))
print("开始转录...\n")

model = WhisperModel("tiny", device="cpu", compute_type="int8")
start_all = time.time()

for i, v in enumerate(todo):
    vid = v["id"]
    mp3 = AUDIO_DIR / (vid + ".mp3")
    txt = OUT_DIR / (vid + ".txt")

    try:
        t0 = time.time()
        segs, info = model.transcribe(str(mp3), language="zh", beam_size=5, vad_filter=True)
        text = " ".join(s.text for s in segs)
        elapsed = time.time() - t0
        txt.write_text(v.get("title", "") + "\n" + "=" * 50 + "\n" + text, encoding="utf-8")

        eta = (len(todo) - i - 1) * (time.time() - start_all) / max(i + 1, 1)
        print("[{}/{}] {}s | {}字 | 剩{}min | {}".format(
            i + 1, len(todo), int(elapsed), len(text),
            int(eta / 60), v.get("title", "")[:40]))
    except Exception as e:
        print("[{}/{}] FAIL {}: {}".format(i + 1, len(todo), vid, str(e)[:60]))

total = time.time() - start_all
done = 0
for v in videos:
    if (OUT_DIR / (v["id"] + ".txt")).exists():
        done += 1

# 写完成标记
Path("downloads/transcripts/_COMPLETED.txt").write_text(
    "transcription done: {} files in {}min".format(done, int(total / 60)))

print("\nDone: {} files in {}min | {}".format(done, int(total / 60), OUT_DIR))
