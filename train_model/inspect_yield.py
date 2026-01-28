def trader_strategy(initial_cash, market_data):
    """【最底层：老板】
    改为循环处理：根据传入的 market_data 列表，每天做一个决策
    """
    balance = initial_cash
    print(f"  [老板] 策略启动，初始资金: {balance}")

    # 模拟遍历每一天
    for day_idx, data in enumerate(market_data):
        print(f"\n--- 第 {day_idx + 1} 天 ({data['date']}) ---")

        # 1. 简单的策略逻辑：价格低于150买，高于150卖（仅作演示）
        if data["signal"] == "buy":
            decision = {"action": "buy", "stock": "AAPL", "count": 10}
        else:
            decision = {"action": "sell", "stock": "AAPL", "count": 10}

        # 2. 【关键点】发出指令并暂停，等待交易所反馈
        print(f"  [老板] 发出指令: {decision}")
        market_feedback = yield decision

        # 3. 恢复运行，处理反馈
        print(f"  [老板] 收到反馈: {market_feedback}")
        if market_feedback["status"] == "success":
            trade_amount = market_feedback["price"] * 10
            if decision["action"] == "buy":
                balance -= trade_amount
                print(f"  [老板] 买入扣款 {trade_amount}，当前余额 {balance}")
            else:
                balance += trade_amount
                print(f"  [老板] 卖出回款 {trade_amount}，当前余额 {balance}")

    print(f"\n✅ [老板] 所有交易日结束。最终结余: {balance}")
    return balance


def middle_manager(strategy_gen):
    """【中间层：经理】
    经理的代码不需要变！因为 yield from 会自动处理循环，直到内部 strategy_gen 结束
    """
    print(" [经理] 我已就位，管道已打通...")
    final_balance = yield from strategy_gen
    print(f" [经理] 汇报: 最终结果为 {final_balance}")
    return final_balance


# ==========================================
# 主循环（自动驱动）
# ==========================================

# 1. 准备模拟数据（这就好比从数据库读出来的历史行情）
history_market_data = [
    {"date": "2023-01-01", "signal": "buy"},
    {"date": "2023-01-02", "signal": "sell"},
    {"date": "2023-01-03", "signal": "buy"},
    {"date": "2023-01-04", "signal": "sell"},
]

print("🏛️  交易所: 准备就绪...")

# 2. 初始化
boss = trader_strategy(10000, history_market_data)
manager = middle_manager(boss)

print("🏛️  交易所: 开始回测 loop...")

# 3. 自动化驱动循环
# 这一步非常重要：我们需要先启动生成器 (next)，然后在一个循环里不断 send
try:
    # 第一次启动，拿到第一个 yield 出来的订单
    current_order = next(manager)

    # 模拟每一天的撮合环境
    # 注意：这里的循环次数对应的是“撮合次数”，通常和策略里的天数一致
    # 实际场景价格可能在变，这里简单模拟价格波动
    current_price = 145

    while True:
        print(f"🏛️  交易所收到订单: {current_order}")

        # --- 模拟撮合逻辑 ---
        print("🏛️  交易所正在撮合...")
        current_price += 5  # 假设每天涨5块
        feedback = {"status": "success", "price": current_price}

        # --- 关键驱动步 ---
        # 把今天的反馈送进去(send)，同时拿到明天的订单(yield返回值)
        # 如果策略跑完了，这里会抛出 StopIteration，循环就结束了
        current_order = manager.send(feedback)

except StopIteration as e:
    # 当 manager 里的 yield from 结束（即 boss 函数 return）时，会抛出这个异常
    # e.value 存放的就是 return 的值
    print(f"🏛️  交易所: 回测正常结束。最终汇报资金: {e.value}")
