#!/usr/bin/env python3
"""一键下载 Instagram Reel / Post / TV 的视频。

用法:
    python3 download_ig.py <url> [url2 ...] [--out DIR]

设计要点:
  - 自动探测"真正能访问 Instagram"的代理。WorkBuddy 会话默认注入的
    HTTP_PROXY(127.0.0.1:50007) 访问 Instagram 会超时; 实际可用的是
    macOS 系统代理(常见 127.0.0.1:7897)。脚本对候选逐个实测, 选通的用。
  - 按 shortcode 命名 ins_<shortcode>.<ext>, 避免相互覆盖。
  - 最后一行打印 RESULT_JSON=..., 方便上层解析结果。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys

UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)
TEST_URL = "https://www.instagram.com/"


def ensure_ytdlp() -> str:
    """返回 yt-dlp 可执行文件路径; 缺失时自动 pip 安装。"""
    exe = shutil.which("yt-dlp")
    if exe:
        return exe
    print("[setup] yt-dlp 未安装, 正在安装...", file=sys.stderr)
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "-q", "yt-dlp"], check=True
    )
    exe = shutil.which("yt-dlp")
    if not exe:
        raise RuntimeError("yt-dlp 安装失败, 请手动执行 pip install yt-dlp")
    return exe


def read_system_proxy() -> str | None:
    """macOS: 从 networksetup 读取安全网页代理。"""
    if sys.platform != "darwin":
        return None
    try:
        out = subprocess.run(
            ["networksetup", "-getsecurewebproxy", "Wi-Fi"],
            capture_output=True,
            text=True,
            timeout=5,
        ).stdout
        m = re.search(r"Server:\s*(\S+)\s*\n\s*Port:\s*(\d+)", out)
        if m and m.group(1) not in ("0.0.0.0", "", "off"):
            return f"http://{m.group(1)}:{m.group(2)}"
    except Exception:
        pass
    return None


def candidate_proxies() -> list[tuple[str, str | None]]:
    """候选代理, 按优先级: 系统代理 > 常见本地端口 > 环境变量 > 直连。"""
    cands: list[tuple[str, str | None]] = []
    seen: set[str] = set()

    def add(name: str, proxy: str | None) -> None:
        if proxy and proxy in seen:
            return
        if proxy:
            seen.add(proxy)
        cands.append((name, proxy))

    sp = read_system_proxy()
    if sp:
        add("system-proxy", sp)
    for port in (7897, 7890, 1087, 1080):
        add(f"local-{port}", f"http://127.0.0.1:{port}")
    envp = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
    if envp:
        add("env-proxy", envp)
    add("direct", None)
    return cands


def proxy_works(proxy: str | None) -> bool:
    """用 curl 快速探测某个代理能否访问 Instagram。"""
    cmd = ["curl", "-s", "-o", "/dev/null", "-w", "%{http_code}",
           "--max-time", "8"]
    if proxy:
        cmd += ["--proxy", proxy]
    cmd.append(TEST_URL)
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=12)
        code = r.stdout.strip()
        return code.startswith("2") or code.startswith("3")
    except Exception:
        return False


def detect_proxy() -> tuple[str, str | None]:
    for name, proxy in candidate_proxies():
        if proxy_works(proxy):
            return name, proxy
    return ("none", None)


def shortcode(url: str) -> str:
    """从链接里提取 shortcode, 用于命名。"""
    m = re.search(r"/(?:reels?|p|tv|stories)/([A-Za-z0-9_-]+)", url)
    return m.group(1) if m else "ig"


def download_one(url: str, out_dir: str, proxy: str | None, ytdlp: str) -> dict:
    name = f"ins_{shortcode(url)}.%(ext)s"
    target = os.path.join(out_dir, name)
    cmd = [
        ytdlp,
        "--no-warnings",
        "--socket-timeout", "30",
        "--retries", "3",
        "--user-agent", UA,
        "-o", target,
    ]
    # 显式指定代理; 空字符串表示禁用代理, 防止环境变量代理干扰。
    cmd += ["--proxy", proxy] if proxy else ["--proxy", ""]
    cmd.append(url)

    env = os.environ.copy()
    for key in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy",
                "ALL_PROXY", "all_proxy"):
        env.pop(key, None)

    print(f"[download] {url}", file=sys.stderr)
    r = subprocess.run(cmd, env=env, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr[-1500:], file=sys.stderr)

    sc = shortcode(url)
    found = [
        os.path.join(out_dir, f)
        for f in os.listdir(out_dir)
        if f.startswith(f"ins_{sc}.") and not f.endswith(".part")
    ]
    return {
        "url": url,
        "ok": r.returncode == 0 and bool(found),
        "files": found,
        "error": None if r.returncode == 0 else r.stderr[-500:],
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("urls", nargs="+", help="Instagram Reel/Post 链接")
    ap.add_argument("--out", default=os.getcwd(), help="输出目录, 默认当前目录")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    try:
        ytdlp = ensure_ytdlp()
        pname, proxy = detect_proxy()
        print(f"[proxy] {pname}: {proxy or 'direct'}", file=sys.stderr)
        results = [download_one(u, args.out, proxy, ytdlp) for u in args.urls]
        print("RESULT_JSON=" + json.dumps(results, ensure_ascii=False))
        sys.exit(0 if all(r["ok"] for r in results) else 1)
    except Exception as exc:  # noqa: BLE001
        print("RESULT_JSON=" + json.dumps({"error": str(exc)}, ensure_ascii=False))
        sys.exit(2)


if __name__ == "__main__":
    main()
