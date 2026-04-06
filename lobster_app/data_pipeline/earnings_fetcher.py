"""
earnings_fetcher.py - 财报数据获取模块

职责：
- 获取股票/行业的财务报告数据
- 支持多数据源抽象（akshare / tushare / 自定义）
- 无 API 时返回 Mock 数据

输出：EarningsCollection (见 schemas.py)
"""

from datetime import date, datetime
from typing import Optional
from loguru import logger

from .schemas import (
    EarningsCollection,
    EarningsReport,
    FinancialMetric,
    FetcherConfig,
    FetcherResult,
)


class BaseEarningsFetcher:
    """财报数据获取器基类"""
    
    def get_earnings(
        self,
        symbol: str,
        fiscal_years: Optional[list[int]] = None
    ) -> EarningsCollection:
        """
        获取财报数据
        
        Args:
            symbol: 股票代码
            fiscal_years: 财年列表，如 [2024, 2025]，默认最近 4 年
            
        Returns:
            EarningsCollection: 财报集合
        """
        raise NotImplementedError


class AkshareEarningsFetcher(BaseEarningsFetcher):
    """Akshare 财报数据获取器（待实现）"""
    
    def __init__(self):
        self.source_name = "akshare"
        logger.warning("AkshareEarningsFetcher 尚未实现，当前使用 Mock 数据")
    
    def get_earnings(
        self,
        symbol: str,
        fiscal_years: Optional[list[int]] = None
    ) -> EarningsCollection:
        # TODO: 未来实现
        # import akshare as ak
        # df = ak.stock_financial_abstract_ths(symbol=symbol, ...)
        raise NotImplementedError("等待接入 akshare 财报 API")


class MockEarningsFetcher(BaseEarningsFetcher):
    """Mock 财报数据获取器（测试用）"""
    
    def __init__(self, mock_level: str = "minimal"):
        self.source_name = "mock"
        self.mock_level = mock_level
    
    def get_earnings(
        self,
        symbol: str,
        fiscal_years: Optional[list[int]] = None
    ) -> EarningsCollection:
        """生成 Mock 财报数据"""
        
        if fiscal_years is None:
            fiscal_years = [2024, 2023, 2022, 2021]
        
        # Mock 财报模板
        reports = []
        
        for year in fiscal_years:
            # 模拟不同年份的数据增长
            base_revenue = 1000 + (2025 - year) * 50
            base_profit = base_revenue * 0.25
            
            report = EarningsReport(
                symbol=symbol,
                report_type="年报",
                fiscal_year=year,
                report_date=date(year, 4, 30),  # 4月30日发布年报
                
                revenue=FinancialMetric(
                    name="营业收入",
                    value=round(base_revenue + (hash(symbol) % 100), 2),
                    unit="亿元",
                    yoy=round(5 + (hash(symbol) % 10), 1)  # 5%~15% 增长
                ),
                
                net_profit=FinancialMetric(
                    name="净利润",
                    value=round(base_profit + (hash(symbol) % 50), 2),
                    unit="亿元",
                    yoy=round(8 + (hash(symbol) % 12), 1)
                ),
                
                eps=FinancialMetric(
                    name="每股收益",
                    value=round(base_profit / 10 + (hash(symbol) % 5), 2),
                    unit="元",
                    yoy=round(5 + (hash(symbol) % 8), 1)
                ),
                
                roe=FinancialMetric(
                    name="净资产收益率",
                    value=round(15 + (hash(symbol) % 10), 2),
                    unit="%",
                    yoy=round(1.5, 1)
                ),
                
                debt_ratio=FinancialMetric(
                    name="资产负债率",
                    value=round(30 + (hash(symbol) % 20), 2),
                    unit="%",
                    yoy=round(-1.2, 1)  # 下降
                ),
                
                raw_data={
                    "mock": True,
                    "symbol": symbol,
                    "year": year
                }
            )
            
            reports.append(report)
        
        return EarningsCollection(
            symbol=symbol,
            reports=reports,
            fetched_at=datetime.now()
        )


# ============================================================
# 统一入口函数
# ============================================================

def get_earnings_fetcher(
    provider: str = "auto",
    config: Optional[FetcherConfig] = None
) -> BaseEarningsFetcher:
    """获取财报数据获取器"""
    if config is None:
        config = FetcherConfig(use_mock=True, mock_level="minimal")
    
    if config.use_mock or provider == "mock":
        return MockEarningsFetcher(mock_level=config.mock_level)
    
    # TODO: 未来实现真实数据源
    logger.warning(f"provider={provider} 暂未实现，自动降级到 Mock")
    return MockEarningsFetcher(mock_level=config.mock_level)


def fetch_earnings(
    symbol: str,
    years: int = 4,
    config: Optional[FetcherConfig] = None
) -> FetcherResult:
    """
    便捷函数：获取财报数据
    
    Args:
        symbol: 股票代码
        years: 获取最近 N 年的财报
        config: 配置
        
    Returns:
        FetcherResult[EarningsCollection]
    """
    import datetime as dt
    current_year = dt.datetime.now().year
    fiscal_years = list(range(current_year - years + 1, current_year + 1))
    
    fetcher = get_earnings_fetcher(config=config)
    
    try:
        data = fetcher.get_earnings(symbol, fiscal_years)
        
        return FetcherResult(
            success=True,
            data=data.model_dump(),
            used_mock=isinstance(fetcher, MockEarningsFetcher),
            cached=False
        )
    except Exception as e:
        logger.error(f"获取财报数据失败: {e}")
        return FetcherResult(
            success=False,
            error=str(e),
            used_mock=True
        )


# ============================================================
# 测试入口
# ============================================================

if __name__ == "__main__":
    print("=== 测试财报数据获取 ===")
    
    result = fetch_earnings("600519.SH", years=4)
    
    if result.success:
        data = result.data
        print(f"股票: {data['symbol']}")
        print(f"财报数量: {len(data['reports'])}")
        print(f"使用Mock: {result.used_mock}")
        print("\n最近财报:")
        for i, r in enumerate(data['reports'][:2]):
            print(f"\n  {r['fiscal_year']}年 {r['report_type']}")
            print(f"    营业收入: {r['revenue']['value']} {r['revenue']['unit']} (同比 {r['revenue']['yoy']}%)")
            print(f"    净利润: {r['net_profit']['value']} {r['net_profit']['unit']} (同比 {r['net_profit']['yoy']}%)")
            print(f"    ROE: {r['roe']['value']}%")
    else:
        print(f"错误: {result.error}")
