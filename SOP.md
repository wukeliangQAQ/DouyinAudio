# 抖音博主内容自动化抓取 → 转录 全流程 SOP

> **版本 v2**（2026-07-07 更新）  
> 案例：博主「朗九心」→ 256 条 → 80 万字  
> Chrome 扩展已通用化：**支持任意博主，自动识别 + 手动切换 + 白名单**  
> 项目路径：`C:\Users\root\.kun\default_workspace`

---

## 零、Chrome 扩展使用（最快上手）

### 安装
1. `chrome://extensions/` → 开启开发者模式
2. 「加载已解压的扩展程序」→ 选 `extension/` 目录

### 日常使用
| 操作 | 说明 |
|------|------|
| 打开博主主页 | 自动锁定该博主，浮窗显示目标 |
| 浏览视频列表 | 自动捕获 MP3 URL，右上角闪现 ✅ |
| ⏸ 暂停 | 点浮窗标题栏左键暂停捕获 |
| 🔄 自动 | 重新检测当前页面博主 |
| ⭐ 收藏 | 将当前博主加入白名单，一键切换 |
| ⬇ JSON | 下载完整 MP3 列表 |
| 📋 复制 | 复制 JSON 到剪贴板 |

**切换博主**：浮窗输入框粘贴 `secUid` → 点「设置」→ 或从白名单标签点击

**不限制博主**：输入框留空 → 点「全部」→ 捕获所有浏览的视频（后续 JSON 手动过滤）

---

## 一、遇到的困难与解决方案

### 难点 1：抖音 API 签名封锁 ⚠️ 核心障碍

**现象**：所有自动化方案（f2 / yt-dlp / Python requests）调用抖音 API 均返回 `HTTP 200` 空 body。

**根因**：抖音 Web API 要求每个请求附带 `a_bogus` 签名参数，该签名由客户端 JS 动态生成，依赖浏览器环境的 WebAssembly 模块和加密上下文。

**尝试过的失败方案**：

| 方案 | 失败原因 |
|------|----------|
| `f2 dy -M post -u URL -k COOKIE` | f2 内置 `a_bogus` 生成器已过时（v0.0.1.7, 2024-12） |
| `yt-dlp --cookies` + Netscape cookie | `document.cookie` 不含 HttpOnly 鉴权关键字段 |
| `requests.get(API_URL, headers={Cookie})` | 同上，API 返回空 |
| `Selenium + Chrome user-data-dir` | DevToolsActivePort 冲突，Chrome 进程锁 |
| `fetch(/aweme/v1/web/aweme/detail/)` 浏览器内 | 同样需要 `a_bogus`，浏览器内 fetch 不生成签名 |

**解决方案**：绕过 API，直接从 SSR 页面提取数据。

抖音视频页的 SSR HTML 中包含一个 `<script id="RENDER_DATA">` 标签，内含完整的视频元数据（JSON），包括 `music.playUrl.urlList` 纯 MP3 CDN 地址。CDN 地址**不需要任何签名**。

---

### 难点 2：SPA 内 RENDER_DATA 不更新

**现象**：用户点击视频列表中的不同视频时，页面 URL 改变（`?modal_id=XXX`），但 `<script#RENDER_DATA>` 内容不变，仍是初始 SSR 数据。

**根因**：抖音是 SPA（React/Vue），导航不触发完整页面刷新。RENDER_DATA 只在服务器端渲染时注入，客户端路由切换不会更新它。

**解决方案**：三重策略

1. **fetch/XHR 拦截**：在 MAIN 世界中包装 `window.fetch` 和 `XMLHttpRequest`，拦截所有 `/aweme/` API 响应，从 JSON body 中提取 `music.play_url.url_list[0]`
2. **iframe SSR 加载**：检测 `modal_id` URL 参数变化 → 创建隐藏 `<iframe>` 加载视频页 → 等待 RENDER_DATA 出现 → 提取 MP3 URL
3. **轮询 + hash 检测**：每 1.5 秒检查 RENDER_DATA 内容哈希，发现变化则提取

最终可行的策略：**fetch/XHR 拦截 + iframe 回退**。

---

### 难点 3：非目标博主视频混入

**现象**：浏览器侧边栏/推荐流中的视频也会被扩展捕获，导致 JSON 中混入大量无关内容（足球、电影解说等）。

