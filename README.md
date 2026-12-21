# lee-instagram-videodownload-skill

一条 Instagram 链接一键下载 Reel / Post / TV 视频到本地 MP4。

## 为什么需要它

WorkBuddy 会话默认注入的环境代理（`127.0.0.1:50007`）访问 Instagram 会超时，浏览器实际走的是 macOS 系统代理（`127.0.0.1:7897`）。本技能把这段踩坑经验固化成一键脚本：**自动探测可用代理 → 下载 → 按 shortcode 命名**，无需人工判断用哪个代理。

## 安装

作为 WorkBuddy 用户级技能，放到 `~/.workbuddy/skills/lee-instagram-videodownload-skill/` 即可自动识别。

```bash
git clone https://github.com/Lxgdl/lee-instagram-videodownload-skill.git \
  ~/.workbuddy/skills/lee-instagram-videodownload-skill
```

依赖：Python 3、`yt-dlp`（脚本缺失时自动安装）、`curl`（macOS 自带）。可选 `ffmpeg` 提升画质。

## 用法

对话里直接说：

- 「下载 ins https://www.instagram.com/reels/DeJcizYROlN/」
- 「ins 视频下载：https://www.instagram.com/reel/xxx/」

或命令行手动调用：

```bash
python3 scripts/download_ig.py "<URL>" --out ./downloads
```

支持一次传多条链接，输出 `ins_<shortcode>.mp4`。

## 边界

- 只下载公开可访问视频，不绕过登录墙或私密账号。
- 不修改、不重编码原视频。
- 默认输出到当前工作目录。

## 结构

```
lee-instagram-videodownload-skill/
├── SKILL.md                       # 技能说明与触发方式
├── scripts/download_ig.py         # 一键下载脚本（自动探测代理）
├── references/troubleshooting.md  # 代理探测与排错细节
└── README.md
```
