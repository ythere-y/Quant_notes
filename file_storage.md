
# Qlib数据存储结构


![performance](./imgs//Qlib_performance.png)

如图所示，Qlib 在数据读取性能上比其他主流方案更优秀。

打开 `qlib/data/storage/file_storage.py`。
找到 `FileFeatureStorage` 类。
看它的 `__getitem__` 或 `read` 方法，你会看到它是如何使用 `np.memmap` 或者 `struct.unpack` 来实现底层读取的。这将是你理解“高性能”最直观的窗口。

我们将从设计原理、物理文件结构、查看工具三个维度来剖析它。

1. 核心技术与优化原理

    Qlib 不使用 CSV、HDF5 或 SQL 数据库，而是自研了一套基于 **二进制文件（Binary）** 的列式存储结构。

    * 列式存储 (Columnar Storage):
        * 原理：将同一特征（如 close 价格）的所有时间点数据存在一起，而不是将同一天（如 2020-01-01）的所有特征存在一起。
        * 优化：量化模型训练时，通常需要读取某个因子过去几年的历史数据。列式存储使得读取连续内存块成为可能，极大地减少了磁盘 I/O 次数。
    * 紧凑的二进制打包:
        * Qlib 将数据直接打包成 float32（甚至更低精度）的二进制流，没有 CSV 那样的文本解析开销，文件体积通常只有 CSV 的 1/3。
    * 日历与数据分离:
        * 通过 Calendar 文件维护时间索引，通过 Instrument 文件维护股票池，而实际的行情数据只需存储纯数值。这种分离使得索引查找非常快（O(1) 复杂度）。
    * 内存映射 (Memory Mapping, mmap):
        * 利用操作系统的 mmap 技术，将硬盘上的二进制文件直接映射到虚拟内存地址空间。这意味着如果数据已经热在内存里，读取速度就是内存访问速度；如果不在，操作系统负责按需加载页，无需 Python 层面的 read() 调用。

2. 物理文件结构探秘

    请打开你的终端或文件管理器，进入你的数据目录（通常是 ~/.qlib/qlib_data/cn_data 或者你在配置文件里指定的 provider_uri）。

    Qlib 的基础数据遵循了 OHLCV 标准模型（Open, High, Low, Close, Volume），外加中国市场特有的 vwap（均价）和 factor（复权因子）。

    一个标准的 Qlib 数据集结构如下：

    ```
    cn_data/
    ├── calendars/              <-- 交易日历
    │   ├── day_future.txt      (纯文本，记录所有期货交易日期，包括未来的)
    │   └── day.txt             (纯文本，记录所有交易日期)
    ├── features/               <-- 行情特征数据 (核心!)
    │   ├── sh600000/           (每只股票一个文件夹)
    │   │   ├── open.day.bin    (开盘价)
    │   │   ├── close.day.bin   (收盘价)
    │   │   ├── high.day.bin    (最高价)
    │   │   ├── low.day.bin     (最低价)
    │   │   ├── volume.day.bin  (成交量,单位: 股)
    │   │   ├── amount.day.bin  (成交额,单位: 元)
    │   │   ├── vwap.day.bin    (成交量加权平均价=amount/volume)
    │   │   ├── factor.day.bin  (复权因子,中国股市常有分红送股（Split/Dividend），导致股价“跳水”。为了保持价格连续性以便模型训练，需要进行“复权”。)
    │   │   ├── adjclose.day.bin (复权收盘价=close*factor)
    │   │   └── change.day.bin  (涨跌幅=adjclose的日度变化率)
    │   └── sz000001/
    ├── financials/            <-- 财务数据 (可选,非核心)
    │   ├── sh600519/          (财报数据是稀疏的，一般每个季度发布一次，所以存储结构稍有不同，使用data文件存储数据，使用index文件存储该数据对应的发布时间点，因为实践中，3月31日的财报数据一般在4月中旬才发布)
    │   │   ├── roewa_q.data   (净资产收益率)
    │   │   ├── roewa_q.index (索引文件)
    │   │   ├── yoyni_q.data (同比净利润增长率)
    │   │   └── yoyni_q.index (索引文件)
    └── instruments/            <-- 股票池定义
        ├── all.txt             (记录每只股票的上市/退市时间)
        └── csi300.txt          (记录成分股的时间区间)
    ```

    动手验证：查看 .bin 文件
    
    .bin 文件是人类不可读的，但我们可以用 Python 的 struct 模块或者 numpy 来读取它。

    创建脚本 `qlib_data/inspect_bin.py`：


3. 如何查看与转换数据 (官方工具)

    Qlib 提供了官方脚本来处理这些二进制数据，这也是你未来做 "Contribution" 或者增加新数据源必须掌握的。

    3.1. 使用 ExpressionCache (在代码中查看)

    这是最常用的方式，通过 Qlib 的表达式引擎直接读取。

    `qlib_data/inspect_expression_cache.py`：    

    这里用到的技巧：

        3.1.1. Calendar与数据分离
        
        `Qlib/qlib/qlib/data/storage/file_storage.py`中的 `FileCalendarStorage.__getitem__()` 方法，首先通过 `rb` 模式读取数据文件，然后 `fp.seek()` 定位到开始位置，再之后 `np.frombuffer(fp.read(4*size),dtype='<f')` 读取 float32 数据。`np.frombuffer`直接在目标内存创建 ndarray，避免了冗余的内存拷贝。 `<f` 表示小端序的 float32，这个认定了 Qlib 数据的存储格式，防止在不同平台间出现兼容性问题，因为有些平台是大端序，那么会默认用大端序读取数据，导致结果错误。在从datetime转为index的过程中，用到了二分查找， `bisect.bisect_left()`，时间复杂度为 O(logN)，非常高效。用来找到对应日期在calendar中的位置，日历的index就是数据的index。


        3.1.2. 缓存机制
        
        `Qlib/qlib/qlib/data/base.py`中的 `Expression.load()` 方法，用了cache来加速数据读取。cache使用的 `key= (experssion,instrument,start_index,end_index,freq)`。 举例： `key =("$close", "sh600000", 3646, 3689, "day")`。

        3.1.3 并发读取

        `Qlib/qlib/qlib/data/data.py`中的 `DatasetProvider.dataset_processor` 方法，用了ParalleExt来并发读取数据，最后再concat到一起。

    3.2. 数据转换工具 (Csv <-> Qlib Bin)
    
    如果你想把自己的数据（比如比特币数据）放进 Qlib，你需要用到 dump_bin.py。

    查看脚本：qlib/scripts/dump_bin.py

    常用命令：

    ```bash

    # 将 CSV 数据转换为 Qlib Bin 格式
    python qlib/scripts/dump_bin.py dump_all \
        --csv_path /path/to/your/csv_data \
        --qlib_dir /path/to/target/qlib_data \
        --include_fields open,close,high,low,volume
    ```


    流程解析：

    1. 扫描
       1. 读取所有csv文件，提取出时间范围，生成全局日历，这个数据集会生成一个独立的calendar。
    2. 转存日历与instrument表
       1. 保存所有交易日
       2. 保存所有股票的上市/退市时间
    3. 转存feature数据（并行处理）
       1. 对数据进行填充，结合目前的上市/退市时间，对前后进行填充，保证每个日历index都可以对应到一个值（为什么要这样浪费空间？因为这样可以极大地简化后续的索引计算逻辑，避免在读取数据时频繁地进行边界检查和条件判断，从而降低系统复杂度。）
       2. 对中间的缺失值进行填充
    


    支持三种模式：

    1. `dump_all`：将整个 CSV 目录转换为 Qlib Bin 格式。
    2. `dump_fix`：不会修改已有calendar，而是根据重复的旧日期，对数据进行修正。
    3. `dump_update`：对于新日期，进行追加；对于重复的旧日期，进行覆盖修正


## 总结：Qlib 数据层的优势

Compact (紧凑): Float32 二进制，无冗余头部，极省空间。

Mmap-friendly (内存映射友好): 适合操作系统缓存，热数据读取极快。

Column-oriented (列式): 完美契合“因子计算”的场景（例如计算 Mean($close, 5) 时，只需要连续读取 close.bin，不需要把 volume, high 等不想干的数据读进内存）。
下一步建议


# 关于Qlib数据层的疑问

## 这样切片读取是否有必要

calendar文件大小为 55K，一个股票的一个feature数据文件为 20K，都是很小的文件，这样分阶段地去处理，是否有必要？能带来什么好处？

答：


### 内存爆炸（Memory Explosion）

考虑训练模型的场景，训练一个Batch Size=1024的模型，需要从1000只股票中读取数据，每个股票取过去30天的数据构建Tensor：

* 如果用方案 A (全读)：

    为了取那一点点数据，你需要把 1000 个文件的全部历史数据加载到内存里。
    $ 1000 \times 20KB \times 5 = 100MB $
    所以需要瞬间申请 100MB 内存，如果同时存在 10 个 Worker 进程，1GB 内存瞬间被吃光。

* 如果用方案 B (Seek)：

    只读取需要的窗口。
    $ 1000 \times (30 \times 4bytes) \approx 120KB $
    10 个 Worker 进程同时进行，也只需要 1.2MB 内存。

### 操作系统页缓存 (OS Page Cache) 的竞争

既然文件只有 20KB，OS 不是会自动把它们都在内存里 Cache 住吗？

问题：内存是有限的。

如果你的全部数据有 50GB（全 A 股 + 分钟线数据），而你的物理内存只有 32GB。

全读模式会疯狂地把旧的 Cache 挤出去（Cache Eviction），导致缓存抖动。

Seek 模式只触碰那一小块数据，OS 会更倾向于把这些“热点数据页”留在 Cache 里，Cache 命中率更高。

### Python 的 GC 压力

全读模式意味着你会频繁地根据文件内容创建几万个 numpy.ndarray 对象（哪怕是很小的），用完切片后扔掉。

这会给 Python 的垃圾回收器（Garbage Collector）带来巨大的压力，造成程序时不时的“卡顿”（Stop-the-world）。

### 实测结论

对于回测 (Backtest)：

因为回测是按天线性推进的，全读缓存起来确实可能更快（Qlib 也有 Dataset Cache 机制支持整个加载）。

对于深度学习采样 (Random Sampling)：

这是 Qlib 优化的重点。在随机采样（Random Batch）训练时，数据的访问是随机跳跃的。
此时，Seek (只取所需) 的性能 >>> Load All (读入冗余)。