**根因**：扩展的 fetch/XHR 拦截会捕获所有抖音 API 响应，包括推荐流 API 返回的非目标博主视频。

**解决方案**：作者过滤

```javascript
// intercept.js 中的过滤逻辑
function check(item) {
    var author = item.author || {};
    // 仅当确认不是目标博主时才跳过；sec_uid 缺失则放行（可能是 SSR 数据）
    if (author.sec_uid && author.sec_uid !== TARGET_SECUID && author.nickname !== '朗九心') {
        return;
    }
    // ... 提取 mp3
}
```

同时在 iframe 路径中增加 `authorInfo.secUid` 和 `authorInfo.nickname` 双重校验。

---

### 难点 4：Python 3.14 兼容性

**现象**：`pip install f2` 卡在 `pydantic-core==2.23.4` 源码编译（该版本无 cp314 预编译 wheel）。

**解决方案**：
```bash
pip install f2 --no-deps          # 跳过依赖版本锁定
pip install <所有依赖的当前最新版>  # 手动安装，新版 API 兼容
```

Python 3.14 的 `pydantic>=2.10` 已有预编译 wheel，f2 在运行时无兼容问题。

---

### 难点 5：Windows 多进程转录失败

**现象**：`ProcessPoolExecutor` + `faster-whisper` 在 Windows 下子进程不产出任何文件，但进程在消耗 CPU。

**根因**：Windows 使用 `spawn` 而非 `fork` 启动子进程，`faster-whisper` 的 `WhisperModel` 和 CTranslate2 在子进程中初始化时存在 pickling/资源加载问题。

**解决方案**：回退到单进程顺序处理。`tiny` 模型每条 ~1-2 分钟，199 条约 6-7 小时，通宵运行即可。

---

### 难点 6：浏览器扩展 content script 隔离世界

**现象**：content script 默认运行在"隔离世界"，无法拦截页面真实的 `fetch`/`XHR` 调用。

**解决方案**：Manifest V3 的 `world: "MAIN"` 声明。

```json
// manifest.json
{
  "content_scripts": [{
    "matches": ["https://www.douyin.com/*"],
    "js": ["intercept.js"],
    "run_at": "document_start",
    "world": "MAIN"         // ← 关键
  }, {
    "matches": ["https://www.douyin.com/*"],
    "js": ["bridge.js"],
    "run_at": "document_start"
    // 不指定 world → 默认隔离世界，可访问 chrome.storage
  }]
}
```

两个脚本通过 `window.postMessage` 通信：MAIN 世界的 `intercept.js` 提取数据后发送消息，隔离世界的 `bridge.js` 接收后存入 `chrome.storage`。

---

### 难点 7：Edge 浏览器 Cookie 解密失败

**现象**：`f2 --auto-cookie edge` 报错 `Unable to get key for cookie decryption`。

**根因**：较新版本的 Edge 使用更强的 Cookie 加密，`browser_cookie3` 库无法解密。

**解决方案**：放弃 `--auto-cookie`，改用浏览器 DevTools `document.cookie` 手动获取（但最终也未使用 Cookie 方案，因为 API 被签名封锁）。

---

## 三、关键数据接口

### 3.1 SSR RENDER_DATA 结构

视频页面 SSR HTML 中的 `<script id="RENDER_DATA">` 包含 URL 编码的 JSON。

**提取方式**：
```javascript
const script = document.querySelector('script#RENDER_DATA');
const data = JSON.parse(decodeURIComponent(script.textContent));
```

**关键字段路径**：

```javascript
// MP3 音频 URL
data.app.videoDetail.music.playUrl.urlList[0]
// → "https://sf6-cdn-tos.douyinstatic.com/obj/ies-music/7658564922686868233.mp3"

// 视频 ID
data.app.videoDetail.awemeId
// → "7658564864281195106"

// 标题/文案
data.app.videoDetail.desc
// → "这是下集故事 #民间故事 #灵异故事#朗九心"

// 作者 secUid（用于过滤）
data.app.videoDetail.authorInfo.secUid
// → "MS4wLjABAAAA1evhptMgOfYyjNNcE2frmJs-c3ThwflFdCwLFukfHIg"

// 作者昵称
data.app.videoDetail.authorInfo.nickname
// → "朗九心"

// AI 章节摘要（抖音自带，可直接用）
data.app.videoDetail.chapterInfo.chapterAbstract
// → "云南一位老警分享了他的恐怖往事..."

// 章节分段
data.app.videoDetail.chapterInfo.list[]
// → [{ desc: "引言", detail: "...", timestamp: 0 }, ...]

// 视频播放 URL（多个 CDN 节点）
data.app.videoDetail.video.playAddr[0].src
// → "https://v11-weba.douyinvod.com/..."
```

