# 检查目标目录是否已经存在，如果存在，则跳过python脚本的执行


if [ -d "./qlib_bin/1d" ]; then
    echo "Directory ./qlib_bin/1d already exists. Skipping data transformation."
else

    python dump_bin.py dump_all \
        --data_path ./csv_data/1d \
        --qlib_dir ./qlib_bin/1d \
        --include_fields open,high,low,close,volume,factor

fi


if [ -d "./qlib_bin/1m" ]; then
    echo "Directory ./qlib_bin/1m already exists. Skipping data transformation."
else

    python dump_bin.py dump_all \
        --data_path ./csv_data/qlib_standard_csv/1min \
        --qlib_dir ./qlib_bin/1m \
        --include_fields open,high,low,close,volume,factor \
        --freq min
fi