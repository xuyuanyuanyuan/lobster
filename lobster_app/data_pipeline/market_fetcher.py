"""
market_fetcher.py - 行情数据获取模块

职责：
- 获取股票/指数的 K 线数据（OHLCV）
- 支持多数据源抽象（akshare / tushare / 自定义）
- 无 API 时返回 Mock 数据

输出：MarketSnapshot (见 schemas.py)
"""

from datetime import date, datetime, timedelta
from typing import Optional
from loguru import logger

from .schemas import (
    MarketSnapshot,
    OHLCV,
    FetcherConfig,
    FetcherResult,
)


class BaseMarketFetcher:
    """行情数据获取器基类"""
    
    def get_ohlcv(
        self,
        symbol: str,
        start_date: date,
        end_date: date,
        timeframe: str = "daily"
    ) -> MarketSnapshot:
        """
        获取 K 线数据
        
        Args:
            symbol: 股票代码，如 "600519.SH"
            start_date: 开始日期
            end_date: 结束日期
            timeframe: 时间框架，"daily" / "60min" / "30min" 等
            
        Returns:
            MarketSnapshot: 行情快照
        """
        raise NotImplementedError


class AkshareMarketFetcher(BaseMarketFetcher):
    """Akshare 行情数据获取器（待实现）"""
    
    def __init__(self):
        # TODO: 未来实现
        # import akshare as ak
        # self.client = ak
        self.source_name = "akshare"
        logger.warning("AkshareMarketFetcher 尚未实现，当前使用 Mock 数据")
    
    def get_ohlcv(
        self,
        symbol: str,
        start_date: date,
        end_date: date,
        timeframe: str = "daily"
    ) -> MarketSnapshot:
        # TODO: 未来实现
        # df = ak.stock_zh_a_hist(symbol=symbol.replace(".SH", "").replace(".SZ", ""), ...)
        raise NotImplementedError("等待接入 akshare API")


class MockMarketFetcher(BaseMarketFetcher):
    """Mock 行情数据获取器（测试用）"""
    
    def __init__(self, mock_level: str = "minimal"):
        self.source_name = "mock"
        self.mock_level = mock_level
    
    def get_ohlcv(
        self,
        symbol: str,
        start_date: date,
        end_date: date,
        timeframe: str = "daily"
    ) -> MarketSnapshot:
        """生成 Mock K 线数据"""
        import random
        
        # 基准价格（根据不同股票给不同价格）
        base_prices = {
            "600519.SH": 1800.0,   # 茅台
            "000858.SZ": 180.0,    # 五粮液
            "000001.SH": 3400.0,   # 上证指数
            "399001.SZ": 11000.0,  # 深证成指
        }
        base_price = base_prices.get(symbol, 100.0)
        
        # 生成日期序列
        days = (end_date - start_date).days + 1
        ohlcv_list = []
        
        for i in range(min(days, 30)):  # 最多生成 30 条
            current_date = start_date + timedelta(days=i)
            
            # 跳过周末
            if current_date.weekday() >= 5:
                continue
            
            # 随机波动
            change = random.uniform(-0.03, 0.03)
            open_price = base_price * (1 + random.uniform(-0.01, 0.01))
            close_price = open_price * (1 + change)
            high_price = max(open_price, close_price) * random.uniform(1.0, 1.02)
            low_price = min(open_price, close_price) * random.uniform(0.98, 1.0)
            volume = random.uniform(1e6, 1e8)
            
            ohlcv_list.append(OHLCV(
                timestamp=datetime.combine(current_date, datetime.min.time()),
                open=round(open_price, 2),
                high=round(high_price, 2),
                low=round(low_price, 2),
                close=round(close_price, 2),
                volume=round(volume, 0),
                amount=round(volume * close_price, 2)
            ))
            
            base_price = close_price
        
        # 计算统计值
        latest_price = ohlcv_list[-1].close if ohlcv_list else None
        first_price = ohlcv_list[0].open if ohlcv_list else None
        change_pct = ((latest_price / first_price) - 1) * 100 if first_price and latest_price else None
        volume_avg = sum(o.volume for o in ohlcv_list) / len(ohlcv_list) if ohlcv_list else None
        
        return MarketSnapshot(
            symbol=symbol,
            name=self._get_name(symbol),
            start_date=start_date,
            end_date=end_date,
            timeframe=timeframe,
            ohlcv_list=ohlcv_list,
            latest_price=latest_price,
            change_pct=round(change_pct, 2) if change_pct else None,
            volume_avg=round(volume_avg, 0) if volume_avg else None,
            source=self.source_name,
            fetched_at=datetime.now()
        )
    
    @staticmethod
    def _get_name(symbol: str) -> str:
        """Mock 股票名称"""
        names = {
            "600519.SH": "贵州茅台",
            "000858.SZ": "五粮液",
            "000001.SH": "上证指数",
            "399001.SZ": "深证成指",
            "600036.SH": "招商银行",
            "000333.SZ": "美的集团",
        }
        return names.get(symbol, f"股票{symbol}")