### 3.2 API 响应结构（fetch/XHR 拦截用）

抖音 SPA 内部调用的 API 端点（浏览器自动签名，无法外部调用）：

**获取视频详情**：
```
GET /aweme/v1/web/aweme/detail/?aweme_id={VIDEO_ID}&aid=6383
```

响应 JSON 结构：
```javascript
response.aweme_detail.music.play_url.url_list[0]
// → "https://sf6-cdn-tos.douyinstatic.com/obj/ies-music/7658564922686868233.mp3"

response.aweme_detail.author.sec_uid
// → 作者 secUid

response.aweme_detail.desc
// → 视频标题
```

**获取用户作品列表**（被签名封锁，未知全结构）：
```
GET /aweme/v1/web/user/profile/other/?sec_user_id={SEC_UID}
// HTTP 200 空 body — a_bogus 不匹配
```

### 3.3 MP3 CDN URL 格式

| CDN 域名 | 路径格式 | 示例 |
|----------|----------|------|
| `sf6-cdn-tos.douyinstatic.com` | `/obj/ies-music/{music_id}.mp3` | `https://sf6-cdn-tos.douyinstatic.com/obj/ies-music/7658564922686868233.mp3` |
| `sf11-cdn-tos.douyinstatic.com` | `/obj/ies-music/{music_id}.mp3` | `https://sf11-cdn-tos.douyinstatic.com/obj/ies-music/7643364444797471514.mp3` |
| `lf26-music-east.douyinstatic.com` | `/obj/ies-music-hj/{music_id}.mp3` | 同上模式 |
| `sf6-cdn-tos.douyinstatic.com` | `/obj/tos-cn-ve-2774/{hash}` | 早期视频，无 `.mp3` 后缀但仍然是音频 |

**下载要求**：
- 必须带 `Referer: https://www.douyin.com/` 头
- 无需任何签名或 Cookie
- 无速率限制（实测可 4 并行下载）
- URL 有效期未知（建议尽快下载）

### 3.4 博主主页 URL 结构

```
https://www.douyin.com/user/{SEC_UID}
https://www.douyin.com/user/{SEC_UID}?modal_id={VIDEO_ID}
```

- `SEC_UID`：博主唯一标识（如 `MS4wLjABAAAA1evhptMgOfYyjNNcE2frmJs-c3ThwflFdCwLFukfHIg`）
- `VIDEO_ID`：19 位数字视频 ID（如 `7658564864281195106`）
- 注意：用户自定义短 ID（如 `xieyajun737588`）在 API 层不直接使用，需要从页面获取真实 `sec_user_id`

---

## 四、完整自动化 SOP

### Step 0：环境准备

```bash
# Python 依赖
pip install faster-whisper requests
```

### Step 1：安装 Chrome 扩展

1. Chrome 打开 `chrome://extensions/`
2. 开启「开发者模式」
3. 「加载已解压的扩展程序」→ 选择 `extension/` 目录
4. 确认扩展图标出现在工具栏

**扩展文件清单**：
```
extension/
├── manifest.json     # MV3, world: MAIN + 隔离世界
├── intercept.js       # MAIN 世界: fetch/XHR 拦截 + iframe SSR
├── bridge.js          # 隔离世界: chrome.storage + 浮窗面板
├── popup.html         # 工具栏弹窗（备用）
├── popup.js           # 弹窗逻辑（备用）
└── icons/             # 图标 PNG
```

### Step 2：捕获 MP3 URL

> **v6 更新**：扩展自动从当前页面 URL 提取 `secUid`，不再硬编码博主。  
> 打开任意博主主页即自动锁定，也可手动输入切换。

1. 浏览器打开目标博主主页 `https://www.douyin.com/user/{SEC_UID}`
2. F5 刷新页面（确保扩展注入）
3. 右下角浮窗显示「🎵 目标: {博主 secUid 或 全部}」
4. **手动浏览视频列表**（hover 预览或点击均可触发）
5. 每次捕获成功，右上角闪现绿色提示 `✅ #N`
6. 浏览完毕，点击浮窗 **「⬇ JSON」** 下载

