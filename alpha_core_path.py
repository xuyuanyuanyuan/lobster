"""
alpha_core_path.py — 将 alpha_core 注册到 Python 路径

在需要使用 alpha_arena 的任何地方，先 import 此模块即可。

用法：
    import alpha_core_path  # noqa
    from alpha_arena.data import DataService
    from alpha_arena.strategies import StrategyLibrary
"""

import sys
from pathlib import Path

# D:\lobster_agent\alpha_core
_ALPHA_CORE_DIR = Path(__file__).parent / "alpha_core"

if str(_ALPHA_CORE_DIR) not in sys.path:
    sys.path.insert(0, str(_ALPHA_CORE_DIR))
