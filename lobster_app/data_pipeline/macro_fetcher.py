"""
macro_fetcher.py - 宏观数据获取模块

职责：
- 获取宏观经济指标（GDP、CPI、PMI、社融等）
- 支持多数据源抽象（akshare / 国家统计局 / 自定义）
- 无 API 时返回 Mock 数据

输出：MacroCollection (见 schemas.py)
"""

from datetime import date, datetime
from typing import Optional
from loguru import logger

from .schemas import (
    MacroCollection,
    MacroIndicator,
    FetcherConfig,
    FetcherResult,
)


class BaseMacroFetcher:
    """宏观数据获取器基类"""
    
    def get_indicators(
        self,
        indicator_names: Optional[list[str]] = None,
        periods: Optional[list[str]] = None
    ) -> MacroCollection:
        """
        获取宏观指标
        
        Args:
            indicator_names: 指标名称列表，如 ["GDP", "CPI", "PMI"]
            periods: 周期列表，如 ["2025Q1", "2024Q4"]
            
        Returns:
            MacroCollection: 宏观指标集合
        """
        raise NotImplementedError


class AkshareMacroFetcher(BaseMacroFetcher):
    """Akshare 宏观数据获取器（待实现）"""
    
    def __init__(self):
        self.source_name = "akshare"
        logger.warning("AkshareMacroFetcher 尚未实现，当前使用 Mock 数据")
    
    def get_indicators(
        self,
        indicator_names: Optional[list[str]] = None,
        periods: Optional[list[str]] = None
    ) -> MacroCollection:
        # TODO: 未来实现
        # import akshare as ak
        # gdp_df = ak.macro_china_gdp()  # GDP
        # cpi_df = ak.macro_china_cpi()  # CPI
        raise NotImplementedError("等待接入 akshare 宏观 API")


class MockMacroFetcher(BaseMacroFetcher):
    """Mock 宏观数据获取器（测试用）"""
    
    # 默认关注的宏观指标
    DEFAULT_INDICATORS = [
        "GDP",         # 国内生产总值
        "CPI",         # 消费者价格指数
        "PPI",         # 生产者价格指数
        "PMI",         # 采购经理指数
        "M2",          # 货币供应量
        "社融",        # 社会融资规模
        "固定资产投资", # 固定资产投资
    ]
    
    def __init__(self, mock_level: str = "minimal"):
        self.source_name = "mock"
        self.mock_level = mock_level
    
    def get_indicators(
        self,
        indicator_names: Optional[list[str]] = None,
        periods: Optional[list[str]] = None
    ) -> MacroCollection:
        """生成 Mock 宏观数据"""
        
        if indicator_names is None:
            indicator_names = self.DEFAULT_INDICATORS
        
        import random
        
        indicators = []
        
        # Mock 数据模板
        mock_data = {
            "GDP": {
                "name": "国内生产总值(GDP)",
                "unit": "万亿元",
                "base_value": 126.0,  # 2024年约126万亿
                "yoy_range": (4.5, 5.5),
                "mom_range": None,
            },
            "CPI": {
                "name": "消费者价格指数(CPI)",
                "unit": "%",
                "base_value": 2.1,  # 2.1% 同比
                "yoy_range": (1.5, 3.0),
                "mom_range": (-0.2, 0.5),
            },
            "PPI": {
                "name": "生产者价格指数(PPI)",
                "unit": "%",
                "base_value": -1.8,
                "yoy_range": (-3.0, 0),
                "mom_range": (-0.5, 0.3),
            },
            "PMI": {
                "name": "制造业采购经理指数(PMI)",
                "unit": "",
                "base_value": 50.8,
                "yoy_range": None,
                "mom_range": (49.5, 51.5),
            },
            "M2": {
                "name": "货币供应量M2",
                "unit": "万亿元",
                "base_value": 295.0,
                "yoy_range": (6.0, 8.0),
                "mom_range": None,
            },
            "社融": {
                "name": "社会融资规模",
                "unit": "万亿元",
                "base_value": 34.0,  # 单月
                "yoy_range": (8.0, 12.0),
                "mom_range": None,
            },
            "固定资产投资": {
                "name": "固定资产投资累计同比",
                "unit": "%",
                "base_value": 3.5,
                "yoy_range": (2.5, 5.0),
                "mom_range": None,
            },
        }
        
        for name in indicator_names:
            if name not in mock_data:
                continue
            
            info = mock_data[name]
            yoy_range = info["yoy_range"]
            mom_range = info["mom_range"]
            
            # 生成最近几个季度的数据
            periods_data = [
                ("2025Q1", "2025-03-31"),
                ("2024Q4", "2024-12-31"),
                ("2024Q3", "2024-09-30"),
            ]
            
            for period_str, date_str in periods_data[:2 if self.mock_level == "minimal" else 3]:
                if periods and period_str not in periods:
                    continue
                
                yoy = round(random.uniform(*yoy_range), 1) if yoy_range else None
                mom = round(random.uniform(*mom_range), 1) if mom_range else None
                
                indicators.append(MacroIndicator(
                    name=info["name"],
                    value=round(info["base_value"] + random.uniform(-2, 2), 2),
                    unit=info["unit"],
                    period=period_str,
                    date=datetime.strptime(date_str, "%Y-%m-%d").date(),
                    yoy=yoy,
                    mom=mom
                ))
        
        return MacroCollection(
            indicators=indicators,
            country="CN",
            fetched_at=datetime.now()
        )


