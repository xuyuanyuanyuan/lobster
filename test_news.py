#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试新闻获取功能
"""

from lobster_app.data_pipeline.news_fetcher import fetch_news

def main():
    print("=== 测试新闻获取功能 ===\n")

    # 获取贵州茅台和五粮液的新闻
    result = fetch_news(
        symbols=['600519.SH', '000858.SZ'],
        days=7
    )

    if result.success:
        data = result.data
        print("[OK] 获取成功")
        print(f"新闻数量: {data['total_count']}")
        print(f"涉及股票: {data['symbols']}")
        print(f"数据来源: {data['sources']}")
        print(f"使用Mock: {result.used_mock}")
        print(f"获取时间: {data['fetched_at']}")
        print(f"\n{'='*60}\n")

        print("=== 新闻列表 ===\n")
        for i, news in enumerate(data['news_list'], 1):
            sentiment_map = {
                'positive': '[积极]',
                'neutral': '[中性]',
                'negative': '[消极]'
            }
            sentiment_text = sentiment_map.get(news['sentiment'], news['sentiment'])

            print(f"{i}. {sentiment_text} {news['title']}")
            print(f"   时间: {news['published_at']}")
            print(f"   来源: {news['source']}")
            print(f"   标签: {', '.join(news['tags'])}")
            print(f"   内容: {news['content']}")
            print()
    else:
        print(f"[ERROR] 获取失败: {result.error}")

if __name__ == "__main__":
    main()
