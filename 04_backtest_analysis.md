# GBDT 模型回测与分析

代码实践在[text](train_model/inspect_back_test.py)

主要关注：

`PortAnaRecord` DONE

`SimulatorExecutor`

`TopkDropoutExecutor` DONE

`backtest_loop`函数

`Position` DONE

## 使用 `PortAnaRecord` 进行回测结果分析


## `backtest_loop` 函数

path = `Qlib/qlib/qlib/backtest/backtest.py`


## `Position`

path = `Qlib/qlib/qlib/backtest/position.py`


在 Qlib 的回测系统中，`Position` 类扮演着 **“记账本”或“资产账户”** 的角色。

简单来说，它的核心职责是：记录你当前有多少钱（现金）和多少货（股票持仓），并处理买卖带来的变动。

1. 核心数据结构 (self.position)


Position 内部维护了一个字典 self.position，这是整个类的灵魂。它的结构大概长这样：

```python
self.position = {
    "cash": 100000.0,       # 当前可用现金
    "now_account_value": 150000.0, # 当前账户总资产（现金+股票市值）
    
    # 具体的股票持仓
    "SH600519": {
        "amount": 100,      # 持股数量
        "price": 1800.0,    # 最近一次更新的价格（通常是收盘价）
        "weight": 0.2,      # 该股票占总资产的权重
        "count_day": 5,     # (可选) 持仓天数
    },
    "SZ000001": {
        "amount": 2000,
        "price": 15.0,
        ...
    }
}

```

2. 三大核心功能

A. 交易更新 (update_order)

当回测执行器（Executor）执行了一个订单（Order）后，会调用这个方法来更新账户。它会根据订单是买还是卖，去调用内部的 _buy_stock 或 _sell_stock。

* 买入 (_buy_stock):
  * 如果不持仓：初始化该股票记录。
  * 如果已持仓：增加 amount。
  * 扣钱：cash 减少（包含交易额和手续费）。
* 卖出 (_sell_stock):
  * 减少 amount。
  * 加钱：cash 增加（扣除手续费后）。
  * 细节：代码中使用了 np.isclose 来判断是否清仓，防止浮点数计算误差导致卖出后还剩 0.0000001 股这种情况。


B. 资产估值 (calculate_value)

你需要知道现在自己一共多少钱（用于计算收益率）。

* calculate_stock_value(): 遍历所有持仓股票，数量 * 价格 求和。
* calculate_value(): 股票总市值 + 现金。


C. 结算机制 (settle_start / settle_commit)

这是 Qlib 为了模拟真实市场（如 A 股的 T+1 制度）而设计的机制。

* T+0 现金可用：卖出股票的钱，马上就能拿来买别的。
* T+1 现金可用（A股模式）：

  1. 在交易开始前调用 settle_start('cash')：创建一个临时的小金库 cash_delay。
  2. 当天卖出股票得到的钱，不会直接进 cash，而是进 cash_delay。这意味着你当天不能用这笔钱继续买入。
  3. 交易结束后（或次日开始前）调用 settle_commit()：把 cash_delay 里的钱正式转入 cash，这时候才能用。

3. 辅助功能

* check_stock: 检查是否持有某只股票。
* get_stock_weight_dict: 获取当前持仓权重（例如：茅台占我总资产的 30%）。这个通常用于策略计算“我想把仓位调整成什么样”。
* fill_stock_value: 回测开始时，如果初始就有持仓，需要去拉取历史数据填补这些股票的当前价格。

4. 特殊变体：InfPosition

代码最后还有一个 InfPosition 类。

* 含义: Infinite Position（无限账户）。
* 用途: 它的现金和持仓量都是无限大 (np.inf)。这通常用于生成随机订单或者测试环境，即你不希望策略因为“没钱了”或“没货了”而停止交易，你想单纯测试信号生成的逻辑。


### 总结

在 Qlib 的回测流程中：

* Strategy 产生交易信号。
* Executor 执行交易。
* Position 负责记账，确保你的现金和股票数量是加减正确的，算出的收益率是真实的。


## `TopkDropoutStrategy`

path = `Qlib/qlib/qlib/contrib/strategy/signal_strategy.py`

是 Qlib 中一个非常经典且常用的基本策略。它的核心逻辑是：每天持有预测分数最高的 K 只股票，并定期轮换掉其中最差的几只。

这种策略模拟了一种“优胜劣汰”的动态持仓管理方式。下面我为你详细拆解它的实现逻辑：

1. 核心设计理念
* Top-K: 始终希望持仓组合里是预测分（Signal）最高的 K 只股票。
* Dropout (轮换): 并不是每天把所有股票都换一遍（那样交易成本太高），而是每天只换掉 n_drop 只股票。
  * 卖出：把自己持仓里预测分变得最差的 n_drop 只卖掉。
  * 买入：从没持有的股票里，选预测分最高的 n_drop 只买入。
