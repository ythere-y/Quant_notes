import ccxt
import pandas as pd
import datetime
from binance_historical_data import BinanceDataDumper


def get_top_tickers(top_num: int):
    exchange = ccxt.binance()
    # 1. 获取所有交易对的 24小时行情
    tickers = exchange.fetch_tickers()

    data = []
    for symbol, info in tickers.items():
        # 只筛选现货 (Spot) 且以 USDT 计价的交易对
        if "/USDT" in symbol and symbol.split(":")[0].endswith("USDT"):
            data.append(
                {
                    "symbol": symbol.replace(
                        "/", ""
                    ),  # 转换为 BinanceDataDumper 需要的格式 (如 BTCUSDT)
                    "volume": info["quoteVolume"],  # 24小时成交额 (USDT计价)
                }
            )

    # 2. 按成交额降序排列
    df = pd.DataFrame(data)
    df = df.sort_values(by="volume", ascending=False)

    # 3. 取前 500 名
    top_500 = df["symbol"].head(top_num).tolist()
    return top_500


def download_day_freq():
    # 初始化：存储路径，数据类型，频率
    data_dumper = BinanceDataDumper(
        path_dir_where_to_dump="./csv_data/history/1day",
        asset_class="spot",
        data_type="klines",
        data_frequency="1d",
    )
    my_tickers = get_top_tickers(10)
    print(f"成功筛选出 {len(my_tickers)} 个高流动性币种")

    # 一键下载所有 USDT 交易对的历史数据（它会自动去拖官方 ZIP 包）
    data_dumper.dump_data(
        tickers=my_tickers,
        date_start=datetime.date(year=2025, month=1, day=1),
    )


def download_min_freq():
    # 初始化：存储路径，数据类型，频率
    data_dumper = BinanceDataDumper(
        path_dir_where_to_dump="./csv_data/history/1min",
        asset_class="spot",
        data_type="klines",
        data_frequency="1m",
    )
    my_tickers = get_top_tickers(10)
    print(f"成功筛选出 {len(my_tickers)} 个高流动性币种")

    # 一键下载所有 USDT 交易对的历史数据（它会自动去拖官方 ZIP 包）
    data_dumper.dump_data(
        tickers=my_tickers,
        date_start=datetime.date(year=2025, month=12, day=1),
    )


if __name__ == "__main__":
    # download_day_freq()

    download_min_freq()
