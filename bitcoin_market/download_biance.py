from pickle import NONE
import ccxt
import pandas as pd
import os
import time
from datetime import datetime


class BinanceHighFreqDownloader:
    def __init__(self, timeframe="1m", save_root="./csv_data"):
        self.exchange = ccxt.binance({"enableRateLimit": True})
        # 按照时间周期划分子目录，例如 ./csv_data/1m/ 或 ./csv_data/1d/
        self.save_path = os.path.join(save_root, timeframe)
        self.timeframe = timeframe

        if not os.path.exists(self.save_path):
            os.makedirs(self.save_path)

    def download_symbol(self, symbol, start_date="2024-01-01 00:00:00"):
        since = self.exchange.parse8601(start_date)
        all_ohlcv = []
        file_name = f"{symbol.replace('/', '')}.csv"
        target_file = os.path.join(self.save_path, file_name)

        print(f"正在下载 {symbol} [{self.timeframe}] 数据...")

        while True:
            try:
                # 获取数据
                ohlcv = self.exchange.fetch_ohlcv(symbol, self.timeframe, since)
                if not ohlcv or len(ohlcv) == 0:
                    break

                # 更新时间戳：取最后一条数据的时间戳 + 1ms
                since = ohlcv[-1][0] + 1
                all_ohlcv.extend(ohlcv)

                # 实时打印进度（高频数据建议增加此提示）
                current_time = datetime.fromtimestamp(ohlcv[-1][0] / 1000)
                print(f"\r已同步至: {current_time}", end="")

                # 如果返回数据少于 1000 条，说明已达最新时间点
                if len(ohlcv) < 1000:
                    break

                # 遵守速率限制
                time.sleep(self.exchange.rateLimit / 1000)

            except Exception as e:
                print(f"\n下载 {symbol} 出错: {e}")
                break

        if all_ohlcv:
            df = pd.DataFrame(
                all_ohlcv, columns=["date", "open", "high", "low", "close", "volume"]
            )
            # 高频数据需要保留具体的时间（小时:分钟）
            df["date"] = pd.to_datetime(df["date"], unit="ms").dt.strftime(
                "%Y-%m-%d %H:%M:%S"
            )
            df["factor"] = 1
            df.to_csv(target_file, index=False)
            print(f"\n--- {symbol} 保存至 {target_file}，共 {len(df)} 行 ---")

    def get_all_usdt_symbols(self):
        """获取所有活跃的 USDT 交易对"""
        markets = self.exchange.load_markets()
        # 过滤条件：1. 报价币为 USDT；2. 状态为 active；3. 排除杠杆/期权等复杂品种
        symbols = [
            info["symbol"]
            for info in markets.values()
            if info["quote"] == "USDT"
            and info["active"] is True
            and "/" in info["symbol"]
        ]
        return symbols

    def batch_download(self, symbols, start_date="2024-01-01 00:00:00"):
        if symbols is None or len(symbols) == 0:
            symbols = self.get_all_usdt_symbols()
            print(f"共发现 {len(symbols)} 个交易对，开始批量下载...")
        for symbol in symbols:
            self.download_symbol(symbol, start_date)


if __name__ == "__main__":
    # 1. 定义主流币列表 (Mainstream Coins)
    mainstream_symbols = ["BTC/USDT", "ETH/USDT", "SOL/USDT", "BNB/USDT", "XRP/USDT"]

    # 2. 下载高频数据 (1m) - 存储在 ./csv_data/1m/
    # 注意：高频数据下载时间较长，建议先从最近 1-2 个月开始测试
    hf_downloader = BinanceHighFreqDownloader(timeframe="1m")
    hf_downloader.batch_download(mainstream_symbols, start_date="2025-12-01 00:00:00")

    # 3. 如果需要同时下载 5m 数据，只需更换参数 - 存储在 ./csv_data/5m/
    # mf_downloader = BinanceHighFreqDownloader(timeframe='5m')
    # mf_downloader.batch_download(mainstream_symbols, start_date='2025-01-01 00:00:00')

    # hf_downloader = BinanceHighFreqDownloader(timeframe="1d")
    # hf_downloader.batch_download(NONE, start_date="2020-01-01 00:00:00")
