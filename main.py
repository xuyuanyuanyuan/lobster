"""
main.py — 项目启动入口

⚠️ 当前为骨架模式：仅验证环境和模块导入，不执行真实交易。
"""

import os
import sys
from pathlib import Path

# 确保项目根目录在 Python 路径中
ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv
from loguru import logger

# 加载环境变量
env_file = ROOT / "lobster_app" / "configs" / ".env"
if env_file.exists():
    load_dotenv(env_file)
    logger.info(f"✅ 已加载配置文件：{env_file}")
else:
    logger.warning(f"⚠️ 未找到 .env 文件，使用默认配置。请复制 .env.example 并填入配置。")

# 安全检查
PAPER_TRADE_ONLY = os.getenv("PAPER_TRADE_ONLY", "true").lower() == "true"
if not PAPER_TRADE_ONLY:
    logger.error("🔴 PAPER_TRADE_ONLY 必须为 true，拒绝启动！")
    sys.exit(1)

logger.info("🦞 金融小龙虾 Agent 启动中...")
logger.info(f"   模式：{'📄 模拟盘' if PAPER_TRADE_ONLY else '🔴 真实交易（已禁用）'}")


def main():
    """主入口函数。"""
    from lobster_app.agents.lobster_agent import LobsterAgent
    from lobster_app.execution.paper_account import PaperAccount
    from lobster_app.risk.safety_guard import SafetyGuard

    # 初始化核心组件
    safety = SafetyGuard()
    account = PaperAccount(initial_cash=float(os.getenv("PAPER_INITIAL_CASH", "100000")))
    agent = LobsterAgent()

    # 打印账户快照
    logger.info(f"账户初始快照：{account.snapshot()}")

    # 运行一次（骨架模式）
    agent.run_once()

    logger.info("🦞 骨架模式运行完成！请开始填充各模块逻辑。")


if __name__ == "__main__":
    main()
