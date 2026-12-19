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
    "内容创作与媒体",
    "Android 应用",
    "自部署",
    "Agent 与编排",
    "Skill",
    "AI 技能与 MCP",
    "AI 模型与底层",
    "虚拟机与模拟器",
    "TV",
    "Office 与 PDF",
    "效率与知识管理",
    "命令行与系统工具",
    "浏览器与界面增强",
    "其他",
]

# ============ 2. 人工指定（优先级最高）============
# 新点的 Star 如果自动分类不准，在这里加一行即可
OVERRIDES = {
    # 自部署：档案（ai-personal-profile）中有实际部署/安装运行记录的项目
    # 证据：L-09/L-11 TrackFerry(NAS Docker)、L-21 mnemon(D 盘+web)、L-12 zlib、
    #       L-16 pinky、projects/index.md qfinder-cli(CLI-Anything)、
    #       recent-work-2026-12 AWEB 1.36.60
    "madrays/trackferry": "自部署",
    "mnemon-dev/mnemon": "自部署",
    "awebai/aweb": "自部署",
    "heartleo/zlib": "自部署",
    "DIYgod/pinky": "自部署",
    "HKUDS/CLI-Anything": "自部署",
    # Android 应用
    "RikkaApps/Shizuku": "Android 应用",
    "WWRJ3321/IRIDIS": "Android 应用",
    "suandqf/qingfeng-link": "Android 应用",
    "businiaoyo/paperfly-stage": "Android 应用",
    "jeagsdg/android-ad-cleaner-mobile": "Android 应用",
    "kalvsupu/disAD": "Android 应用",
    "gjczx123/zhihua": "Android 应用",
    "BryceWG/BiBi-Keyboard": "Android 应用",
    "dengxuezhao/TypeFree": "Android 应用",
    "kuafuai/andee": "Android 应用",
    "yz8023/Hassle-Kam-AI": "Android 应用",
    # Agent 与编排
    "godot-fun/gai": "Agent 与编排",
    "AstrBotDevs/AstrBot": "Agent 与编排",
    "cloveric/tarobird": "Agent 与编排",
    "huanyingtianhe/agents-chat": "Agent 与编排",
    "laoyudashu/voko": "Agent 与编排",
    "Sadami3066/Sora": "Agent 与编排",
    "oil-oil/oil-delegate": "Agent 与编排",
    "swjybky/deepwrite": "Agent 与编排",
    # AI 技能与 MCP
    "Sereneoned/wechat-readonly-mcp": "AI 技能与 MCP",
    "xpzouying/xiaohongshu-mcp": "AI 技能与 MCP",
    "SXP-Simon/Panache": "AI 技能与 MCP",
    # AI 模型与底层
    "alesha-pro/llm.asm": "AI 模型与底层",
    "beixiaocai/cface": "AI 模型与底层",
    "higekibaka/cot-lang-bench": "AI 模型与底层",
    # 效率与知识管理
    "jzhoucdt/DailyOS": "效率与知识管理",
    "zjqiangwudi/jiyi": "效率与知识管理",
    "LastKnightCoder/editor": "效率与知识管理",
    "kenanlian/obsidian-card-workspace": "效率与知识管理",
    "sjzy137/ClipLine": "效率与知识管理",
    "Eldonwyd/zhouyou-app": "效率与知识管理",
    "henjicc/say-it": "效率与知识管理",
    "huilygyc/PathNote": "效率与知识管理",
    "Huo0077/mathcanvas": "效率与知识管理",
    "dlsandy/Transub-Player": "效率与知识管理",
    "tangshimin/MuJing": "效率与知识管理",
    "holynova/gushi_namer": "效率与知识管理",
    "julyx10/lap": "效率与知识管理",
    "jark006/JarkViewer": "效率与知识管理",
    # 内容创作与媒体
    "TTDiang2/TT_AutoManga": "内容创作与媒体",
    "CzzzzzzJ/mdldm-maitian": "内容创作与媒体",
    "heygen-com/hyperframes": "内容创作与媒体",
    "hypit-ai/hypit": "内容创作与媒体",
    "shinyobjectz/raea": "内容创作与媒体",
    "FANzR-arch/zhemepai": "内容创作与媒体",
    "mrdoob/three.js": "内容创作与媒体",
    "JuneYaooo/rea-video": "内容创作与媒体",
    "m-bain/whisperX": "内容创作与媒体",
    "NEKOparapa/AiNiee": "内容创作与媒体",
    "famao-learning/textbook-animation-skill": "内容创作与媒体",
    "Jannchie/cartographer": "内容创作与媒体",
    "yuuranku/planet-simulation": "内容创作与媒体",
    "xikhar/pixelcore": "内容创作与媒体",
    "Allen-Lofy/GeoSketch": "内容创作与媒体",
    # 命令行与系统工具
    "xntj-ai/guiwei": "命令行与系统工具",
    "Peteroooooooo/remote-control": "命令行与系统工具",
    "jackwener/wx-cli-again": "命令行与系统工具",
    "beilunyang/openhongguo": "命令行与系统工具",
    "Oldcircle/geo-sleuth": "命令行与系统工具",
    "Kami958/WhoShitsonMyC": "命令行与系统工具",
    "zsh-cn/ghx": "命令行与系统工具",
    "hellzerg/optimizer": "命令行与系统工具",
    "Hypostasis-Cat/HypoMux": "命令行与系统工具",
    "ok-oldking/ok-use": "命令行与系统工具",
    # 虚拟机与模拟器
    "tiann/iDroid": "虚拟机与模拟器",
    "Cateners/tiny_container": "虚拟机与模拟器",
    "Lakr233/vphone-cli": "虚拟机与模拟器",
    "Nwflower/Reims-Go": "虚拟机与模拟器",
    "sohzm/winedroid": "虚拟机与模拟器",
    # 浏览器与界面增强
    "maboloshi/github-chinese": "浏览器与界面增强",
    # Office 与 PDF
    "Stirling-Tools/Stirling-PDF": "Office 与 PDF",
    "PaddlePaddle/PaddleOCR": "Office 与 PDF",
    "whdite/bdOffice": "Office 与 PDF",
    "iOfficeAI/OfficeCLI": "Office 与 PDF",
    "RQLuo/MixTeX-Latex-OCR": "Office 与 PDF",
    # Skill
    "HKUSTDial/Supervisor-Skills": "Skill",
    "virgiliojr94/book-to-skill": "Skill",
    "wshobson/agents": "Skill",
    # 其他
    "benilla-dev/benilla": "其他",
    "Martze96/iNilla": "其他",
}

