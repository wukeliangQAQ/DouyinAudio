# 抖音抓取工具调研报告

日期：2026-07-06

## 调研范围

针对"爬取抖音博主内容"需求，对以下开源工具进行了调研：

| 工具 | 语言 | GitHub | PyPI | 状态 |
|------|------|--------|------|------|
| **f2** | Python | [Johnserf-Seed/f2](https://github.com/Johnserf-Seed/f2) | `f2` (v0.0.1.7) | ✅ 活跃 / Apache-2.0 |
| TikTokDownloader | Python | [JoeanAmier/TikTokDownloader](https://github.com/JoeanAmier/TikTokDownloader) | — | ⚠️ GUI 为主 |
| DouyinDownloader | Python | [Lubooooon/DouyinDownloader](https://github.com/Lubooooon/DouyinDownloader) | — | ⚠️ 维护度低 |

## f2（首选工具）详细评估

### 基本信息
- **版本**：0.0.1.7（2024-12-31 发布）
- **许可**：Apache-2.0
- **文档**：https://f2.wiki/
- **作者**：Johnserf-Seed

### 支持平台
douyin (dy), tiktok (tk), weibo (wb), twitter (x), youtube (yt), bilibili (bl), instagram, twitch, 小红书, 网易云音乐

### 抖音功能矩阵
| 模式 (`-M`) | 说明 |
|-------------|------|
| `post` | 主页作品（**目标模式**） |
| `one` | 单个作品 |
| `like` | 点赞作品 |
| `collection` | 收藏作品 |
| `collects` | 收藏夹作品 |
| `mix` | 合集 |
| `live` | 直播 |
| `music` | 收藏音乐 |
| `related` | 相关推荐 |
| `friend` | 好友作品 |

### 关键参数
```bash
f2 dy -M post \
  -u "https://www.douyin.com/user/SEC_USER_ID" \
  -o 0           # 最大作品数（0=无限制）
  -i "all"       # 时间区间
  --desc true    # 保存文案
  --cover true   # 保存封面
  -p ./downloads # 保存路径
  -k "cookie"    # 登录 Cookie（关键！）
  --auto-cookie chrome|edge|firefox  # 从浏览器自动提取
  -P "http://proxy:port"  # 代理
```

### 安装测试结果

**Python 3.14 兼容性**：
- f2 官方依赖 `pydantic==2.9.*`，但 pydantic-core 2.23.4 无 cp314 预编译 wheel
- **解决方案**：`pip install f2 --no-deps`，然后手动安装依赖的更新版本
- 所有高版本依赖 API 兼容，f2 正常运行

**CLI 运行**：✅ 成功（需设置 `PYTHONIOENCODING=utf-8` 避免 Windows GBK emoji 报错）

### 抓取可行性测试

```bash
f2 dy -M post -u "https://www.douyin.com/user/xieyajun737588" -o 5
```

**结果**：❌ 无 Cookie 时 5 次重试均返回空响应（HTTP 200, body 为空）

**原因分析**：
- 抖音 API 端点 `/aweme/v1/web/user/profile/other/` 需要有效的 `a_bogus` 签名
- 工具内置 `msToken` 生成机制，但 `a_bogus` 签名依赖 Cookie 中的 `s_v_web_id` 等字段
- Douyin Web API 对未登录用户返回空白数据是标准反爬行为

**解决方案**：
1. `--auto-cookie chrome` / `--auto-cookie edge`：从本机浏览器自动提取 Cookie
2. `-k "手动粘贴的完整Cookie字符串"`：手动从 DevTools 复制
3. `--init-config config.yaml` 持久化保存 Cookie 配置

**前提条件**：本机浏览器已登录 douyin.com

### 优缺点

| 优点 | 缺点 |
|------|------|
| 功能全面，支持多种下载模式 | 必须使用 Cookie（不登录不可用） |
| 活跃维护，文档较完善 | Python 3.14 兼容性需手动处理 |
| 异步并发下载，速度快 | Windows 下需处理编码问题 |
| 支持增量下载和文件名自定义 | 依赖 `browser_cookie3` 提取 Cookie，浏览器需关闭 |
| Apache-2.0 许可商用友好 | 不能绕过抖音速率限制 |

## TikTokDownloader

- GitHub 页面为 JS 渲染，无法直接文本抓取
- 主要为 GUI 应用，不适合自动化流水线
- 备选方案

## DouyinDownloader

- 轻量工具，按博主批量下载
- 更新不活跃，API 兼容性存疑
- 不作为首选

## 结论

**首选 f2**，原因：
1. 功能最全面（post/like/collection 多种模式）
2. CLI 友好，适合自动化流水线
3. 活跃维护（截至 2026-07 仍为最新版本）
4. 支持自动 Cookie 提取

**前置条件**：需要用户在浏览器登录 douyin.com，然后通过 `--auto-cookie` 提取。

**替代方案**：如果 Cookie 方案不可行，考虑 Playwright/Selenium 浏览器自动化。
