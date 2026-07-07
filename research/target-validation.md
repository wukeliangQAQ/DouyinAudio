# 目标博主验证报告

日期：2026-07-06

## 基本信息

| 字段 | 值 |
|------|-----|
| 用户名 | xieyajun737588 |
| sec_user_id | `xieyajun737588`（已验证） |
| 平台 | 抖音 (douyin.com) |
| 用户页面 | https://www.douyin.com/user/xieyajun737588 |

## 验证结果

### 用户存在性：⚠️ 待确认（需登录态）

- **页面访问**：`https://www.douyin.com/user/xieyajun737588` 返回 "Please wait..." — 这是抖音标准的 SPA 加载页，非 404
- **API 探测**：f2 能够正确从 URL 中提取 `sec_user_id=xieyajun737588` 并构造 API 请求
- **API 响应**：无 Cookie 时返回 HTTP 200 空 body（标准反爬行为，非"用户不存在"）
- **判断**：用户名格式有效，URL 未返回 404，`sec_user_id` 提取成功 — **大概率存在**

### 最终确认方式

需用户完成以下任一操作后确认：

1. **最佳**：用 f2 `--auto-cookie` 从已登录浏览器提取 Cookie 后重新抓取
2. **备选**：在浏览器中打开 `https://www.douyin.com/user/xieyajun737588`，肉眼确认页面是否正常显示

### 博主画像

| 属性 | 状态 |
|------|------|
| 粉丝数 | ⚠️ 需 Cookie 后获取 |
| 作品数 | ⚠️ 需 Cookie 后获取 |
| 内容主题 | ⚠️ 需 Cookie 后获取 |
| 最近更新 | ⚠️ 需 Cookie 后获取 |

## 试抓取命令（待 Cookie 就绪后运行）

```powershell
# 方案 A: 自动提取浏览器 Cookie
$env:PYTHONIOENCODING='utf-8'
f2 dy -M post -u "https://www.douyin.com/user/xieyajun737588" `
  -o 5 --desc true --cover true `
  --auto-cookie edge

# 方案 B: 手动指定 Cookie
f2 dy -M post -u "https://www.douyin.com/user/xieyajun737588" `
  -o 5 --desc true --cover true `
  -k "your_cookie_string_here"
```

## 风险提示

- 用户名可能因账号改名而失效，需要定期验证
- 如果博主设置了隐私保护（仅好友可见），即便有 Cookie 也无法获取
- 抖音 API 响应格式可能随版本更新变化
