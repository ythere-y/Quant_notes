import qlib
import pandas as pd
from qlib.constant import REG_CN
from qlib.utils import init_instance_by_config
from qlib.contrib.strategy.signal_strategy import TopkDropoutStrategy
from qlib.backtest.account import Account

# 复用 inspect_predict.py 中的模型和数据配置
from qlib.contrib.model.gbdt import LGBModel
from qlib.contrib.data.handler import Alpha158

# 1. 初始化 Qlib
# 注意：这里请根据你实际的数据路径修改 provider_uri
provider_uri = "~/.qlib/qlib_data/cn_data"
qlib.init(provider_uri=provider_uri, region=REG_CN)

# ==========================================
# Part 1: 模型训练与预测 (来自 inspect_predict.py)
# ==========================================


def train_and_predict():
    print("--- 正在初始化数据和模型 (可能需要耗费几分钟) ---")
    market = "csi300"

    # 数据处理器配置
    data_handler_config = {
        "start_time": "2008-01-01",
        "end_time": "2020-08-01",
        "fit_start_time": "2008-01-01",
        "fit_end_time": "2014-12-31",
        "instruments": market,
        # infer_processors 等可以在这里添加，这里保持最简
    }

    # 任务配置
    task = {
        "model": {
            "class": "LGBModel",
            "module_path": "qlib.contrib.model.gbdt",
            "kwargs": {
                "loss": "mse",
                "colsample_bytree": 0.8879,
                "learning_rate": 0.0421,
                "subsample": 0.8789,
                "lambda_l1": 205.6999,
                "lambda_l2": 580.9768,
                "max_depth": 8,
                "num_leaves": 210,
                "num_threads": 20,
            },
        },
        "dataset": {
            "class": "DatasetH",
            "module_path": "qlib.data.dataset",
            "kwargs": {
                "handler": {
                    "class": "Alpha158",
                    "module_path": "qlib.contrib.data.handler",
                    "kwargs": data_handler_config,
                },
                "segments": {
                    "train": ("2008-01-01", "2014-12-31"),
                    "valid": ("2015-01-01", "2016-12-31"),
                    "test": ("2017-01-01", "2020-08-01"),
                },
            },
        },
    }

    # 实例化模型和数据集
    model = init_instance_by_config(task["model"])
    dataset = init_instance_by_config(task["dataset"])

    # 训练模型
    print("--- 开始训练模型 ---")
    model.fit(dataset)

    # 生成预测结果 (选取 test 段数据进行预测，用于策略回测)
    print("--- 开始生成预测信号 ---")
    pred_score = model.predict(dataset)

    # pred_score 是一个 MultiIndex DataFrame (datetime, instrument)，包含 'score' 列
    return pred_score


# ==========================================
# Part 2: 模拟回测环境 (Mock Infrastructure)
# ==========================================


class MockTradeCalendar:
    def __init__(self, current_time):
        self.current_time = current_time

    def get_trade_step(self):
        return 0

    def get_step_time(self, step_index=None):
        return (self.current_time, self.current_time)


class MockInfra:
    def __init__(self, current_time):
        self.calendar = MockTradeCalendar(current_time)
        # 初始化账户：假设有 1 亿资金，无持仓
        self.account = Account(init_cash=1e8)

    def get(self, name):
        if name == "trade_calendar":
            return self.calendar
        if name == "trade_account":
            return self.account
        return None


# ==========================================
# Part 3: 策略检视逻辑
# ==========================================


def inspect_strategy():
    # A. 获取真实模型预测的信号
    pred_score = train_and_predict()

    # B. 策略配置
    strategy_config = {
        "class": "TopkDropoutStrategy",
        "module_path": "qlib.contrib.strategy",
        "kwargs": {
            "signal": pred_score,  # 使用真实预测信号
            "topk": 5,  # 选 Top 5
            "n_drop": 2,  # 每次至少换掉 2 只
        },
    }

    # C. 实例化策略
    strategy = init_instance_by_config(strategy_config)

    print("\n--- 开始调试策略决策逻辑 ---")

    # 设置一个测试日期 (必须在 pred_score 的时间范围内)
    # inspect_predict.py 的 test start 是 2017-01-01
    test_date = pd.Timestamp("2017-01-04")

    # D. 注入模拟环境 (解决 AttributeError: 'TopkDropoutStrategy' object has no attribute 'level_infra')
    mock_infra = MockInfra(test_date)
    strategy.reset(level_infra=mock_infra)

    # 检查该日期是否有信号数据，防止因为停牌或非交易日导致为空
    if test_date not in pred_score.index.get_level_values("datetime"):
        print(
            f"警告：日期 {test_date} 在预测信号中不存在（可能是非交易日），请更换日期。"
        )
        return

    # E. 手动触发策略决策
    print(f"正在生成 {test_date} 的交易决策...")

    # 模拟“第一天”交易，上一日的执行结果为空
    trade_decision = strategy.generate_trade_decision(execute_result=None)

    print(f"\n日期 {test_date} 的策略详情:")
    print(f"当日可用资金: {mock_infra.account.get_cash():,.2f}")

    print("-" * 30)
    print("生成的订单列表:")
    if not trade_decision:
        print("无订单生成。")

    for order in trade_decision:
        print(
            f"股票: {order.stock_id} | 动作: {order.direction} | 数量: {order.amount}"
        )
        # 这里你可以看到策略根据 LGBM 的预测分选择了哪 5 只股票买入


if __name__ == "__main__":
    inspect_strategy()
