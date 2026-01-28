

## 使用预设的LSTM模型进行整个流程

配置文件：

[LSTM_Config](train_model/workflow_config_lstm_Alpha158.yaml)

运行命令:

```bash
qrun workflow_config_lstm_Alpha158.yaml --experiment_name lstm_Alpha158
```

平台检测：

```bash
mlflow ui
```


模型训练后的评测指标：

`{'IC': 0.0310, 'ICIR': 0.219, 'Rank IC': 0.0459, 'Rank ICIR': 0.341}`


重点关注: `Rank IC (0.0459)`。
解读: 这个值非常棒！一般来说，`Rank IC > 0.02` 就已经是一个有效的阿尔法因子了，`0.045` 属于强因子。这说明你的 LSTM 模型确实学到了东西，它预测的分数和未来的真实收益有显著正相关。