# yaml配置文件

[查看yaml文件](../Qlib/qlib/examples/benchmarks/LightGBM/workflow_config_lightgbm_Alpha158_csi500.yaml)

1. 基础环境配置 (qlib_init)这部分用于初始化 Qlib 的全局运行环境。

    provider_uri: 本地量化数据存储的路径（包含OHLCV等原始行情）。

    region: 设置为 cn，表示使用中国 A 股市场的交易规则（如 T+1 交易、涨跌停限制等）。

2. 全局锚点配置 (Anchors)
    
    使用 & 符号定义变量名，方便后续使用 * 引用，避免重复输入。

    market: 股票池，这里选取的是 中证500 (csi500) 指数成份股。

    benchmark: 基准收益率，对比对象是 中证500指数 (SH000905)。

3. 数据处理器配置 (data_handler_config)

    定义了数据的处理逻辑。

    start_time / end_time: 整个数据集的时间跨度。

    fit_start_time / fit_end_time: 专门用于计算特征缩放（如标准化）或归一化参数的时间区间。

    instruments: 作用对象，即前面定义的中证500成份股。

4. 策略与回测配置 (port_analysis_config)这部分决定了模型预测出分数后，如何进行调仓交易。

    策略 (Strategy)
    
    TopkDropoutStrategy: 一种常用的选股策略。

    topk: 50: 每天持仓分数最高的 50 只股票。

    n_drop: 5: 每次调仓时，强制卖出得分最低的 5 只（或随机 5 只，取决于具体实现），换入得分更高的新标的，增加组合流动性。

    回测引擎 (Backtest)

    account: 初始资金一亿元。

    limit_threshold: 0.095: 涨跌停板阈值（9.5%），防止在涨跌停时无法成交的虚假回测。

    open_cost / close_cost: 买入（万五）和卖出（千一点五）的手续费率。

    deal_price: close: 设定以当日收盘价作为成交价。

5. 核心任务配置 (task)
    
    这是配置文件的主体，包含模型选型和训练流程。

    模型 (Model)

    LGBModel: 使用 LightGBM（梯度提升决策树）作为预测模型。TODO:什么是LigthGBM模型？

    loss: mse: 目标是最小化均方误差（预测收益率与实际收益率的误差）。

    lambda_l1 / lambda_l2: 正则化参数，防止模型过拟合。

    num_leaves / max_depth: 树的复杂程度控制。

    数据集 (Dataset)

    Alpha158: 自动调用 Qlib 内置的 158 个经典量化因子（基础价量因子）。TODO:什么是Alpha158因子？

    segments: 数据切割方案：

    Train: 2008-2014年（用于训练模型）。

    Valid: 2015-2016年（用于调参，防止过拟合）。

    Test: 2017-2020年（完全不参与训练的样本外测试）。

6. 记录与分析 (record)
    
    定义实验结束后生成哪些报告。

    SignalRecord: 记录模型对每只股票每天生成的预测信号（Prediction Score）。

    SigAnaRecord: 信号分析（如：预测分数与实际收益率的相关性 IC/ICIR）。TODO:这些指标是什么意思？TODO:信号分析是什么，什么是信号？

    PortAnaRecord: 投资组合分析（如：累计收益率、最大回撤、夏普比率等）。TODO:这些指标分别是什么意思？

## 总结

该配置文件描述了一个标准的量化机器学习实验：

基于Alpha158因子。

使用LightGBM算法预测中证500成份股的收益。

通过Top-50 剔除策略进行模拟交易。

最终在 2017-2020 年这段时间内验证策略的赚钱能力。


# 高性能算子

[算子列表文件](../Qlib/qlib/qlib/data/ops.py)


# 数据层(Data):Qlib 的基石

Alpha158是如何计算的

其实就是定义了一些feature和计算方法，这些feature在`Qlib/qlib/qlib/contrib/data/loader.py`中的 `Alpha158DL.get_feature_config()` 中定义。至于其中的processor，目前看来只是使用了默认的两个 `DropnaProcessor` 和 `CSZScoreNorm`。

`DropnaProcessor` 用于删除缺失值，而 `CSZScoreNorm` 则是对数据进行横截面标准化处理。

