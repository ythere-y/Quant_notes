你好！很高兴看到你对 Qlib 感兴趣。Qlib 是微软开源的一个非常优秀的 AI 量化投资平台，也是目前业界（尤其是互联网大厂下的 AI Lab）和学术界非常有影响力的框架。深度掌握它对于你找量化开发（Quant Dev）或量化研究（Quant Researcher）的实习与工作都极具含金量。

基于对 Qlib 源码结构的分析，为你规划了一条从入门到源码级掌握的学习路径，并结合增加实习竞争力提供具体建议。

## 第一阶段：跑通流程，建立感性认识（1-3天） DONE

你的首要任务是让代码跑起来，理解一个完整的 AI 量化工作流（Workflow）长什么样。

1. 运行入门脚本：

重点关注 `qlib/examples/workflow_by_code.py`。
这个脚本展示了 Qlib 最核心的组件：初始化 -> 数据加载 (Dataset) -> 模型训练 (Model) -> 信号生成 (Signal) -> 回测 (Backtest)。

任务：在你的环境中成功运行此脚本，生成回测报告。

2. 理解配置文件：

Qlib 很多时候是通过 YAML 配置文件驱动的（如 qrun xxx.yaml）。
任务：阅读 `qlib/examples/benchmarks/LightGBM/workflow_config_lightgbm_Alpha158.yaml`，弄清楚 data_handler_config、task、record 各部分在控制什么。


## 第二阶段：核心组件拆解，深入原理（1-2周）

这是拉开差距的关键。面试官通常会问底层实现细节，而不仅仅是“怎么调用”。请按照以下顺序深入源码：

1. 数据层（Data）：Qlib 的基石 DONE

Qlib 最强大的地方在于它的数据处理和表达式引擎。

* 学习目标：理解 `Alpha158` 是怎么计算出来的。

* 查看代码：

  * `qlib/contrib/data/handler.py`: 查看 Alpha158 类。注意它的标签定义 `Ref($close, -2)/Ref($close, -1) - 1`（这代表 T+1 到 T+2 的收益率，为什么不是 T 到 T+1？因为 T 日只能在收盘后拿到数据，T+1 才能交易）。
  * 核心概念：Qlib 的表达式引擎（Expression Engine）。尝试理解 Ref, Mean, Std 等操作符是如何在 C++ 层或 Python 层高效计算的。

2. 模型层（Model）：预测的核心 DONE

* 学习目标：如何自定义一个模型。

* 查看代码：
  * `qlib/model/base.py`: 定义了 fit 和 predict 接口。
  * `qlib/contrib/model/gbdt.py`: 看看它是怎么把 Pandas DataFrame 喂给 LightGBM 的。
  * 核心概念：Dataset 接口。理解 DatasetH（Handler Dataset）是如何通过 prepare("train") 返回特征矩阵（X）和标签（y）的。


3. 策略与回测（Strategy & Backtest）：交易模拟 DONE

* 学习目标：信号（Signal）是如何变成持仓（Position）的。
* 查看代码：
    * `qlib/strategy/base.py`: 这里的 `generate_trade_decision` 是策略的灵魂。
    * `qlib/contrib/strategy/signal_strategy.py`: 重点看 `TopkDropoutStrategy`，这是最常用的策略（选预测分最高的 Top K 股票）。
    * `qlib/backtest/executor.py`: 了解 `SimulatorExecutor` 如何按天（Day）撮合交易。


## 第三阶段：实战演练，从 Usage 到 Contribution（长期）

想要增加简历竞争力，你需要产出 **“不仅会用，还能改进”** 的经历。

1. 实现一个新的 Alpha 因子 FIXME
* 动作：找一篇经典的因子挖掘 paper（或者简单的均线策略），不用 Python 写循环，而是试着用 Qlib 的表达式语言（如 `Mean($close, 5) > Mean($close, 10)`）来实现它。
* 价值：展示你对 Qlib 数据处理流的理解以及因子挖掘能力。
2. 自定义模型（Model） DONE
* 动作：如果是做深度学习方向，尝试写一个适配器，把一个新的 PyTorch 模型（比如 Transformer 或 LSTM）封装成 Qlib 的 BaseModel。
    * 你需要继承 BaseModel，实现 fit（训练逻辑）和 predict（推理逻辑）。
    * 参考 `qlib/examples/benchmarks/Transformer` 下的代码。
* 价值：证明你有这类 pipeline 的工程化落地能力。

3. 深入理解“Rolling”机制
* 动作：研究 `qlib/examples/benchmarks_dynamic`。真实交易中，模型需要不断用新数据更新（Rolling Update）。
* 价值：这是业界最真实的场景，比静态回测更有说服力。

4. 参与开源贡献（Contribution）
* 初级：修复文档中的错别字、补充注释。
* 中级：添加新的数据集支持（Contrib Data）或修复 Issue 区的 Bug。
* 价值：简历上有一条 "Contributor to Microsoft/qlib" 会非常亮眼。

总结你的学习路径图

```mermaid
graph TD
    A[跑通 Demo] --> B[理解 Config 配置]
    B --> C{核心源码阅读}
    C -->|Data| D[DataHandler & Expression]
    C -->|Model| E[BaseModel & Adaptor]
    C -->|Strategy| F[SignalStrategy & Executor]
    C --> G[实战项目]
    G --> H[实现新因子/模型]
    G --> I[从源码层面通过魔改解决特定问题]
```