**切换博主**：
- 浮窗输入框粘贴新 `secUid` → 点「切换」→ 只捕获该博主
- 输入框留空点「全部」→ 不过滤，后续 JSON 中手动筛选

**注意**：
- 如果是在博主主页浏览，会自然触发视频预览从而被捕获
- 如果在推荐流浏览，会混入其他博主视频（后续过滤）

### Step 3：过滤并准备下载列表

```python
import json

with open("douyin_audio_N.json", encoding="utf-8") as f:
    data = json.load(f)

# 按关键词过滤目标博主
keywords = ["朗九心", "民间故事", "灵异故事", "鬼故事", "民俗异闻", "玄门往事"]
filtered = [v for v in data if any(kw in v.get("title", "") for kw in keywords)]

# 去重（按 mp3 URL）
seen = set()
unique = [v for v in filtered if v["mp3"] not in seen and not seen.add(v["mp3"])]

with open("langjiuxin_audio.json", "w", encoding="utf-8") as f:
    json.dump(unique, f, ensure_ascii=False, indent=2)

print(f"过滤后: {len(unique)} 条")
```

### Step 4：批量下载 MP3

```python
import json, requests, os
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

HEADERS = {"Referer": "https://www.douyin.com/", "User-Agent": "Mozilla/5.0 ..."}
DIR = Path("downloads/audio")
os.makedirs(DIR, exist_ok=True)

with open("langjiuxin_audio.json", encoding="utf-8") as f:
    videos = json.load(f)

to_dl = [v for v in videos if not (DIR / f"{v['id']}.mp3").exists()]

def download(v):
    try:
        r = requests.get(v["mp3"], headers=HEADERS, timeout=60)
        if r.status_code == 200:
            (DIR / f"{v['id']}.mp3").write_bytes(r.content)
            return True
    except: pass
    return False

with ThreadPoolExecutor(max_workers=4) as pool:
    futures = {pool.submit(download, v): v for v in to_dl}
    for f in as_completed(futures):
        # 进度追踪...
        pass
```

### Step 5：批量转录（Whisper）

```python
from faster_whisper import WhisperModel
from pathlib import Path

model = WhisperModel("tiny", device="cpu", compute_type="int8")
AUDIO_DIR = Path("downloads/audio")
OUT_DIR = Path("downloads/transcripts")

for v in videos:
    mp3 = AUDIO_DIR / f"{v['id']}.mp3"
    txt = OUT_DIR / f"{v['id']}.txt"
    if not mp3.exists() or txt.exists():
        continue
    
    segments, info = model.transcribe(str(mp3), language="zh", beam_size=5, vad_filter=True)
    text = " ".join(s.text for s in segments)
    txt.write_text(f"{v['title']}\n{'='*50}\n{text}", encoding="utf-8")
```

**模型选择建议**：

| 模型 | 速度（相对） | 中文准确度 | 适用场景 |
|------|-------------|-----------|----------|
| `tiny` | 4x | 可接受 | 故事类、清晰语音 |
| `base` | 3x | 良好 | 通用 |
| `small` | 1x | 很好 | 高精度需求 |
| `medium` / `large` | 0.3x | 最佳 | 关键任务 |

### Step 6：合并输出

```python
lines = ["博主名 — 故事合集", f"共 {len(videos)} 条", "=" * 70]
for v in videos:
    txt = Path(f"downloads/transcripts/{v['id']}.txt")
    if txt.exists():
        lines.append(txt.read_text(encoding="utf-8"))
        lines.extend(["", "=" * 70, ""])

Path("output/all.txt").write_text("\n".join(lines), encoding="utf-8")
```

---

## 五、扩展拦截逻辑详解

### 5.1 fetch 拦截（MAIN 世界）

```javascript
var origFetch = window.fetch;
window.fetch = function(input, init) {
    var url = typeof input === 'string' ? input : (input && input.url) || '';
    var p = origFetch.call(this, input, init);
    
    if (url.indexOf('/aweme/') !== -1 || url.indexOf('/web/aweme/') !== -1) {
        p.then(function(resp) {
            var clone = resp.clone();
            clone.text().then(function(text) {
                if (text && text.length > 100) {
                    var json = JSON.parse(text);
                    // 提取 aweme_detail 或 aweme_list 中的 music.play_url
                    extractFromJson(json);
                }
            }).catch(function(){});
        }).catch(function(){});
    }
    return p;
};
```

