import qlib
from qlib.data import D
from rich import print
from qlib.constant import REG_CN, REG_US, REG_TW


HIGH_FREQ_CONFIG = {
    "provider_uri": "~/.qlib/qlib_data/cn_data_1min",
    "dataset_cache": None,
    "expression_cache": "DiskExpressionCache",
    "region": REG_CN,
}


def __init():
    # 初始化 (只需指定 provider_uri)
    qlib.init(provider_uri="~/.qlib/qlib_data/cn_data")  # 替换你的路径


def __high_freq_init():
    provider_uri_day = "~/.qlib/qlib_data/cn_data"  # target_dir
    provider_uri_map = {
        "1min": HIGH_FREQ_CONFIG["provider_uri"],
        "day": provider_uri_day,
    }
    qlib.init(provider_uri=provider_uri_map)


def test_inspect_expression_cache():
    # 读取单只股票数据
    df = D.features(
        ["sh600000"],
        ["$open", "$close", "$volume"],
        start_time="2020-01-01",
        end_time="2020-01-10",
    )
    print(df)


def test_data_exists():
    # 检查某个时间区间内的数据是否存在
    benchmark = "SH000300"
    start_time = "2009-01-01"
    end_time = "2025-01-31"

    test_df = D.features(
        [benchmark],
        ["$open", "$close"],
        start_time=start_time,
        end_time=end_time,
        freq="1min",
    )
    print(test_df)

    # 如何检查这个数据在哪个时间区间内存在呢？

    existing_dates = test_df.index.get_level_values("datetime").unique()
    print(f"Data exists for the following dates between {start_time} and {end_time}:")
    for date in existing_dates:
        print(date)


if __name__ == "__main__":
    # __init()
    # test_inspect_expression_cache()
    __high_freq_init()
    test_data_exists()
