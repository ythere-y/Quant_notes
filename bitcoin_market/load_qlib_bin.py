import qlib

qlib.init(provider_uri="./qlib_bin")

# 获取所有币种的收盘价测试一下
from qlib.data import D

print(D.features(D.instruments("all"), ["$close"]))
