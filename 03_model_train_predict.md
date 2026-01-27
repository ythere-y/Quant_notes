# GBDT 模型训练-预测

## 核心流程图解

```mermaid
graph TD
    A[Qlib DatasetH] -->|dataset.prepare| B[Pandas DataFrame （Feature & Label）]
    B -->|Check Logic| C{Label维度检查}
    C -->|多维?| D[Error: LGBM只支持单列Label]
    C -->|一维| E[Split X, y]
    E -->|Create lgb.Dataset| F[LightGBM 专用二进制格式]
    F -->|lgb.train| G[训练出的模型]
```

详见 `Qlib/qlib/qlib/contrib/model/gbdt_model.py` 。

## 关键代码解析：如何喂数据？

这部分逻辑主要在 `_prepare_data` 方法中。LightGBM 无法直接吃 Qlib 的 DatasetH 对象，所以必须进行转换。


第一步：从 Qlib 拿到 DataFrame

```python
# 这里的 dataset 是 Qlib 的 Dataset 对象
# "train" 是请求的时间段
# col_set=["feature", "label"] 表示我要拿特征X和标签Y
df = dataset.prepare(key, col_set=["feature", "label"], data_key=DataHandlerLP.DK_L)
```

* df 是一个巨大的 DataFrame。
* Index 是 MultiIndex (instrument, datetime)。
* Columns 分为两组：Feature 列（如 Ref($close,1)）和 Label 列（如 Ref($close, -1)）。

第二步：拆分 X 和 y

```python
x, y = df["feature"], df["label"]
```

* 这里利用了 Pandas 的 MultiIndex 列索引，直接切分出特征集 X 和 目标集 y。

第三步：降维处理（重要细节）

```python
# LightGBM 要求 Label 必须是 1D 数组 (n_samples, )
# 而 Qlib 出来的 y 可能是 DataFrame (n_samples, 1)
if y.values.ndim == 2 and y.values.shape[1] == 1:
    y = np.squeeze(y.values) # 压扁成一维数组
```


第四步：封装成 LightGBM 格式

```python
# lgb.Dataset 是 LightGBM 自己的数据容器，在此处会进行内存优化（Binning）
# free_raw_data=False 防止数据被过早释放
ds_l.append((lgb.Dataset(x.values, label=y, weight=w, free_raw_data=False), key))
```

x.values 直接取出了 DataFrame 底层的 Numpy 数组喂给 LightGBM。

TODO:去学习 lgb.Dataset做了什么内存优化。


## 模型训练 (fit) 与 预测 (predict)


实践代码在[text](train_model/inspect_predict.py)

### Fit:

代码：`lgb.train(self.params, ds[0], ...)`
这就是标准的 LightGBM 训练 API。它接收上面做好的 lgb.Dataset，并在 valid_sets 上做早停（Early Stopping）。

亮点：它注册了 R.log_metrics 回调，这样训练过程中的 Loss 曲线会自动记录到 MLflow/Qlib Recorder 中。


### Predict:

代码：`self.model.predict(x.values, num_iteration=self.best_iteration_)`

但是这里在一个实验 `R` 中，所以可以直接用 `SingalRecord` 来记录预测结果。