### 5.2 XHR 拦截（MAIN 世界）

```javascript
var OrigXHR = window.XMLHttpRequest;
window.XMLHttpRequest = function() {
    var xhr = new OrigXHR();
    var reqUrl = '';
    var origOpen = xhr.open;
    xhr.open = function(method, url) {
        reqUrl = (typeof url === 'string') ? url : '';
        return origOpen.apply(xhr, [].slice.call(arguments));
    };
    xhr.addEventListener('load', function() {
        if (reqUrl.indexOf('/aweme/') !== -1) {
            var json = JSON.parse(xhr.responseText);
            extractFromJson(json);
        }
    });
    return xhr;
};
```

### 5.3 iframe SSR 回退

```javascript
function loadViaIframe(modalId) {
    var iframe = document.createElement('iframe');
    iframe.style.cssText = 'position:fixed;left:-9999px;width:1px;height:1px;';
    iframe.src = location.pathname + '?modal_id=' + modalId;
    document.body.appendChild(iframe);
    
    iframe.onload = function() {
        var check = setInterval(function() {
            try {
                var s = iframe.contentDocument.querySelector('script#RENDER_DATA');
                if (s) {
                    var d = JSON.parse(decodeURIComponent(s.textContent));
                    var vd = d.app && d.app.videoDetail;
                    if (vd) {
                        // 过滤 + 提取
                        var mp3 = vd.music.playUrl.urlList[0];
                        notify(vd.awemeId, vd.desc, mp3);
                    }
                    clearInterval(check);
                    iframe.remove();
                }
            } catch(e) {}
        }, 800);
    };
}
```

### 5.4 URL 变化检测

```javascript
var lastModalId = '';
setInterval(function() {
    var m = location.search.match(/modal_id=(\d+)/);
    var id = m ? m[1] : '';
    if (id && id !== lastModalId) {
        lastModalId = id;
        setTimeout(function() { loadViaIframe(id); }, 1500);
    }
}, 1000);
```

---

## 六、故障排查清单

| 症状 | 可能原因 | 解决 |
|------|----------|------|
| 扩展安装后无浮窗 | 未刷新抖音页面 | F5 刷新 |
| 浏览视频无绿色提示 | `world: MAIN` 未生效 | 检查 manifest.json，重新加载扩展 |
| 捕获到非目标博主视频 | 推荐流 API 也被拦截 | 收紧 `author.sec_uid` 过滤 |
| `pip install f2` 卡住 | pydantic-core 无 cp314 wheel | `pip install f2 --no-deps` + 手动装依赖 |
| `download_mp3.py` 报 GBK 错误 | Windows 默认编码 | `open(file, encoding="utf-8")` |
| 多进程转录不产出文件 | Windows spawn pickling | 改单进程 `for` 循环 |
| iframe `contentDocument` 为 null | 跨域限制 | 确保 iframe URL 与主页面同源 |
| MP3 下载 403 | 缺少 Referer | 添加 `Referer: https://www.douyin.com/` |

---

## 七、文件清单

```
workspace/
├── extension/                          # Chrome 扩展
│   ├── manifest.json                   # MV3 清单
│   ├── intercept.js                    # MAIN 世界拦截
│   ├── bridge.js                       # 隔离世界桥梁 + 浮窗
│   ├── popup.html / popup.js           # 工具栏弹窗（备用）
│   └── icons/                          # 图标
├── research/
│   ├── tool-comparison.md              # 工具调研报告
│   ├── target-validation.md            # 博主验证报告
│   ├── distillation-scope.md           # 蒸馏范围定义
│   ├── phase1-summary.md               # Phase 1 总结
│   ├── langjiuxin_audio.json           # 过滤后的 MP3 清单 (256条)
│   └── videos_full.json                # 完整视频列表
├── download_mp3.py                     # 批量下载脚本
├── transcribe_batch.py                 # 批量转录脚本
├── transcribe_parallel.py              # 多进程转录（Windows 不可用）
├── pipeline.py                         # 全流程一体化脚本
├── downloads/
│   ├── audio/                          # 199 个 MP3 文件
│   └── transcripts/                    # 256 个 txt 转录文件
└── output/
    └── langjiuxin_all.txt              # 最终文本合集 (2.1 MB / 80 万字)
```
