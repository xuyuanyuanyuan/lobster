"""
news_fetcher.py - 新闻数据获取模块

职责：
- 获取股票/行业相关的新闻资讯
- 支持多数据源抽象（新浪财经 / 东方财富 / 自定义）
- 无 API 时返回 Mock 数据

输出：NewsCollection (见 schemas.py)
"""

from datetime import date, datetime, timedelta
from typing import Optional
from loguru import logger

from .schemas import (
    NewsCollection,
    NewsItem,
    FetcherConfig,
    FetcherResult,
)


class BaseNewsFetcher:
    """新闻数据获取器基类"""
    
    def get_news(
        self,
        symbols: list[str],
        start_date: date,
        end_date: date,
        keywords: Optional[list[str]] = None
    ) -> NewsCollection:
        """
        获取新闻列表
        
        Args:
            symbols: 关注的股票代码列表
            start_date: 开始日期
            end_date: 结束日期
            keywords: 关键词过滤（可选）
            
        Returns:
            NewsCollection: 新闻集合
        """
        raise NotImplementedError


class SinaNewsFetcher(BaseNewsFetcher):
    """新浪财经新闻获取器（待实现）"""
    
    def __init__(self):
        self.source_name = "sina"
        logger.warning("SinaNewsFetcher 尚未实现，当前使用 Mock 数据")
    
    def get_news(
        self,
        symbols: list[str],
        start_date: date,
        end_date: date,
        keywords: Optional[list[str]] = None
    ) -> NewsCollection:
        # TODO: 未来实现
        # import requests
        # url = f"https://finance.sina.com.cn/realstock/company/{symbol}/klc_kl.shtml"
        raise NotImplementedError("等待接入新浪财经 API")


class MockNewsFetcher(BaseNewsFetcher):
    """Mock 新闻数据获取器（测试用）"""
    
    def __init__(self, mock_level: str = "minimal"):
        self.source_name = "mock"
        self.mock_level = mock_level
    
    def get_news(
        self,
        symbols: list[str],
        start_date: date,
        end_date: date,
        keywords: Optional[list[str]] = None
    ) -> NewsCollection:
        """生成 Mock 新闻数据"""
        
        # Mock 新闻模板
        mock_news_templates = [
            {
                "title": "{symbol} 发布2025年度业绩预告",
                "content": "公司预计2025年年度净利润同比增长15%，超出市场预期...",
                "source": "证券时报",
                "sentiment": "positive",
                "tags": ["业绩预告", "净利润"]
            },
            {
                "title": "机构上调 {symbol} 目标价至 XXX 元",
                "content": "多家券商发布研报，看好公司未来发展前景...",
                "source": "中国证券报",
                "sentiment": "positive",
                "tags": ["券商研报", "目标价"]
            },
            {
                "title": "{symbol} 回应市场传闻：业务运营正常",
                "content": "针对近期市场传闻，公司今日发布澄清公告...",
                "source": "上海证券报",
                "sentiment": "neutral",
                "tags": ["澄清公告"]
            },
            {
                "title": "宏观政策利好 {industry} 行业发展",
                "content": "相关部门发布政策文件，支持行业发展...",
                "source": "新浪财经",
                "sentiment": "positive",
                "tags": ["政策", "行业"]
            },
            {
                "title": "{symbol} 举行年度股东大会",
                "content": "会议审议通过2024年度董事会工作报告...",
                "source": "东方财富",
                "sentiment": "neutral",
                "tags": ["股东大会"]
            },
        ]
        
        news_list = []
        days = (end_date - start_date).days + 1
        
        for i, template in enumerate(mock_news_templates[:3 if self.mock_level == "minimal" else 10]):
            # 随机日期
            days_offset = (i * 2) % max(days, 1)
            news_date = start_date + timedelta(days=days_offset)
            
            symbol = symbols[i % len(symbols)] if symbols else "600519.SH"
            name = self._get_name(symbol)
            
            news_list.append(NewsItem(
                id=f"news_{i+1:03d}",
                title=template["title"].format(symbol=name, industry="消费"),
                content=template["content"],
                url=None,
                published_at=datetime.combine(news_date, datetime.min.time()),
                source=template["source"],
                sentiment=template["sentiment"],
                tags=template["tags"]
            ))
        
        # 去重并按时间排序
        news_list = sorted(news_list, key=lambda x: x.published_at, reverse=True)
        
        return NewsCollection(
            symbols=symbols,
            start_date=start_date,
            end_date=end_date,
            news_list=news_list,
            total_count=len(news_list),
            sources=list(set(n.source for n in news_list)),
            fetched_at=datetime.now()
        )
    
    @staticmethod
    def _get_name(symbol: str) -> str:
        names = {
            "600519.SH": "贵州茅台",
            "000858.SZ": "五粮液",
            "600036.SH": "招商银行",
            "000333.SZ": "美的集团",
        }
        return names.get(symbol, f"股票{symbol}")


# ============================================================
# 统一入口函数
# ============================================================

def get_news_fetcher(
    provider: str = "auto",
    config: Optional[FetcherConfig] = None
) -> BaseNewsFetcher:
    """获取新闻数据获取器"""
    if config is None:
        config = FetcherConfig(use_mock=True, mock_level="minimal")
    
    if config.use_mock or provider == "mock":
        return MockNewsFetcher(mock_level=config.mock_level)
    
    # TODO: 未来实现真实数据源
    logger.warning(f"provider={provider} 暂未实现，自动降级到 Mock")
    return MockNewsFetcher(mock_level=config.mock_level)


def fetch_news(
    symbols: list[str],
    days: int = 7,
    keywords: Optional[list[str]] = None,
    config: Optional[FetcherConfig] = None
) -> FetcherResult:
    """
    便捷函数：获取新闻数据
    
    Args:
        symbols: 关注的股票代码列表
        days: 获取最近 N 天的新闻
        keywords: 关键词过滤
        config: 配置
        
    Returns:
        FetcherResult[NewsCollection]
    """
    end_date = date.today()
    start_date = end_date - timedelta(days=days)
    
    fetcher = get_news_fetcher(config=config)
    
    try:
        data = fetcher.get_news(symbols, start_date, end_date, keywords)
        
        return FetcherResult(
            success=True,
            data=data.model_dump(),
            used_mock=isinstance(fetcher, MockNewsFetcher),
            cached=False
        )
    except Exception as e:
        logger.error(f"获取新闻数据失败: {e}")
        return FetcherResult(
            success=False,
            error=str(e),
            used_mock=True
        )


# ============================================================
# 测试入口
# ============================================================

if __name__ == "__main__":
    print("=== 测试新闻数据获取 ===")
    
    result = fetch_news(
        symbols=["600519.SH", "000858.SZ"],
        days=7
    )
    
    if result.success:
        data = result.data
        print(f"新闻数量: {data['total_count']}")
        print(f"涉及股票: {data['symbols']}")
        print(f"数据来源: {data['sources']}")
        print(f"使用Mock: {result.used_mock}")
        print("\n前3条新闻:")
        for i, news in enumerate(data['news_list'][:3]):
            print(f"  {i+1}. [{news['sentiment']}] {news['title']}")
            print(f"     来源: {news['source']} | {news['published_at'][:10]}")
    else:
        print(f"错误: {result.error}")
