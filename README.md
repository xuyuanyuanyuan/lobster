# 🦞 金融小龙虾 Agent

> 以 LLM 为综合决策引擎的智能量化交易 Agent 框架

## ⚠️ 安全声明

**当前版本仅支持模拟盘，严禁接入真实交易账户。**  
`PAPER_TRADE_ONLY = True` 为硬编码安全开关，不得修改。

---

## 项目结构

```
lobster_agent/
├── alpha_core/          # 底层量化仓库（预留，后续接入）
├── lobster_app/         # 龙虾 Agent 核心逻辑
│   ├── agents/          # LLM Agent 决策入口
│   ├── data_pipeline/   # 信息获取模块（行情、新闻、财报）
│   ├── skills/          # 交易 Skill（下单/撤单/查仓）
│   ├── decision/        # 决策引擎（策略评估、信号生成）
│   ├── risk/            # 安全模块（风控、熔断、仓位限制）
│   ├── execution/       # 模拟盘执行（虚拟账户、撮合引擎）
│   ├── push/            # 微信推送模块
│   ├── logs/            # 运行日志（git ignore）
│   ├── configs/         # 配置文件
│   └── prompts/         # LLM Prompt 模板
├── .codebuddy/          # CodeBuddy AI 规则配置
├── .venv/               # 独立 Python 虚拟环境
├── requirements.txt
├── CODEBUDDY.md
└── README.md
```

---

## 快速开始

```powershell
# 1. 激活虚拟环境
D:\lobster_agent\.venv\Scripts\Activate.ps1

# 2. 安装依赖
pip install -r requirements.txt

# 3. 复制配置模板
Copy-Item lobster_app\configs\.env.example lobster_app\configs\.env
# 编辑 .env 填入你的 API Key

# 4. 运行（模拟盘）
python main.py
```

---

## 模块说明

| 模块 | 目录 | 状态 |
|------|------|------|
| LLM Agent 决策引擎 | `agents/` | 🚧 开发中 |
| 信息获取 | `data_pipeline/` | 🚧 开发中 |
| 交易 Skill | `skills/` | 🚧 开发中 |
| 决策模块 | `decision/` | 🚧 开发中 |
| 风控安全 | `risk/` | 🚧 开发中 |
| 模拟盘执行 | `execution/` | 🚧 开发中 |
| 微信推送 | `push/` | 🚧 开发中 |
| 底层量化库 | `alpha_core/` | 📦 预留 |

---

## 开发规范

- 所有交易操作必须通过 `risk/` 安全校验
- 禁止在 `execution/` 之外直接调用任何真实经纪商 API
- LLM 输出必须经过结构化解析，不得直接 eval 执行
- 日志记录所有决策链路，便于回溯

---

*Made with 🦞 by Lobster Agent Team*
