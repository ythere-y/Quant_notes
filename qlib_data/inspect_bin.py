import numpy as np
import struct
from pathlib import Path
from rich import print

# 假设路径: 你的数据目录/features/sh600000/close.day.bin
file_path = Path(
    "/home/huchao/.qlib/qlib_data/cn_data/features/sh600000/close.day.bin"  # 请替换为实际路径
)
try:
    print(file_path)
    with open(file_path, "rb") as f:
        # 读取每4个字节作为一个 float32
        # Qlib 的数据通常存储为 float32 (32位的小数)
        data = np.fromfile(f, dtype=np.float32)

    print(f"Total data points: {len(data)}")
    print(f"First 10 close prices: {data[:10]}")
    print(f"Last 10 close prices: {data[-10:]}")

except FileNotFoundError:
    print("找不到文件，请确认 qlib 数据是否已下载并修改 `file_path`。")