2. 关键参数解析 (__init__)
* topk: 目标持仓数量（例如：持仓 50 只）。
* n_drop: 每天轮换数量（例如：每天换仓 5 只）。
* method_sell / method_buy: 轮换策略。
* "bottom"/"top": 严格按照分数选最差的卖、最好的买（最常用）。
* "random": 随机卖或买（用于对比测试）。
* hold_thresh: 最小持仓天数限制。防止频繁交易，比如刚买一天就卖，导致手续费爆炸。
* only_tradable: 是否只考虑当日可交易的股票（停牌的处理）。

3. 核心决策逻辑 (generate_trade_decision)

这是策略的灵魂函数，它在每一个交易日都会被调用。以下是它的执行步骤：

第一步：准备数据

1. 获取时间: 确定今天是哪个交易日 (trade_step)。
2. 获取信号: 拿到模型对全市场股票的打分 (pred_score)。
3. 筛选股票: 如果设置了 only_tradable=True，先过滤掉今天停牌的股票，不考虑买卖它们。

第二步：确定“理想持仓”与“待轮换名单”

策略需要计算三个名单：

1. Current (当前持仓): 账户里现在有的股票。`current_stock_list`
2. Last (当前持仓的排名): 把当前持有的股票按预测分从高到低排好序。`last`
3. Today (今日候选): 市场上没持有的股票里，分数最高的那些。`today`长度为 topk+ n_drop。


第三步：生成轮换逻辑 (Dropout)

这里是代码最复杂也最精妙的地方：

* 计算卖出名单 (sell):
  * 将当前持仓 (Last) 和今日候选 (Today) 合并，看谁的分数高。
  * 如果当前持仓里有股票掉出了前 TopK 的范围（实际上是掉到了所有候选名单的最后 n_drop 名），就把它加入 sell 列表。
  * 简单理解：持有股票的分数跌得太惨，就卖掉。
* 计算买入名单 (buy):
  * 从 Today (外面最好的股票) 里，选出分数最高的填补卖出的空缺。

第四步：生成卖出订单 (sell_order_list)

* 遍历 sell 名单：
  1. 检查停牌: 如果今天停牌，卖不了，跳过。
  2. 检查持仓天数 (hold_thresh): 如果这只票才买了 1 天，而你要求至少拿 5 天，那即使它分数跌了也不能卖，跳过。
  3. 生成订单: 计算卖出数量（通常是全卖），生成 SELL 订单。
  4. 预扣持仓: 代码中会模拟更新 current_temp 和 cash，算出卖了之后手里变现了多少钱，方便后面算能买多少。



第五步：生成买入订单 (buy_order_list)

计算可用资金：

* 总资金 = 卖出变现后的现金。
* 每只新股分配资金 = 总资金 * risk_degree / 待买股票数。risk_degree 通常小于 1，表示不把所有钱都用来买新股，留点现金备用。
* 注：这里是等权重买入。即如果有 5 只新股，每只分 1/5 的钱。

遍历 buy 名单：

1. 检查停牌: 停牌买不进，跳过。
2. 计算数量: 用分配的资金除以当前股价，并根据 trade_unit (比如 100 股一手) 取整。
3. 生成订单: 生成 BUY 订单。


### 总结

`TopkDropoutStrategy` 是一个基于排名的、定额轮换的、等权重构建的策略。

优点: 逻辑简单稳健，能够持续捕获模型预测的头部效应，同时通过 n_drop 控制换手率，避免交易成本过高。

缺点: 资金分配比较简单粗暴（等权重），没有考虑协方差矩阵做风险最小化（那是 `EnhancedIndexingStrategy` 做的事




## Executor中使用Yield来兼容RL DOING

