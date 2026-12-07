#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GitHub 星标自定义分类生成器

把 Thuncle 的全部星标按「自定义规则」归入唯一分类，生成 README.md。
每个仓库只出现在一个分类里（不会像 topic 那样重复）。

改分类/备注只需动下面四块：
  1. CATEGORIES  分类清单（顺序 = 目录顺序）
  2. OVERRIDES   人工指定：仓库全名 -> 分类名（优先级最高，最准）
  3. NOTES       备注：仓库全名 -> 备注文字（支持 Markdown）
  4. RULES       关键词规则：新星标按关键词自动归类
"""

import json
import os
import re
import sys
import urllib.request
from datetime import datetime, timedelta, timezone

USERNAME = os.environ.get("GH_USERNAME", "Thuncle")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUTPUT = os.environ.get("OUTPUT_FILE", "README.md")
SRC_FILE = os.environ.get("STAR_SOURCE_FILE")  # 本地测试用：直接读 JSON 文件

# ============ 1. 分类清单（顺序即目录顺序）============
CATEGORIES = [
    "Agent 与编排",
    "AI 技能与 MCP",
    "AI 模型与底层",
    "Android 应用",
    "TV",
    "效率与知识管理",
    "内容创作与媒体",
    "命令行与系统工具",
    "浏览器与界面增强",
    "其他",
]

# ============ 2. 人工指定（优先级最高）============
# 新点的 Star 如果自动分类不准，在这里加一行即可
OVERRIDES = {
    # Agent 与编排
    "cloveric/tarobird": "Agent 与编排",
    "huanyingtianhe/agents-chat": "Agent 与编排",
    "laoyudashu/voko": "Agent 与编排",
    "oil-oil/oil-delegate": "Agent 与编排",
    "HKUDS/CLI-Anything": "Agent 与编排",
    "swjybky/deepwrite": "Agent 与编排",
    # AI 技能与 MCP
    "HKUSTDial/Supervisor-Skills": "AI 技能与 MCP",
    "SXP-Simon/Panache": "AI 技能与 MCP",
    # AI 模型与底层
    "alesha-pro/llm.asm": "AI 模型与底层",
    "beixiaocai/cface": "AI 模型与底层",
    # Android 应用
    "businiaoyo/paperfly-stage": "Android 应用",
    "jeagsdg/android-ad-cleaner-mobile": "Android 应用",
    "kalvsupu/disAD": "Android 应用",
    "gjczx123/zhihua": "Android 应用",
    "BryceWG/BiBi-Keyboard": "Android 应用",
    "dengxuezhao/TypeFree": "Android 应用",
    "WWRJ3321/IRIDIS": "Android 应用",
    # 效率与知识管理
    "jzhoucdt/DailyOS": "效率与知识管理",
    "LastKnightCoder/editor": "效率与知识管理",
    "kenanlian/obsidian-card-workspace": "效率与知识管理",
    "sjzy137/ClipLine": "效率与知识管理",
    "zjqiangwudi/jiyi": "效率与知识管理",
    "Eldonwyd/zhouyou-app": "效率与知识管理",
    # 内容创作与媒体
    "CzzzzzzJ/mdldm-maitian": "内容创作与媒体",
    "dlsandy/Transub-Player": "内容创作与媒体",
    "madrays/trackferry": "内容创作与媒体",
    # 命令行与系统工具
    "heartleo/zlib": "命令行与系统工具",
    "jackwener/wx-cli-again": "命令行与系统工具",
    "beilunyang/openhongguo": "命令行与系统工具",
    "Oldcircle/geo-sleuth": "命令行与系统工具",
    "sohzm/winedroid": "命令行与系统工具",
    "Lakr233/vphone-cli": "命令行与系统工具",
    # 浏览器与界面增强
    "maboloshi/github-chinese": "浏览器与界面增强",
}

# ============ 3. 备注（在这里填，README 会自动更新，支持 Markdown）============
# 格式：  "owner/name": "你的备注",
# 举例：  "mrdoob/three.js": "3D 渲染库，做网页三维用",
NOTES = {
    "HKUDS/CLI-Anything": "",
    "swjybky/deepwrite": "",
    "cloveric/tarobird": "",
    "oil-oil/oil-delegate": "",
    "huanyingtianhe/agents-chat": "",
    "laoyudashu/voko": "",
    "heygen-com/hyperframes": "写HTML，渲染MP4",
    "AstrBotDevs/AstrBot": "",
    "xpzouying/xiaohongshu-mcp": "",
    "HKUSTDial/Supervisor-Skills": "",
    "SXP-Simon/Panache": "",
    "mrdoob/three.js": "",
    "alesha-pro/llm.asm": "",
    "beixiaocai/cface": "",
    "thtbee/nectarlink": "",
    "BryceWG/BiBi-Keyboard": "",
    "businiaoyo/paperfly-stage": "",
    "WWRJ3321/IRIDIS": "",
    "dengxuezhao/TypeFree": "",
    "kalvsupu/disAD": "",
    "jeagsdg/android-ad-cleaner-mobile": "",
    "aixtin/nyral": "",
    "Perhaps-man/Her-Android": "",
    "gjczx123/zhihua": "",
    "zheznanohana/nekodrop": "",
    "LastKnightCoder/editor": "",
    "kenanlian/obsidian-card-workspace": "",
    "sjzy137/ClipLine": "",
    "Eldonwyd/zhouyou-app": "",
    "jzhoucdt/DailyOS": "",
    "zjqiangwudi/jiyi": "",
    "JuneYaooo/rea-video": "",
    "NEKOparapa/AiNiee": "",
    "CzzzzzzJ/mdldm-maitian": "",
    "dlsandy/Transub-Player": "",
    "madrays/trackferry": "",
    "sherlock-project/sherlock": "",
    "Lakr233/vphone-cli": "",
    "Oldcircle/geo-sleuth": "",
    "heartleo/zlib": "电子书下载，推送至微信读书",
    "jackwener/wx-cli-again": "",
    "beilunyang/openhongguo": "",
    "sohzm/winedroid": "",
    "maboloshi/github-chinese": "",
    "itorr/nbnhhsh": "",
    "ziyuanhuishequ/release-downloader": "",
    "public-apis/public-apis": "",
    "julyx10/lap": "",
    "Hypostasis-Cat/HypoMux": "",
    "jark006/JarkViewer": "",
    "Legender134/desktop-companion": "",
    "Thuncle/awesome-stars": "",
}

# ============ 4. 关键词规则（按顺序匹配，先命中先归类）============
# 匹配范围：仓库名 + 描述 + topics + 语言（全部小写后做子串匹配）
RULES = [
    ("TV", [
        "android-tv", "smart-tv", "tvos", "tv-box", "google-tv", "iptv",
        "chromecast", "投屏", "电视盒子", "电视版", "智能电视", "tv版",
    ]),
    ("Android 应用", [
        "android", "apk", "jetpack", "android-app", "无障碍", "accessibility",
        "xposed", "magisk", "lsposed", "安卓",
    ]),
    ("浏览器与界面增强", [
        "userscript", "油猴", "tampermonkey", "violentmonkey", "greasyfork",
        "chrome-extension", "browser-extension", "汉化", "浏览器插件",
    ]),
    ("内容创作与媒体", [
        "自媒体", "抖音", "小红书", "bilibili", "youtube", "字幕", "subtitle",
        "播放器", "video-player", "剪辑", "视频号", "音乐", "music", "点歌",
    ]),
    ("效率与知识管理", [
        "笔记", "note-taking", "obsidian", "notion", "markdown", "日程", "calendar",
        "todo", "待办", "habit", "剪贴板", "clipboard", "记账", "productivity",
        "编辑器", "markdown-editor", "知识库", "日记",
    ]),
    ("AI 技能与 MCP", [
        "mcp-server", "mcp", "model-context-protocol", "agent-skills", "skills",
        "prompt-engineering", "system-prompt",
    ]),
    ("Agent 与编排", [
        "ai-agent", "ai-agents", "agentic", "agent-orchestration", "multi-agent",
        "a2a", "orchestrat", "agent-platform", "agent-runtime", "agent-gateway",
        "agent", "智能体",
    ]),
    ("AI 模型与底层", [
        "llm", "machine-learning", "deep-learning", "transformer", "inference",
        "cuda", "gpu", "onnx", "asr", "tts", "diffusion", "computer-vision",
        "模型", "大模型", "推理",
    ]),
    ("命令行与系统工具", [
        "cli", "command-line", "tui", "terminal", "shell", "download", "下载",
        "scraper", "crawler", "爬虫", "sdk", "osint", "self-hosted", "自托管",
        "docker", "proxy", "代理", "文件管理",
    ]),
]

HEADER = """# ⭐ Thuncle 的星标收藏