# ============ 3. 备注（在这里填，README 会自动更新，支持 Markdown）============
# 格式：  "owner/name": "你的备注",
# 举例：  "mrdoob/three.js": "3D 渲染库，做网页三维用",
NOTES = {
    "aixtin/nyral": "跑在安卓手机上的个人 AI Agent，带长期记忆和自动浏览",
    "alesha-pro/llm.asm": "纯汇编在裸机显卡上跑大模型的实验项目",
    "Allen-Lofy/GeoSketch": "Swift 编写的地图地理速写工具",
    "AstrBotDevs/AstrBot": "接入多种聊天平台和模型的 AI 机器人开发框架",
    "ATIpiu/PiuLink-Community": "纯 Rust 跨平台远程桌面与游戏串流",
    "awebai/aweb": "AI Agent 通信协议：稳定身份、持久邮件与聊天、跨会话唤醒事件，可自托管",
    "beilunyang/openhongguo": "红果短剧的非官方 SDK，支持多端和命令行",
    "beixiaocai/cface": "人脸检测、识别、活体检测与属性分析框架",
    "benilla-dev/benilla": "用 Rust 从零重写的魔兽世界 1.12.1 客户端",
    "BryceWG/BiBi-Keyboard": "安卓上的语音输入法键盘，支持大模型与语音识别",
    "businiaoyo/paperfly-stage": "安卓平板多任务工作台，可同时操作多个应用",
    "Cateners/tiny_container": "在安卓上点一下就运行 Debian 13 桌面环境",
    "cloveric/tarobird": "自托管 AI 开发工作台，聊天窗口调度终端 Agent，手机可接任务",
    "CzzzzzzJ/mdldm-maitian": "自媒体多平台发布与数据监控中控",
    "dengxuezhao/TypeFree": "安卓 AI 语音加拼音双引擎输入法",
    "DIYgod/pinky": "让 AI 在用户监督下操作 iPhone / Android 手机",
    "dlsandy/Transub-Player": "双字幕同步显示的 Windows 视频播放器",
    "Eldonwyd/zhouyou-app": "一站式旅游工具，AI 做攻略、地图联动与足迹记录",
    "famao-learning/textbook-animation-skill": "把好书金句做成唯美短视频的课本动画技能，含 Three.js 模板与素材",
    "FANzR-arch/zhemepai": "哲么拍：AI 运镜词典，105 个运镜演示与提示词",
    "gjczx123/zhihua": "本地优先的安卓记账 App，通知识别消费并提醒冷静付款",
    "godot-fun/gai": "用 Godot 游戏引擎做的 AI 编程 Agent，界面由 GPU 绘制，可读代码改代码",
    "h42sr92nk8-cmyk/mnemo-design-vault-site": "Mnemo Design Vault 演示站与 Agent 快速上手",
    "heartleo/zlib": "电子书下载，推送至微信读书",
    "hellzerg/optimizer": "Windows 系统优化工具",
    "henjicc/say-it": "开源 AI 语音工具：离线听写润色、悬浮球、选区改写、字幕校对",
    "heygen-com/hyperframes": "写HTML，渲染MP4",
    "higekibaka/cot-lang-bench": "中英文思维链（CoT）双语双盲 benchmark",
    "HKUDS/CLI-Anything": "让各种软件变成 AI Agent 可直接调用的命令行工具",
    "HKUDS/Game-Anything": "用 Agent 玩游戏、边玩边学",
    "HKUDS/PhoneGo": "手机上的个人 AI Agent",
    "HKUSTDial/Supervisor-Skills": "把科研指导经验做成 AI 技能，辅助选题到投稿",
    "holynova/gushi_namer": "从古诗词中取中文名的起名工具",
    "huanyingtianhe/agents-chat": "多 AI Agent 协作编排平台，可接入 Claude Code、Codex 等",
    "huaotem-bot/GeZi-downloader": "鸽子下载：Windows 四网盘下载器，免转存直链",
    "huilygyc/PathNote": "Windows 文件路径原位括号备注助手，路径保持纯英文不变",
    "Huo0077/mathcanvas": "AI 原生多端工作台：2D/3D 几何、高数、数字电路 EDA、财务图表与 CAD",
    "hypit-ai/hypit": "用 AI Agent 复刻爆款视频",
    "Hypostasis-Cat/HypoMux": "Windows 多网卡聚合与网络加速工具",
    "iOfficeAI/OfficeCLI": "为 AI 设计的 Office 套件命令行工具",
    "itorr/nbnhhsh": "把拼音首字母缩写翻译成人话的工具",
    "jackwener/OpenCLI": "把任意网站变成 CLI，自动化已登录的 Chrome",
    "jackwener/wx-cli-again": "本地查询、解密和导出微信数据的命令行工具",
    "Jannchie/cartographer": "从一颗种子生成完整虚构世界地图，含地形气候与城镇街道规划",
    "jark006/JarkViewer": "支持 AVIF、HEIC 等新格式的快速看图软件",
    "jeagsdg/android-ad-cleaner-mobile": "免 Root 的安卓广告清理工具，自动跳过开屏广告",
    "julyx10/lap": "离线优先的本地大图库照片管理器",
    "JuneYaooo/rea-video": "逐镜头逆向视频并给出复刻方法的工具",
    "jzhoucdt/DailyOS": "自托管的日程、待办、习惯与专注工作台，支持 MCP",
    "kalvsupu/disAD": "免 Root 的安卓开屏广告拦截工具",
    "Kami958/WhoShitsonMyC": "磁盘空间变化对比轻量工具",
    "kenanlian/obsidian-card-workspace": "Obsidian 卡片式工作区插件",
    "kuafuai/andee": "在手机或 Mac 上像人一样操作任意 App 的 Agent",
    "Lakr233/vphone-cli": "在苹果芯片 Mac 上运行虚拟 iPhone 的命令行工具",
    "laoyudashu/voko": "本地优先的 Agent 通信网关，支持 A2A、MCP 和加密消息",
    "LastKnightCoder/editor": "所见即所得的 Markdown 编辑器",
    "LastKnightCoder/tau": "本地优先的个人知识工作台：Markdown、白板、数据库与 AI",
    "Legender134/desktop-companion": "Windows 桌面宠物，可切换多只并互动",
    "liebridunin1973/meshmuse": "Blender 的 AI 助手与 MCP 桥",
    "m-bain/whisperX": "WhisperX 语音识别，支持词级时间戳",
    "maboloshi/github-chinese": "GitHub 界面汉化用户脚本",
    "madrays/trackferry": "小爱点歌，优先播放飞牛曲库",
    "Martze96/iNilla": "可侧载到 iOS 17+ 的魔兽世界 1.12.1 客户端",
    "memstechtips/Winhance": "Windows 系统优化与个性化工具",
    "mnemon-dev/mnemon": "由大模型监督的 AI Agent 图结构长期记忆",
    "mrdoob/three.js": "JavaScript 三维图形库",
    "NEKOparapa/AiNiee": "AI 多模态翻译，支持游戏、文档、字幕、漫画、音视频",
    "Nwflower/Reims-Go": "在 Windows 上运行 GPU 加速的 macOS 虚拟机",
    "oil-oil/oil-delegate": "把任务自动分派给合适的命令行 AI Agent",
    "ok-oldking/ok-use": "比内置 computer use 更便宜快的方案，支持 UAC",
    "Oldcircle/geo-sleuth": "从照片推断拍摄地点的 AI 技能，支持 Claude Code 等",
    "PaddlePaddle/PaddleOCR": "把 PDF / 图片文档转成结构化数据的 OCR 工具",
    "panzih/carton": "纸盒：在安卓手机上点击运行 Debian 13 桌面",
    "Perhaps-man/Her-Android": "手机上的 AI 编程工作区，带移动 IDE 和 Linux 终端",
    "Peteroooooooo/remote-control": "免账号跨平台远程桌面、终端与 AI Agent",
    "pppscn/SmsForwarder": "安卓短信转发器，按规则转发到钉钉等",
    "public-apis/public-apis": "免费公开 API 的汇总清单",
    "RikkaApps/Shizuku": "让普通 App 直接调用 adb/root 系统 API",
    "RQLuo/MixTeX-Latex-OCR": "多模态 LaTeX、中英文与表格 OCR，CPU 本地离线推理",
    "ruvnet/RuView": "用普通 WiFi 信号感知空间、监测呼吸心跳和在室状态，无需摄像头",
    "Sadami3066/Sora": "把 Agent 装进所有设备，跨设备个人超级助手",
    "Sereneoned/wechat-readonly-mcp": "微信只读数据的 MCP 接口",
    "setube/github-chinese": "GitHub 界面繁简中文翻译浏览器扩展",
    "sherlock-project/sherlock": "按用户名跨社交平台查账号的工具",
    "shinyobjectz/raea": "Render Anything Engine：让 AI 生成视频、动画等",
    "sjzy137/ClipLine": "Windows 剪贴板、文件暂存与便签工具",
    "sohzm/winedroid": "在网页、Linux、macOS、Windows 上运行安卓应用",
    "stablyai/orca": "用自己的订阅账号运行一批 AI bot",
    "Stirling-Tools/Stirling-PDF": "功能齐全的 PDF 处理应用，可自托管",
    "suandqf/qingfeng-link": "免 root 免电脑开启 adb tcpip 5555",
    "swjybky/deepwrite": "专注长文写作的 AI 智能体",
    "SXP-Simon/Panache": "通过本地 MCP 生成手写风格页面并导出",
    "tangshimin/MuJing": "通过影视真实语境学英语单词的 App",
    "thtbee/nectarlink": "把安卓手机和电脑连成一体，本地加密、免账号",
    "Thuncle/awesome-stars": "本仓库：按用途自动分类星标并生成备注",
    "tiann/iDroid": "打开应用就像进入 iOS 环境",
    "trycua/cua": "开源 computer-use 驱动与跨系统沙箱",
    "TTDiang2/TT_AutoManga": "从想法到成品漫画页：分镜、AI 绘图、版面排版与竖排文字",
    "virgiliojr94/book-to-skill": "把书籍文档转成可按需加载的 Agent Skills",
    "whdite/bdOffice": "大狗 Office：开源 AI 办公套件，一个窗口编辑 Word/Excel/PPT/PDF",
    "WhiteMinds/LiveAutoRecord": "基于 Electron 的多平台直播自动录制软件",
    "wrong-nebula/sculta": "1.2 MB 纯 Rust 3D 建模引擎，面向 AI Agent",
    "wshobson/agents": "Claude Code / Codex 的插件、Agent 与技能集",
    "wuyhong715/rikkahub-agent-pure": "长期运行不中断的安卓 AI Agent",
    "WWRJ3321/IRIDIS": "在安卓手机上本地运行 AI 的一站式平台",
    "xikhar/pixelcore": "用于生成像素画游戏与动画的 Agent Skill",
    "xntj-ai/guiwei": "归位：本地 AI 文件自动整理，改名归类建索引",
    "xpzouying/xiaohongshu-mcp": "小红书的 MCP 接口，供 AI 助手操作",
    "YDusitMatter/S33D": "本地运行的 3D CAD 软件，面向 3D 打印",
    "yeshimei/bz": "日记、备忘、收藏、番茄钟、AI 知识库等一体的个人工具",
    "yuuranku/planet-simulation": "离线架空世界生成器，推演地形、气候与文明历史",
    "yz8023/Hassle-Kam-AI": "哈苏 XPAN 与 X2D II 摄影应用的简体中文汉化版",
    "zheznanohana/nekodrop": "用笔记本自带网卡在 Windows 上收发 AirDrop",
    "ziyuanhuishequ/release-downloader": "批量下载归档 GitHub Release 的桌面工具和浏览器扩展",
    "zjqiangwudi/jiyi": "熟人小圈子用的自托管徒步轨迹与照片手记 App",
    "zsh-cn/ghx": "GitHub 加速工具",
}