查看博客：[blog](https://qlib.readthedocs.io/en/latest/component/highfreq.html)

实践代码: [Code](train_model/nest_decition.py)

目前还是有些问题，使用大量数据，这个方法占用内存过高且数据处理极慢；使用少量数据后，有数据缺失问题。还需要FIX

## 生成结果：

```txt
backtest loop: 100%|███████████████████████████████████████████████████████████| 871/871 [00:40<00:00, 21.60it/s]
[2312832:MainThread](2026-01-27 20:46:02,409) INFO - qlib.workflow - [record_temp.py:515] - Portfolio analysis record 'port_analysis_1day.pkl' has been saved as the artifact of the Experiment 111719561171071834
'The following are analysis results of benchmark return(1day).'
                       risk
mean               0.000477
std                0.012295
annualized_return  0.113561
information_ratio  0.598699
max_drawdown      -0.370479
'The following are analysis results of the excess return without cost(1day).'
                       risk
mean               0.000619
std                0.005625
annualized_return  0.147363
information_ratio  1.698290
max_drawdown      -0.085673
'The following are analysis results of the excess return with cost(1day).'
                       risk
mean               0.000465
std                0.005623
annualized_return  0.110718
information_ratio  1.276433
max_drawdown      -0.088253
[2312832:MainThread](2026-01-27 20:46:02,439) INFO - qlib.workflow - [record_temp.py:540] - Indicator analysis record 'indicator_analysis_1day.pkl' has been saved as the artifact of the Experiment 111719561171071834
'The following are analysis results of indicators(1day).'
     value
ffr    1.0
pa     0.0
pos    0.0
Downloading artifacts: 100%|███████████████████████████████████████████████████████| 1/1 [00:00<00:00, 12.48it/s]
[2312832:MainThread](2026-01-27 20:46:52,867) INFO - qlib.timer - [log.py:127] - Time cost: 0.001s | waiting `async_log` Done
```

## 结果分析


Qlib 回测结果的输出分为三部分，分别对应基准收益（Benchmark）、不含费用的超额收益（Excess Return without Cost）和含费用的超额收益（Excess Return with Cost）。

下面逐项解释这些指标的含义：

1. 基准收益分析 (Benchmark Return)

这是你设置的参考标准（代码中为 SH000300，即沪深300指数）在回测期间（2017-01-01 到 2020-08-01）的表现。

* mean (0.000477): 日均收益率。
* std (0.012295): 收益率标准差（波动率）。数值越大，代表市场波动越剧烈。
* annualized_return (0.113561): 年化收益率。约为 11.36%。说明这段时间沪深300指数平均每年涨了 11% 左右。
* information_ratio (0.598699): 信息比率（通常用于衡量超额收益，这里单独对基准算也就是夏普比率的一个变体），衡量单位风险下的收益。0.6 左右属于正常市场表现。
* max_drawdown (-0.370479): 最大回撤。约为 -37.05%。说明如果你买入持有沪深300，这段时间最惨的时候账面资产缩水了 37%。

2. 不含费用的超额收益 (Excess Return without Cost)

这是你的策略跑赢基准的部分（策略收益 - 基准收益），不计算交易成本（佣金、印花税、冲击成本）。这就代表了你模型预测能力的“纯理论上限”。

* mean (0.000619): 日均超额收益。
    * 这是最重要的指标之一。正数代表平均每天比大盘多赚 0.06%。
* annualized_return (0.147363): 年化超额收益。约为 14.7%。
  * 这意味着你的策略在理论上每年比沪深300多赚 14.7%。
* information_ratio (1.698290): 信息比率 (IR)。
    * 非常关键的指标。IR = 超额收益 / 跟踪误差。
    * 通常 IR > 1.5 就被认为是比较优秀的策略，IR > 2 则非非常强。你这里是 1.70，说明模型选股能力很不错。
* max_drawdown (-0.085673): 超额收益的最大回撤。
    * 约为 -8.5%。也就是说，即使在策略表现最差的时候，跑输大盘的幅度最大也只有 8.5%。



3. 含费用的超额收益 (Excess Return with Cost)

这是扣除了交易成本（你在代码中设置了 open_cost: 0.0005 等）后的真实跑赢基准的能力。这是最接近实战的评估指标。

* annualized_return (0.110718): 年化超额收益。约为 11.07%。
  * 对比不含费用的 14.7%，说明交易成本吃掉了约 3.6% 的年化利润。
  * 最终你的策略表现 = 基准收益 (11.36%) + 超额收益 (11.07%) ≈ 22.4% 的年化总回报。
* information_ratio (1.276433): 扣费后 IR。
  * 从 1.70 降到了 1.27。依然是一个可用的策略（通常实盘能做到 IR > 1 就很好了）。
* max_drawdown (-0.088253): 最大回撤 -8.8%。对比不含费的回撤变化不大，说明交易成本对回撤的影响较小。

4. 换手指标 (Indicator Analysis)

* ffr (1.0): Fulfilled Rate (成交率)。1.0 代表所有发出的订单都成功成交了（回测里通常是满成交，除非设置了极其严格的撮合限制）。
* pa (0.0): Price Advantage (价格优势)。通常用于算法交易分析，日级回测一般为0。
* pos (0.0): Position (持仓相关性指标)。这里数值为0可能是具体的特定指标未触发，一般日频回测重点关注 turnover (换手率)，这里似乎没有直接显示换手率，可能包含在其他详情文件中。

总结评价
这是一个不错的策略结果：

跑赢了大盘：扣费后每年还能比大盘多赚 11%。

稳定性尚可：IR = 1.27，说明超额收益不是靠运气或极端赌博得来的，而是比较稳定的。

回撤控制：相比大盘 -37% 的回撤，你的策略把超额回撤控制在 -8.8% 以内，说明风控做得还可以。