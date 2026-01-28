import qlib
from qlib.contrib.report import analysis_model, analysis_position
from qlib.workflow import R
from qlib.data import D
from qlib.utils import exists_qlib_data, init_instance_by_config
import pandas as pd

provider_uri = "qlib_bin/1d"  # target_dir
qlib.init(provider_uri=provider_uri, region="cn")
recorder = R.get_recorder(
    recorder_id="68b0519bab3b4e7bbe77bf53ae3faf9b", experiment_name="My_LSTM_TEST"
)

data_handler_config = {
    "start_time": "2022-01-01",
    "end_time": "2026-01-28",
    "fit_start_time": "2022-01-01",
    "fit_end_time": "2025-06-30",
    "instruments": "all",
    "infer_processors": [
        {
            "class": "FilterCol",
            "kwargs": {
                "fields_group": "feature",
                "col_list": [
                    "RESI5",
                    "WVMA5",
                    "RSQR5",
                    "KLEN",
                    "RSQR10",
                    "CORR5",
                    "CORD5",
                    "CORR10",
                    "ROC60",
                    "RESI10",
                    "VSTD5",
                    "RSQR60",
                    "CORR60",
                    "WVMA60",
                    "STD5",
                    "RSQR20",
                    "CORD60",
                    "CORD10",
                    "CORR20",
                    "KLOW",
                ],
            },
        },
        {
            "class": "RobustZScoreNorm",
            "kwargs": {"fields_group": "feature", "clip_outlier": True},
        },
        {"class": "Fillna", "kwargs": {"fields_group": "feature"}},
    ],
    "learn_processors": [
        {"class": "DropnaLabel"},
        {"class": "CSRankNorm", "kwargs": {"fields_group": "label"}},
    ],
    "label": ["Ref($close, -2) / Ref($close, -1) - 1"],
}
task = {
    "dataset": {
        "class": "TSDatasetH",
        "module_path": "qlib.data.dataset",
        "kwargs": {
            "handler": {
                "class": "Alpha158",
                "module_path": "qlib.contrib.data.handler",
                "kwargs": data_handler_config,
            },
            "segments": {
                "train": ["2022-01-01", "2025-06-30"],
                "valid": ["2025-07-01", "2025-10-31"],
                "test": ["2025-11-01", "2025-11-30"],
            },
            "step_len": 20,
        },
    }
}
dataset = init_instance_by_config(task["dataset"])

print(recorder)
pred_df = recorder.load_object("pred.pkl")
report_normal_df = recorder.load_object("portfolio_analysis/report_normal_1day.pkl")
positions = recorder.load_object("portfolio_analysis/positions_normal_1day.pkl")
analysis_df = recorder.load_object("portfolio_analysis/port_analysis_1day.pkl")

fig_list = analysis_position.report_graph(report_normal_df, show_notebook=False)

for _fig in fig_list:
    _fig.show()


fig_list = analysis_position.risk_analysis_graph(
    analysis_df, report_normal_df, show_notebook=False
)
for _fig in fig_list:
    _fig.show()

label_df = dataset.prepare("test", col_set="label")
label_df.columns = ["label"]
pred_label = pd.concat([label_df, pred_df], axis=1, sort=True).reindex(label_df.index)

fig_list = analysis_position.score_ic_graph(pred_label, show_notebook=False)
for _fig in fig_list:
    _fig.show()

fig_list = analysis_model.model_performance_graph(pred_label, show_notebook=False)
for _fig in fig_list:
    _fig.show()