数据存储/读取的优化 : [file_storage_notes](./file_storage.md)

# Processor

为什么Processor要提供fit和proc两个步骤?

这是一个非常好的问题。理解 fit（拟合/学习）和 process（处理/转换）的分离，是理解量化数据预处理中 **“防止未来信息泄露”**（Look-ahead Bias）的关键。

在 Qlib 中，许多通过 Processor 实现的数据清洗或特征工程操作，都需要先统计数据的分布特征（如均值、方差），然后再用这些特征去转换数据。


## 案例

以下是三个最典型的应用场景，必须使用先 fit 再 process：

1. Z-Score 标准化 (ZScoreNorm)

这是最常见的例子。标准化的公式是：

$x' = \frac{x-\mu}{σ}$

* 为什么要 Fit？

    你需要先算出训练集数据的均值 (μ) 和 标准差 (σ)。这两个值就是 fit 过程产生的“内部参数”。

* 如果不 Fit 会怎样？
    
    如果在训练集、验证集、测试集上分别独立计算均值和方差，那么你在测试集上做标准化时，就实际上用到了测试集本身的信息（由于你知道了测试集的整体分布）。这在真实交易中是不可能的，因为你无法预知明天的价格分布。

* 正确做法：

    1. Fit: 在 `2008-2010` (训练集) 上运行 `fit`，记住这三年的 
$μ_{train}$
 和 
$σ_{train}$。
    2. Process:
        
        * 用 $μ_{train}$, $σ_{train}$  转换 `2008-2010` 的数据（训练）。
        * 用同样的 $μ_{train}$, $σ_{train}$  转换 `2011` 的数据（测试）。
   * 这样，2011 年的数据虽然是新的，但处理标尺是旧的（历史经验），符合真实场景。
​

2. 缺失值填充 (Fillna)

假设有一种策略是用“过去一段时间的中位数”来填充缺失值。

* 即使是简单的填充也需要 Fit：

    如果我想用“训练集该因子的中位数”来填充所有空缺。

* 场景：

    假设 Factor A 在训练集中位数是 0.5。到了测试集（未来），如果有一天 Factor A 缺失了，我不能看测试集那天的分布（那是作弊），我只能用我知道的历史知识（0.5）去填补它。

* Qlib 实现：CSZScoreNorm (Cross Sectional) 一般不需要跨时间 Fit（因为它只看当天的横截面），但时间序列相关的填充就需要。


3. 数据离散化/分箱 (Discretization)

比如你想把某个因子映射到 0~9 的整数区间（Binning）。

* Fit 的作用：

    确定分箱的边界（Edges）。比如：[-∞, -0.05, 0.05, +∞] 对应 [0, 1, 2]。这些边界必须完全由训练数据确定。

* Process 的作用：

    当新的测试数据进来（比如是一个 0.03 的值），你需要用已经确定的边界去判断它属于第几个箱子（它应该属于箱子 1）。你不能根据测试数据重新划定边界，否则你的模型输入分布就会发生漂移，导致训练好的模型失效。

## 代码中的体现


在 Qlib 的配置（YAML）中，你通常会看到 learn_processors 和 infer_processors 的区分，这就是为了贯彻这个逻辑：

```yaml
data_handler_config:
    fit_start_time: "2008-01-01"
    fit_end_time: "2020-01-01"
    
    # 这里定义的处理器会在 fit_start_time 到 fit_end_time 之间运行 fit()
    # 比如算出了 mu=0.02, sigma=0.01
    learn_processors:
        - class: ZScoreNorm
          kwargs:
              fit_start_time: "2008-01-01"
              fit_end_time: "2020-01-01"
    
    # 推理阶段（测试/回测），直接使用 learn_processors 里算好的参数
    # 不会重新 fit，只会 transform (process)
    infer_processors:
        - class: ZScoreNorm
          kwargs:
              fit_start_time: "2008-01-01"
              fit_end_time: "2020-01-01"
```

## 一句话总结

fit 定义了你看待世界的“标尺”（基于历史经验），process 是用这把“标尺”去衡量所有数据（无论是历史的还是未来的）。