# ============================================================
# 统一入口函数
# ============================================================

def get_macro_fetcher(
    provider: str = "auto",
    config: Optional[FetcherConfig] = None
) -> BaseMacroFetcher:
    """获取宏观数据获取器"""
    if config is None:
        config = FetcherConfig(use_mock=True, mock_level="minimal")
    
    if config.use_mock or provider == "mock":
        return MockMacroFetcher(mock_level=config.mock_level)
    
    # TODO: 未来实现真实数据源
    logger.warning(f"provider={provider} 暂未实现，自动降级到 Mock")
    return MockMacroFetcher(mock_level=config.mock_level)


def fetch_macro(
    indicators: Optional[list[str]] = None,
    config: Optional[FetcherConfig] = None
) -> FetcherResult:
    """
    便捷函数：获取宏观数据
    
    Args:
        indicators: 指标名称列表，如 ["GDP", "CPI", "PMI"]
        config: 配置
        
    Returns:
        FetcherResult[MacroCollection]
    """
    fetcher = get_macro_fetcher(config=config)
    
    try:
        data = fetcher.get_indicators(indicator_names=indicators)
        
        return FetcherResult(
            success=True,
            data=data.model_dump(),
            used_mock=isinstance(fetcher, MockMacroFetcher),
            cached=False
        )
    except Exception as e:
        logger.error(f"获取宏观数据失败: {e}")
        return FetcherResult(
            success=False,
            error=str(e),
            used_mock=True
        )


# ============================================================
# 测试入口
# ============================================================

if __name__ == "__main__":
    print("=== 测试宏观数据获取 ===")
    
    result = fetch_macro(indicators=["GDP", "CPI", "PMI"])
    
    if result.success:
        data = result.data
        print(f"指标数量: {len(data['indicators'])}")
        print(f"国家/地区: {data['country']}")
        print(f"使用Mock: {result.used_mock}")
        print("\n主要指标:")
        for ind in data['indicators'][:6]:
            yoy_str = f" 同比 {ind['yoy']}%" if ind['yoy'] else ""
            mom_str = f" 环比 {ind['mom']}%" if ind['mom'] else ""
            print(f"  • {ind['name']}: {ind['value']}{ind['unit']}{yoy_str}{mom_str} ({ind['period']})")
    else:
        print(f"错误: {result.error}")
