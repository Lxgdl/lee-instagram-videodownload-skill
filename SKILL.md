---
name: lee-instagram-videodownload-skill
description: 一条 Instagram 链接一键下载 Reel/Post/TV 视频到本地 MP4。自动探测可用代理（绕开 WorkBuddy 默认注入但访问 Instagram 超时的 50007，改用系统代理 7897），无需登录，按 shortcode 命名。当用户给出 instagram.com 链接并说「下载 ins / 下载这个 reel / ins 视频下载 / 下载 Instagram 视频 / 一键下载 ins」，或点名 lee-instagram-videodownload-skill 时使用。脚本依赖 yt-dlp（缺失自动安装），可选 ffmpeg 提升画质。
agent_created: true
---

# 一键下载 Instagram 视频

## 一、定位与硬边界

把一条 Instagram Reel / Post / TV 链接变成本地 MP4 文件。核心能力是**自动探测可用代理 + 一键下载 + 规范命名**。

**关键背景（本技能存在的理由）：**
- WorkBuddy 会话默认注入的环境代理 `HTTP_PROXY=http://127.0.0.1:50007` 访问 Instagram **会超时**；而浏览器实际走的是 macOS 系统代理 `127.0.0.1:7897`，可正常访问。
- 因此不能直接用默认环境代理跑 `yt-dlp`（会 502 / 超时）。脚本会对候选代理逐个实测，选通的用。

**不可越界的规则：**
- 只下载公开可访问的视频；**不绕过登录墙、不破解私密账号**。若目标需登录，脚本会失败，此时告知用户需提供登录态或改用浏览器手动下载。
- 不修改、不重编码原视频；下载即交付。
- 输出文件名固定为 `ins_<shortcode>.<ext>`，方便按链接追溯。
- 默认输出到当前工作目录，除非用户显式指定 `--out`。

## 二、触发方式

用户给出 instagram.com 链接，并表达下载意图，例如：
- 「下载任务 ins https://www.instagram.com/reels/xxx/」
- 「ins 视频下载：https://www.instagram.com/reel/xxx/」
- 「把这个 Instagram 视频下下来」
- 直接点名 `lee-instagram-videodownload-skill`

## 三、执行流程（照做）

### 第 1 步：确认链接
从用户消息里提取完整的 Instagram 链接（`reels/`、`reel/`、`p/`、`tv/` 均可）。支持一次传多条。

### 第 2 步：运行下载脚本

```bash
python3 <skill_dir>/scripts/download_ig.py "<URL1>" ["<URL2>" ...] --out "<输出目录>"
```

- `<skill_dir>` 为本技能目录：`~/.workbuddy/skills/lee-instagram-videodownload-skill`
- `--out` 省略时输出到当前工作目录。
- 脚本会自动：探测代理 → 必要时安装 yt-dlp → 下载 → 打印 `RESULT_JSON=...`。

### 第 3 步：核对结果
- 读取脚本最后一行 `RESULT_JSON=`，确认每条 `ok: true` 且 `files` 有实际路径。
- 检查文件存在且大小合理（非 0）。
- 用 `present_files` 把 MP4 呈现给用户。

### 失败处理
- 若 `ok: false`，看 `error` 字段：
  - 超时 / 代理类 → 脚本已自动探测代理，若仍失败，用浏览器打开链接确认可达性，必要时提示用户提供可用网络。
  - 「Private / login required」→ 告知用户需登录态，不在本技能范围内。
  - yt-dlp 版本过旧 → `pip install -U yt-dlp` 后重试。

## 四、依赖

- **yt-dlp**：脚本检测到缺失会自动 `pip install`；也可手动 `pip install -U yt-dlp`。
- **ffmpeg（可选）**：未安装时 yt-dlp 仍能下载单格式 MP4（会告警），装了可提升画质与合并能力：`brew install ffmpeg`。
- **curl / networksetup**：macOS 自带，用于代理探测。

## 五、参考

- 代理探测逻辑与踩坑细节见 `references/troubleshooting.md`。
