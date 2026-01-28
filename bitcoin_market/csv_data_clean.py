import pandas as pd
import glob
import os
from pathlib import Path

# 原始数据路径和输出路径


def csv_clean(raw_data_path, output_path):

    # 定义币安原始列名
    BINANCE_COLS = [
        "open_time",
        "open",
        "high",
        "low",
        "close",
        "volume",
        "close_time",
        "quote_vol",
        "no_trades",
        "taker_buy_base",
        "taker_buy_quote",
        "ignore",
    ]

    # 遍历所有币种文件夹
    for symbol_dir in glob.glob(os.path.join(raw_data_path, "*")):
        symbol = os.path.basename(symbol_dir)
        print(f"正在处理币种: {symbol}")

        all_months = []
        # 找到该币种下所有的 csv（1d 或 1m）
        for file_path in glob.glob(
            os.path.join(symbol_dir, "**/*.csv"), recursive=True
        ):
            df = pd.read_csv(file_path, header=None, names=BINANCE_COLS)
            all_months.append(df)

        if not all_months:
            continue

        # 合并、排序并转换
        full_df = pd.concat(all_months).sort_values("open_time")

        # 时间戳转换：16位是微秒 (unit='us')，13位是毫秒 (unit='ms')
        # 你的数据 1735689600000000 是微秒
        full_df["date"] = pd.to_datetime(full_df["open_time"], unit="us").dt.strftime(
            "%Y-%m-%d %H:%M:%S"
        )

        # 增加复权因子列
        full_df["factor"] = 1

        # 仅保留 Qlib 需要的列
        qlib_df = full_df[["date", "open", "high", "low", "close", "volume", "factor"]]

        # 保存为以币种命名的单一 CSV
        qlib_df.to_csv(os.path.join(output_path, f"{symbol}.csv"), index=False)

    print(f"清洗完成！标准 CSV 已保存在 {output_path} 文件夹下。")


if __name__ == "__main__":
    raw_data_path = "./csv_data/history/1day/spot/monthly/klines"
    output_path = "./csv_data/qlib_standard_csv/1day"
    os.makedirs(output_path, exist_ok=True)
    # csv_clean(raw_data_path, output_path)

    raw_data_path = "./csv_data/history/1min/spot/monthly/klines"
    output_path = "./csv_data/qlib_standard_csv/1min"
    os.makedirs(output_path, exist_ok=True)
    csv_clean(raw_data_path, output_path)
