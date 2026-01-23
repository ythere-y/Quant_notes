import qlib
from qlib.data import D
from rich import print

# 初始化 (只需指定 provider_uri)
qlib.init(provider_uri="~/.qlib/qlib_data/cn_data")  # 替换你的路径

# 读取单只股票数据
df = D.features(
    ["sh600000"],
    ["$open", "$close", "$volume"],
    start_time="2020-01-01",
    end_time="2020-01-10",
)
print(df)