# ============ 备注补充：可用平台 ============
# 顺序：安卓 / iOS / Windows / Linux / Mac / 容器部署 / 网页在线 / 扩展
#       + CLI工具 / 自己部署 / 硬件嵌入式
# 自部署分类里的项目统一补 NAS 标签
PLATFORMS = {
    "ATIpiu/PiuLink-Community": ["安卓", "iOS", "Windows", "Linux", "Mac"],
    "Allen-Lofy/GeoSketch": ["iOS", "Mac"],
    "AstrBotDevs/AstrBot": ["Windows", "Linux", "Mac", "容器部署", "网页在线"],
    "BryceWG/BiBi-Keyboard": ["安卓"],
    "Cateners/tiny_container": ["安卓", "容器部署"],
    "CzzzzzzJ/mdldm-maitian": ["网页在线", "扩展"],
    "DIYgod/pinky": ["安卓", "iOS", "Windows", "Linux", "Mac", "自己部署"],
    "Eldonwyd/zhouyou-app": ["安卓", "iOS", "Windows", "Linux", "Mac", "网页在线"],
    "FANzR-arch/zhemepai": ["网页在线"],
    "HKUDS/CLI-Anything": ["Windows", "Linux", "Mac", "CLI工具", "自己部署"],
    "HKUDS/Game-Anything": ["网页在线"],
    "HKUDS/PhoneGo": ["安卓", "iOS"],
    "HKUSTDial/Supervisor-Skills": ["Windows", "Linux", "Mac", "CLI工具"],
    "Huo0077/mathcanvas": ["Windows", "安卓", "网页在线"],
    "Hypostasis-Cat/HypoMux": ["Windows"],
    "Jannchie/cartographer": ["网页在线"],
    "JuneYaooo/rea-video": ["Windows", "Linux", "Mac", "CLI工具"],
    "Kami958/WhoShitsonMyC": ["Windows"],
    "Lakr233/vphone-cli": ["Mac", "CLI工具"],
    "LastKnightCoder/editor": ["Windows", "Linux", "Mac"],
    "LastKnightCoder/tau": ["Windows", "Linux", "Mac"],
    "Legender134/desktop-companion": ["Windows"],
    "Martze96/iNilla": ["iOS"],
    "NEKOparapa/AiNiee": ["Windows", "Linux", "Mac"],
    "Nwflower/Reims-Go": ["Windows"],
    "Oldcircle/geo-sleuth": ["Windows", "Linux", "Mac", "CLI工具"],
    "PaddlePaddle/PaddleOCR": ["Windows", "Linux", "Mac", "CLI工具"],
    "Perhaps-man/Her-Android": ["安卓"],
    "Peteroooooooo/remote-control": ["安卓", "iOS", "Windows", "Linux", "Mac"],
    "RQLuo/MixTeX-Latex-OCR": ["Windows"],
    "RikkaApps/Shizuku": ["安卓", "自己部署"],
    "SXP-Simon/Panache": ["Windows", "Linux", "Mac", "CLI工具"],
    "Sadami3066/Sora": ["安卓", "iOS", "Windows", "Linux", "Mac"],
    "Sereneoned/wechat-readonly-mcp": ["Windows", "Linux", "Mac", "CLI工具"],
    "Stirling-Tools/Stirling-PDF": ["容器部署", "网页在线"],
    "TTDiang2/TT_AutoManga": ["Windows", "Linux", "Mac", "容器部署", "网页在线"],
    "Thuncle/awesome-stars": ["网页在线"],
    "WWRJ3321/IRIDIS": ["安卓", "自己部署"],
    "WhiteMinds/LiveAutoRecord": ["Windows", "Linux", "Mac"],
    "YDusitMatter/S33D": ["Windows", "Linux", "Mac"],
    "aixtin/nyral": ["安卓"],
    "alesha-pro/llm.asm": ["Linux", "CLI工具"],
    "awebai/aweb": ["Windows", "Linux", "Mac", "CLI工具", "自己部署"],
    "beilunyang/openhongguo": ["安卓", "iOS", "Windows", "Linux", "Mac", "CLI工具"],
    "beixiaocai/cface": ["Windows", "Linux", "Mac", "CLI工具"],
    "benilla-dev/benilla": ["Windows", "Linux", "Mac"],
    "businiaoyo/paperfly-stage": ["安卓"],
    "cloveric/tarobird": ["安卓", "iOS", "Windows", "Linux", "Mac", "容器部署"],
    "dengxuezhao/TypeFree": ["安卓"],
    "dlsandy/Transub-Player": ["Windows"],
    "famao-learning/textbook-animation-skill": ["网页在线"],
    "gjczx123/zhihua": ["安卓"],
    "godot-fun/gai": ["Windows", "Linux", "Mac", "CLI工具"],
    "h42sr92nk8-cmyk/mnemo-design-vault-site": ["Windows", "网页在线"],
    "heartleo/zlib": ["Windows", "Linux", "Mac", "CLI工具", "自己部署"],
    "hellzerg/optimizer": ["Windows"],
    "henjicc/say-it": ["Windows", "Mac"],
    "heygen-com/hyperframes": ["Windows", "Linux", "Mac", "网页在线"],
    "higekibaka/cot-lang-bench": ["Linux", "CLI工具"],
    "holynova/gushi_namer": ["网页在线"],
    "huanyingtianhe/agents-chat": ["Windows", "Linux", "Mac", "网页在线"],
    "huaotem-bot/GeZi-downloader": ["Windows"],
    "huilygyc/PathNote": ["Windows"],
    "hypit-ai/hypit": ["网页在线", "CLI工具"],
    "iOfficeAI/OfficeCLI": ["Windows", "Linux", "Mac", "CLI工具"],
    "itorr/nbnhhsh": ["扩展"],
    "jackwener/OpenCLI": ["Windows", "Linux", "Mac", "扩展", "CLI工具"],
    "jackwener/wx-cli-again": ["Windows", "Linux", "Mac", "CLI工具"],
    "jark006/JarkViewer": ["Windows", "Linux", "Mac"],
    "jeagsdg/android-ad-cleaner-mobile": ["安卓"],
    "julyx10/lap": ["Windows", "Linux", "Mac"],
    "jzhoucdt/DailyOS": ["Windows", "Linux", "Mac", "容器部署", "网页在线"],
    "kalvsupu/disAD": ["安卓"],
    "kenanlian/obsidian-card-workspace": ["Windows", "Linux", "Mac", "扩展"],
    "kuafuai/andee": ["安卓", "iOS", "Mac"],
    "laoyudashu/voko": ["Windows", "Linux", "Mac", "CLI工具"],
    "liebridunin1973/meshmuse": ["Windows", "Linux", "Mac", "扩展"],
    "m-bain/whisperX": ["Windows", "Linux", "Mac", "CLI工具"],
    "maboloshi/github-chinese": ["扩展"],
    "madrays/trackferry": ["Linux", "NAS", "自己部署"],
    "memstechtips/Winhance": ["Windows"],
    "mnemon-dev/mnemon": ["Windows", "Linux", "Mac", "CLI工具", "自己部署"],
    "mrdoob/three.js": ["网页在线"],
    "oil-oil/oil-delegate": ["Windows", "Linux", "Mac", "CLI工具"],
    "ok-oldking/ok-use": ["Windows"],
    "panzih/carton": ["安卓"],
    "pppscn/SmsForwarder": ["安卓"],
    "public-apis/public-apis": ["网页在线"],
    "ruvnet/RuView": ["Linux", "CLI工具", "硬件/嵌入式"],
    "setube/github-chinese": ["扩展"],
    "sherlock-project/sherlock": ["Windows", "Linux", "Mac", "CLI工具"],
    "shinyobjectz/raea": ["Windows", "Linux", "Mac"],
    "sjzy137/ClipLine": ["Windows"],
    "sohzm/winedroid": ["Windows", "Linux", "Mac", "网页在线"],
    "stablyai/orca": ["安卓", "iOS", "Windows", "Linux", "Mac", "CLI工具"],
    "suandqf/qingfeng-link": ["安卓", "Windows", "Linux", "Mac", "CLI工具"],
    "swjybky/deepwrite": ["Windows", "Linux", "Mac", "CLI工具"],
    "tangshimin/MuJing": ["Windows", "Linux", "Mac"],
    "thtbee/nectarlink": ["安卓", "Windows", "Linux", "Mac"],
    "tiann/iDroid": ["安卓", "iOS"],
    "trycua/cua": ["Windows", "Linux", "Mac", "容器部署"],
    "virgiliojr94/book-to-skill": ["Windows", "Linux", "Mac", "CLI工具"],
    "whdite/bdOffice": ["安卓", "Windows"],
    "wrong-nebula/sculta": ["Windows", "Linux", "Mac", "CLI工具"],
    "wshobson/agents": ["扩展", "CLI工具"],
    "wuyhong715/rikkahub-agent-pure": ["安卓"],
    "xikhar/pixelcore": ["Windows", "Linux", "Mac", "CLI工具"],
    "xntj-ai/guiwei": ["Windows", "Linux", "Mac", "CLI工具"],
    "xpzouying/xiaohongshu-mcp": ["Windows", "Linux", "Mac", "CLI工具", "容器部署"],
    "yeshimei/bz": ["Windows", "Linux", "Mac", "扩展"],
    "yuuranku/planet-simulation": ["Windows", "安卓", "Linux", "Mac"],
    "yz8023/Hassle-Kam-AI": ["安卓"],
    "zheznanohana/nekodrop": ["Windows"],
    "ziyuanhuishequ/release-downloader": ["Windows", "Linux", "Mac", "扩展"],
    "zjqiangwudi/jiyi": ["安卓", "iOS", "容器部署"],
    "zsh-cn/ghx": ["Windows", "Linux", "Mac", "CLI工具"],
}
# ============ 4. 关键词规则（按顺序匹配，先命中先归类）============
# 匹配范围：仓库名 + 描述 + topics + 语言（全部小写后做子串匹配）
# 注：Office 与 PDF / Skill / 自部署 三类靠 OVERRIDES 精确指定，不放宽泛关键词，避免误伤
# 「自部署」只放档案里有实际部署记录的项目，不按“能否自托管”自动归类
RULES = [
    ("内容创作与媒体", [
        "自媒体", "抖音", "小红书", "bilibili", "youtube", "字幕", "subtitle",
        "播放器", "video-player", "剪辑", "视频号", "音乐", "music", "点歌",
        "comic", "manga", "漫画", "storyboard", "podcast", "直播录制",
        "ai-art", "image-generation", "text-to-image", "voice-clone", "配音",
    ]),
    ("Android 应用", [
        "android", "apk", "jetpack", "android-app", "无障碍", "accessibility",
        "xposed", "magisk", "lsposed", "安卓",
    ]),
    ("TV", [
        "android-tv", "smart-tv", "tvos", "tv-box", "google-tv", "iptv",
        "chromecast", "投屏", "电视盒子", "电视版", "智能电视", "tv版",
    ]),
    ("浏览器与界面增强", [
        "userscript", "油猴", "tampermonkey", "violentmonkey", "greasyfork",
        "chrome-extension", "browser-extension", "汉化", "浏览器插件",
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
        "scraper", "crawler", "爬虫", "sdk", "osint",
        "proxy", "代理", "文件管理",
    ]),
]

HEADER = """# ⭐ Thuncle 的星标收藏

按**用途**分类整理（不是按编程语言），每个项目只出现在一个分类下。
由 GitHub Actions 每天自动同步，分类与功能规则见 [`scripts/classify.py`](scripts/classify.py)。
每个项目下方有「功能」和「平台」两行，分别由 `NOTES` 和 `PLATFORMS` 控制。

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
                line += f"  \n  > 功能：{one_line(note, 300)}"
            else:
                line += "  \n  > 功能：待补充"
            plats = PLATFORMS.get(r["full_name"])
            if plats:
                line += "  \n  > 平台：" + " / ".join(plats)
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
