# 排错与代理探测细节

## 核心坑：两套代理，只有一套能访问 Instagram

在 WorkBuddy 会话环境里存在两套代理：

| 来源 | 地址 | 访问 Instagram |
|------|------|----------------|
| 会话环境变量 `HTTP_PROXY` / `HTTPS_PROXY` | `http://127.0.0.1:50007` | ❌ CONNECT 隧道 502 / 超时 |
| macOS 系统代理（`networksetup -getsecurewebproxy Wi-Fi`） | `http://127.0.0.1:7897` | ✅ HTTP 200 |

结论：**用默认环境代理跑 yt-dlp 会失败**，必须显式切到系统代理。

### 如何确认当前系统代理

```bash
networksetup -getwebproxy "Wi-Fi"
networksetup -getsecurewebproxy "Wi-Fi"
```

### 如何快速验证某代理能否访问 Instagram

```bash
curl -s -o /dev/null -w "HTTP %{http_code} %{time_total}s\n" \
  --max-time 20 -x http://127.0.0.1:7897 \
  "https://www.instagram.com/reels/<shortcode>/"
```

`HTTP 200` 即通；`HTTP 000` 表示超时/不通。

### 手动下载兜底命令

当脚本不可用时，可直接：

```bash
yt-dlp --proxy "http://127.0.0.1:7897" \
  --socket-timeout 30 --retries 3 \
  --user-agent "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36" \
  -o "ins_<shortcode>.%(ext)s" \
  "https://www.instagram.com/reels/<shortcode>/"
```

注意 `--proxy` 显式覆盖环境变量代理；脚本里还会清除 `HTTP_PROXY` 等环境变量，防止干扰。

## 常见报错

- **`Unable to connect to proxy ... 502 Bad Gateway`** —— 用错了代理（多半是 50007）。改用系统代理 7897。
- **`Tunnel connection failed` / 超时** —— 同上，或本机代理软件未启动。确认 7897 端口在监听。
- **`ffmpeg not found`** —— 不影响单格式 MP4 下载，只是拿不到最佳画质。可选 `brew install ffmpeg`。
- **需登录 / Private account** —— 本技能不处理登录态，提示用户自行在浏览器登录下载。
- **yt-dlp 抽取失败** —— 先 `pip install -U yt-dlp` 升级；Instagram 改版时 yt-dlp 需跟进。
