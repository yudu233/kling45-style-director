# 可灵 4.5 画风导演（`kling45-style-director`）

[![CI](https://github.com/yudu233/kling45-style-director/actions/workflows/ci.yml/badge.svg)](https://github.com/yudu233/kling45-style-director/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Styles: 50](https://img.shields.io/badge/Animation%20Styles-50%20Curated-orange)](styles/index.yaml)

一套面向 **可灵 4.5 Preview（Kling 4.5 Preview）** 的 **50 强纯风格化动画画风库与 3–45 秒视频导演 Agent Skill**（MIT 开源，兼容可灵原生端、OiiOii、LibTV 等平台，适用于 Claude Code、Codex、Antigravity 等支持 Agent Skills 的宿主）。

> **独立第三方声明**：本项目为社区创作者基于实测工作流原创构建并开源的独立提示词工程 Skill，与可灵 Kling AI 及任何动画工作室无官方隶属关系。本 Skill 仅提供审美选型、导演分镜编写与本地文本校验，不包含自动调用生成接口、上传素材或扣费操作。

---

## 50 强纯风格化动画图鉴一览（零真人写实）

聚焦纯风格化动画，覆盖 6 大美学门类共 **50 种高区分度动画风格**（`S01–S50`），统一按 `16:9` 样片验色：

### 上篇（`S01–S25`｜日系番剧与名导 · 国漫与东方美学 · 2.5D 与风格化 3D）
![50 强动画风格图鉴上篇 01-25](assets/styles-grid-01-25.jpg)

### 下篇（`S26–S50`｜风格化 3D · 欧美经典卡通漫画 · 绘本与艺术插画 · 手作定格与像素）
![50 强动画风格图鉴下篇 26-50](assets/styles-grid-26-50.jpg)

---

## 核心特性

- **50 种风格双层命名体系（`styles/`）**：对外检索与图鉴保留直观经典原名（如「吉卜力 / 宫崎骏治愈水粉风」「蜘蛛侠平行宇宙美漫网点」「韦斯·安德森毛毡定格」），底层首帧与视频模板全部自动降维为「形 · 色 · 质 · 动」纯光学材质描述，既一秒看懂又大幅降低版权误拦。
- **7 套解耦导演运镜引擎 × 5 大分镜范式（`engines/`）**：把「画面材质（皮囊）」与「运镜动力学（灵魂）」彻底解耦，区分**高张力动作轨道**与**治愈呼吸感轨道**，支持零站桩贴身肉搏、45 秒非遗跨材质一镜到底穿越、12fps 强节拍踩点、硬规则冷面喜剧等 7 种核心拍法自由跨界组合。
- **原创版权脱敏与 16 条实测防翻车红线（`references/`）**：内置五类高危词光学转译表、「现代场所 × 爆破」共现风控解耦、3 步二分拒审排雷 SOP、双人全身落地同框防畸变铁律、上下结构综合参考图拼法，以及多平台生图模型能力对照。
- **8 大原创爆款叙事骨架 + 3 份完整范例（`viral-cases/` & `examples/`）**：直接关联 `S01–S50` 风格编号，覆盖高燃对决、打工人喜剧、非遗穿越、万物拟人踩点、诗意流变与古卷马战，开箱即可换题材原创翻拍。
- **零第三方依赖 Python 本地工具链（`scripts/` & `tests/`）**：仅用 Python 3.10+ 标准库，离线可用——自带 50 强风格检索器、基于 16 条红线的提示词自动体检工具（Lint）、仓库完整性校验与自动化单元测试。

---

## 安装方式

> 请**整包安装**，保留 `styles/`、`engines/`、`references/`、`viral-cases/` 与 `scripts/` 目录；仅复制单个 `SKILL.md` 将缺失按需加载的 50 风格资产与本地校验能力。

### 方式一：Skills CLI 一键安装（推荐）

```bash
npx skills add yudu233/kling45-style-director -g -y
```

### 方式二：手动克隆到全局 Skills 目录

```bash
git clone https://github.com/yudu233/kling45-style-director.git ~/.agents/skills/kling45-style-director
```

*(如使用 Claude Code / Codex / Antigravity 等宿主，确保目录结构为 `<skills-dir>/kling45-style-director/SKILL.md`，不要多套一层父目录。)*

---

## 快速开始

安装后直接在对话中发起创作委托：

- **只给一句脑洞（触发首轮智能推荐）**：
  > 「用 `kling45-style-director` 帮我想个 45 秒的深夜便利店治愈小故事，先推荐画风和拍法。」
- **直接点名风格一步出全套词**：
  > 「用 `kling45-style-director`，风格选 `S15` 硬派古卷连环画重墨国漫，写一个 45 秒《关羽 vs 项羽》高速冷兵器对决，给我已脱敏的首帧生图词和可灵 4.5 视频分镜词。」
- **套爆款骨架换题材**：
  > 「按 `VC-007` 东方非遗跨材质穿越骨架，主角换成一只追发光圆月的小黑猫，给我 45 秒一镜到底提示词。」
- **首帧实图校准或局部返工**：
  > 「首帧图生成好了（附截图），按实图衣服和朝向帮我校准视频词，并把第 18–24 秒改成更干脆的近景拆招。」

---

## 本地零依赖命令行工具（Python 3.10+）

```bash
# 1. 检索 50 强风格（支持关键词、分类 A-F、能量档位或精准 ID）
python3 scripts/search_style.py --query 赛博
python3 scripts/search_style.py --category F
python3 scripts/search_style.py --id S22

# 2. 对生成的首帧或视频提示词做本地红线与脱敏体检
python3 scripts/lint_prompt.py --file examples/02-comic-halftone-commute-30s.md --mode video --style S22

# 3. 校验整包 YAML、50 风格编号与爆款库引用完整性
python3 scripts/validate_skill.py

# 4. 运行全部单元测试
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s tests -v
```

---

## 目录结构

```text
kling45-style-director/
├── SKILL.md                                    # 主入口：双层命名、交付边界路由、5 步导演流、16 条硬红线
├── README.md                                   # 项目说明与 5×5 双图鉴首屏预览
├── LICENSE                                     # MIT 开源协议
├── agents/openai.yaml                          # 跨宿主 Agent 元数据配置
├── assets/
│   ├── styles-grid-01-25.jpg                   # 50 强动画风格图鉴 5×5 上篇（S01–S25）
│   └── styles-grid-26-50.jpg                   # 50 强动画风格图鉴 5×5 下篇（S26–S50）
├── styles/
│   ├── index.yaml                              # 50 强轻量总索引（S01–S50）
│   └── packs/                                  # 6 大美学门类风格包（A–F，按需只读 1 份）
├── engines/
│   └── camera-pacing-engines.md                # 双轨演出力学 + 7 套导演引擎 + 5 大分镜范式
├── references/
│   ├── compliance-visual-translation.md        # 纯光学脱敏、五类转译、共现风控与 3 步二分排雷 SOP
│   └── kling45-guardrails.md                   # 去否定词词典、16 条实测硬红线、生图模型映射与 480p 返工表
├── viral-cases/
│   ├── index.yaml                              # 8 大原创爆款骨架索引
│   ├── TEMPLATE.yaml                           # 新增爆款拆解模板
│   └── cases-v1.yaml                           # 8 大原创爆款叙事骨架库
├── examples/                                   # 3 份纯原创高水准交付范例（均已通过本地 lint 检验）
├── scripts/                                    # 零第三方依赖 Python 工具链（解析/检索/体检/校验）
└── tests/                                      # 自动化单元测试集（配套 GitHub Actions CI）
```

## 开源许可

本项目采用 [MIT License](LICENSE) 开源，欢迎自由学习、二次扩展与分享。