# ============================================================
# 统一入口函数
# ============================================================

def get_market_fetcher(
    provider: str = "auto",
    config: Optional[FetcherConfig] = None
) -> BaseMarketFetcher:
    """
    获取行情数据获取器
    
    Args:
        provider: 数据提供商，"auto" / "akshare" / "mock"
        config: Fetcher 配置
        
    Returns:
        BaseMarketFetcher 实例
    """
    if config is None:
        config = FetcherConfig(use_mock=True, mock_level="minimal")
    
    # 自动选择：如果 use_mock=True 或 provider="mock"，返回 Mock
    if config.use_mock or provider == "mock":
        return MockMarketFetcher(mock_level=config.mock_level)
    
    # TODO: 未来实现真实数据源
    # if provider == "akshare" or provider == "auto":
    #     return AkshareMarketFetcher()
    
    # 默认返回 Mock
    logger.warning(f"provider={provider} 暂未实现，自动降级到 Mock")
    return MockMarketFetcher(mock_level=config.mock_level)


def fetch_market_data(
    symbol: str,
    days: int = 30,
    timeframe: str = "daily",
    config: Optional[FetcherConfig] = None
) -> FetcherResult:
    """
    便捷函数：获取股票行情数据
    
    Args:
        symbol: 股票代码
        days: 获取最近 N 天的数据
        timeframe: 时间框架
        config: 配置
        
    Returns:
        FetcherResult[MarketSnapshot]
    """
    end_date = date.today()
    start_date = end_date - timedelta(days=days)
    
    fetcher = get_market_fetcher(config=config)
    
    try:
        data = fetcher.get_ohlcv(symbol, start_date, end_date, timeframe)
        
        return FetcherResult(
            success=True,
            data=data.model_dump(),
            used_mock=isinstance(fetcher, MockMarketFetcher),
            cached=False
        )
    except Exception as e:
        logger.error(f"获取行情数据失败: {e}")
        return FetcherResult(
            success=False,
            error=str(e),
            used_mock=True  # 失败时降级到 Mock
        )


# ============================================================
# 测试入口
# ============================================================

if __name__ == "__main__":
    # 测试 Mock 数据
    print("=== 测试行情数据获取 ===")
    
    result = fetch_market_data("600519.SH", days=10)
    
    if result.success:
        data = result.data
        print(f"股票: {data['symbol']} ({data['name']})")
        print(f"时间范围: {data['start_date']} ~ {data['end_date']}")
        print(f"最新价: {data['latest_price']}")
        print(f"涨跌幅: {data['change_pct']}%")
        print(f"数据来源: {data['source']} (Mock: {result.used_mock})")
        print(f"K线数量: {len(data['ohlcv_list'])}")
    else:
        print(f"错误: {result.error}")
