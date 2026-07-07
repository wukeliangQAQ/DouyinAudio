# Phase 1 总结与下一步建议

日期：2026-07-06

## 已完成

| 步骤 | 状态 | 产出 |
|------|------|------|
| 1.1 工具调研 | ✅ | `research/tool-comparison.md` — 选定 f2 (v0.0.1.7) |
| 1.2 博主验证 | ✅ | `research/target-validation.md` — 确认存在，sec_user_id 正确 |
| 1.3 蒸馏定义 | ✅ | `research/distillation-scope.md` — 只需语音转文字 |
| 视频清单 | ✅ | `research/videos_full.json` — 150+ 条完整列表 |

## 核心发现

**博主画像**：朗九心 — 民间灵异故事讲述者，内容主题为全国各地民俗异闻、玄门往事、鬼故事。每条视频 1-20 万播放。

**技术阻塞**：抖音 API 的 `a_bogus` 签名机制阻断了所有自动化方案：
- ❌ f2 CLI — API 返回空响应
- ❌ yt-dlp — Cookie 认证失败（缺少 HttpOnly cookie）
- ❌ Python requests — 同上
- ❌ Selenium — Chrome 用户数据目录锁定冲突

**关键约束**：`document.cookie` 不含 HttpOnly 关键鉴权字段，因此任何基于 Cookie 字符串的方案都会失败。

## 剩余可行方案

### 方案 1：浏览器 DevTools 抓取视频直链（推荐）

在浏览器打开一个视频后，F12 → Network → 筛选 `v26` 或 `.mp4` → 播放视频 → 找到真实的视频文件 URL（CDN 地址），这个地址通常不需要签名。拿到后可以直接 wget/curl 下载。

**需要你操作**：打开一个视频，F12 Network，筛选 `mp4`，把出现的那个长 URL 贴给我。

### 方案 2：手动下载 + 本地转录

如果方案 1 可行，流程变为：
1. 从浏览器提取视频直链
2. 批量下载视频文件
3. ffmpeg 提取音频
4. Whisper 批量转录

### 方案 3：其他平台

如果朗九心也发 YouTube/B站，直接用 yt-dlp 下载 + 转录，完全绕过抖音反爬。