按**用途**分类整理（不是按编程语言），每个项目只出现在一个分类下。
由 GitHub Actions 每天自动同步，分类与备注规则见 [`scripts/classify.py`](scripts/classify.py)。
每个项目下方都有「备注」位，在 `NOTES` 里填写内容即可替换。

"""

FOOTER = """
---

<sub>共 {total} 个项目 · 最后更新：{ts} · 由 [classify.py](scripts/classify.py) 自动生成</sub>
"""


def api_get(url):
    req = urllib.request.Request(url)
    req.add_header("Accept", "application/vnd.github.mercy-preview+json")
    req.add_header("User-Agent", f"{USERNAME}-awesome-stars")
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_starred():
    repos, page = [], 1
    while True:
        url = (
            f"https://api.github.com/users/{USERNAME}/starred"
            f"?per_page=100&page={page}&sort=updated"
        )
        batch = api_get(url)
        if not batch:
            break
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    return repos


def classify(repo):
    full = repo["full_name"]
    if full in OVERRIDES:
        return OVERRIDES[full]

    name = repo.get("name", "")
    # 名字带 -cli / cli- 的优先当作命令行工具
    if re.search(r"(^|[-_])cli([-_]|$)", name.lower()):
        return "命令行与系统工具"

    text = " ".join([
        name,
        repo.get("description") or "",
        " ".join(repo.get("topics") or []),
        repo.get("language") or "",
    ]).lower()

    for category, keywords in RULES:
        for kw in keywords:
            if kw in text:
                return category
    return "其他"


def slug(title):
    s = title.strip().lower()
    s = re.sub(r"[^\w\u4e00-\u9fff\- ]", "", s)
    return s.replace(" ", "-")


def one_line(text, limit=140):
    if not text:
        return ""
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > limit:
        text = text[:limit].rstrip() + "…"
    return text


def build_readme(repos):
    buckets = {c: [] for c in CATEGORIES}
    for r in repos:
        buckets[classify(r)].append(r)

    for c in buckets:
        buckets[c].sort(key=lambda x: (-(x.get("stargazers_count") or 0), x["full_name"].lower()))

    out = [HEADER]
    out.append("## 目录\n")
    for c in CATEGORIES:
        if buckets[c]:
            out.append(f"- [{c}](#{slug(c)}) · {len(buckets[c])}")
    out.append("")

    for c in CATEGORIES:
        items = buckets[c]
        if not items:
            continue
        out.append(f"## {c}\n")
        for r in items:
            desc = one_line(r.get("description"))
            lang = r.get("language") or ""
            stars = r.get("stargazers_count") or 0
            flag = " 📦" if r.get("archived") else ""
            meta = " · ".join(x for x in [f"`{lang}`" if lang else "", f"⭐{stars}"] if x)
            line = f"- [{r['full_name']}]({r['html_url']}){flag}"
            if desc:
                line += f" — {desc}"
            line += f"  \n  <sub>{meta}</sub>"
            note = NOTES.get(r["full_name"])
            if note:
                line += f"  \n  > 备注：{one_line(note, 300)}"
            else:
                line += "  \n  > 备注：待补充"
            out.append(line)
        out.append("")

    now = datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%d %H:%M (UTC+8)")
    out.append(FOOTER.format(total=len(repos), ts=now))
    return "\n".join(out)


def main():
    repos = json.load(open(SRC_FILE, encoding="utf-8")) if SRC_FILE else fetch_starred()
    # 去掉 fork（保留归档，加 📦 标记）
    repos = [r for r in repos if not r.get("fork")]
    readme = build_readme(repos)
    with open(OUTPUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(readme)
    print(f"generated {OUTPUT}: {len(repos)} repos")


if __name__ == "__main__":
    main()
