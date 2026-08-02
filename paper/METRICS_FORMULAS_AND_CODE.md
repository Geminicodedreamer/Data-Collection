# 实验指标公式与代码实现

本文档对应当前项目中的实际代码：

- 指标汇总：[`src/anns_portfolio/metrics.py`](../src/anns_portfolio/metrics.py)
- 收益、换手、成本和奖励：[`src/anns_portfolio/environment.py`](../src/anns_portfolio/environment.py)
- 基准收益：[`src/anns_portfolio/baselines.py`](../src/anns_portfolio/baselines.py)

## 1. 基础符号

| 符号 | 含义 |
|---|---|
| `r_t` | 第 `t` 个交易日的组合净收益率 |
| `r_t^gross` | 第 `t` 个交易日扣除成本前的组合收益率 |
| `V_t` | 第 `t` 个交易日结束后的组合净值 |
| `M_t` | 截至第 `t` 日的历史最高净值 |
| `w_t` | 第 `t` 日调仓后的目标股票权重 |
| `w_t^-` | 第 `t` 日调仓前、经过上一期收益漂移后的股票权重 |
| `R_t` | 第 `t` 日各股票收益率向量 |
| `Sigma_t` | 第 `t` 日的滚动协方差矩阵 |
| `kappa` | 单位换手交易成本率 |
| `lambda` | 风险惩罚系数 |
| `T` | 测试期交易日数量 |

代码中默认每年使用 252 个交易日。

## 2. 单日组合收益

### 2.1 扣费前收益

数学表达式：

```text
gross_return_t = w_t^T R_t
```

对应代码：

```python
asset_returns = observation["next_returns"].astype(np.float64)
gross_return = float(weights[1:] @ asset_returns)
```

`weights[0]` 是现金权重，`weights[1:]` 是股票权重。

### 2.2 换手率

数学表达式：

```text
turnover_t = sum_i |w_(t,i) - w^-_(t,i)|
```

对应代码：

```python
turnover = float(
    np.abs(weights[1:] - self.pretrade_weights[1:]).sum()
)
```

这里比较的是目标权重与收益漂移后的盘前权重，不是简单地与上一日目标权重比较。

### 2.3 交易成本

数学表达式：

```text
transaction_cost_t = kappa * turnover_t
```

对应代码：

```python
cost = self.transaction_cost * turnover
```

### 2.4 单日净收益率

数学表达式：

```text
r_t = gross_return_t - transaction_cost_t
```

对应代码：

```python
net_growth = max(1e-8, 1.0 + gross_return - cost)
portfolio_return = net_growth - 1.0
```

### 2.5 组合净值

数学表达式：

```text
V_t = V_(t-1) * (1 + r_t)
```

对应代码：

```python
self.portfolio_value *= net_growth
```

## 3. 强化学习奖励

数学表达式：

```text
reward_t = log(1 + w_t^T R_t)
           - kappa * turnover_t
           - lambda * w_t^T Sigma_t w_t
```

协方差风险项：

```text
risk_t = w_t^T Sigma_t w_t
```

对应代码：

```python
covariance = observation["covariance"].astype(np.float64)
risk = float(weights[1:] @ covariance @ weights[1:])

reward = float(
    np.log(max(1e-8, 1.0 + gross_return))
    - cost
    - self.risk_lambda * risk
)
```

注意：`reward` 用于 PPO 训练；实验收益指标使用实际净收益 `portfolio_return`，不会把风险惩罚直接从净值中扣除。

## 4. 累计收益率

数学表达式：

```text
V_T = product_(t=1)^T (1 + r_t)
cumulative_return = V_T - 1
```

对应代码：

```python
wealth = np.cumprod(1.0 + returns)
cumulative = float(wealth[-1] - 1.0)
```

## 5. 年化收益率

数学表达式：

```text
years = T / 252
annual_return = V_T^(1 / years) - 1
```

对应代码：

```python
years = max(len(returns) / 252.0, 1.0 / 252.0)
annual_return = float((wealth[-1] ** (1.0 / years)) - 1.0)
```

## 6. 年化波动率

数学表达式：

```text
annual_volatility = std(r_t) * sqrt(252)
```

对应代码：

```python
volatility = float(
    np.std(returns, ddof=0) * np.sqrt(252.0)
)
```

代码使用总体标准差，即 `ddof=0`。

## 7. Sharpe 比率

当前代码没有单独减去无风险收益率，相当于假设日无风险收益率为 0。

数学表达式：

```text
Sharpe = mean(r_t) / std(r_t) * sqrt(252)
```

对应代码：

```python
sharpe = float(
    np.mean(returns)
    / (np.std(returns, ddof=0) + 1e-12)
    * np.sqrt(252.0)
)
```

## 8. Sortino 比率

当前代码实现：

```text
Sortino = mean(r_t) / std({r_t | r_t < 0}) * sqrt(252)
```

对应代码：

```python
downside = returns[returns < 0]
sortino = float(
    np.mean(returns)
    / (np.std(downside, ddof=0) + 1e-12)
    * np.sqrt(252.0)
) if len(downside) else float("nan")
```

口径说明：这是当前项目的实际实现。更标准的 downside deviation 常写为：

```text
downside_deviation = sqrt(mean(min(r_t - target, 0)^2))
Sortino = (mean(r_t) - target) / downside_deviation * sqrt(252)
```

如果论文要求严格采用标准 Sortino 定义，应统一修改代码并重新生成结果。

## 9. 最大回撤率

最大回撤现在按照正的回撤幅度报告。

历史最高净值：

```text
M_t = max_(s <= t) V_s
```

每期回撤幅度：

```text
drawdown_t = (M_t - V_t) / M_t
           = 1 - V_t / M_t
```

最大回撤率：

```text
maximum_drawdown = max_t drawdown_t
```

对应代码：

```python
peaks = np.maximum.accumulate(wealth)
drawdowns = 1.0 - wealth / np.maximum(peaks, 1e-12)
maximum_drawdown = float(drawdowns.max())
```

因此 `max_drawdown` 必定大于或等于 0。例如净值从最高点 `1.20` 下跌至 `1.00`：

```text
maximum_drawdown = (1.20 - 1.00) / 1.20 = 16.67%
```

## 10. Calmar 比率

数学表达式：

```text
Calmar = annual_return / maximum_drawdown
```

对应代码：

```python
calmar = float(
    annual_return / (maximum_drawdown + 1e-12)
)
```

最大回撤使用正数，因此分母不再需要取绝对值。

## 11. 95% 历史 VaR

数学表达式：

```text
VaR_95 = -Quantile_5%(r_t)
```

对应代码：

```python
var_95 = float(-np.quantile(returns, 0.05))
```

这是基于测试期日收益分布的单日历史 VaR，不是参数法 VaR，也没有年化。

## 12. 超额收益

基准逐日收益是当日所有可交易股票的等权收益：

```python
for index in indices:
    mask = dataset.tradability[index]
    values = dataset.next_returns[index][mask]
    returns.append(float(values.mean()) if len(values) else 0.0)
```

当前超额收益定义为组合终值与基准终值之差：

```text
excess_return = V_T - V_T^benchmark
```

对应代码：

```python
benchmark = np.asarray(list(benchmark_returns), dtype=float)[:len(returns)]
benchmark_wealth = np.cumprod(1.0 + benchmark)
excess = float(wealth[len(benchmark) - 1] - benchmark_wealth[-1])
```

口径说明：当前字段不是年化超额收益率，也不是逐日主动收益的年化均值。

## 13. 年化换手率

数学表达式：

```text
annual_turnover = mean(turnover_t) * 252
```

对应代码：

```python
annual_turnover = float(
    frame["turnover"].mean() * 252.0
)
```

## 14. 平均持仓数

单日持仓数定义为股票权重大于 `1e-6` 的股票数量：

```python
holdings = int((stock_weights > 1e-6).sum())
```

测试期平均持仓数：

```python
average_holdings = float(frame["holdings"].mean())
```

## 15. HHI 集中度

数学表达式：

```text
HHI_t = sum_i w_(t,i)^2
average_HHI = mean(HHI_t)
```

对应代码：

```python
hhi = float(np.square(stock_weights).sum())
average_hhi = float(frame["hhi"].mean())
```

这里的 `stock_weights` 不包含现金权重。HHI 越大表示持仓越集中。

## 16. 平均现金权重

对应代码：

```python
cash_weight = float(weights[0])
average_cash_weight = float(frame["cash_weight"].mean())
```

## 17. 总交易成本

数学表达式：

```text
total_transaction_cost = sum_t transaction_cost_t
```

对应代码：

```python
total_transaction_cost = float(
    frame["transaction_cost"].sum()
)
```

这个字段是各期成本率之和，不是以货币金额表示的总成本。

## 18. 市场状态指标

市场状态使用等权基准的 20 日滚动收益和全测试期三分位点划分：

```python
benchmark = pd.Series(benchmark_returns[:len(frame)])
rolling = benchmark.rolling(20, min_periods=5).sum().fillna(0.0)
lower, upper = rolling.quantile([1 / 3, 2 / 3]).tolist()

labels = np.where(
    rolling <= lower,
    "down",
    np.where(rolling >= upper, "up", "sideways"),
)
```

随后分别对上涨、下跌和横盘日期调用同一个 `performance_metrics()`。

## 19. 指标输出字段

当前 `performance_metrics()` 返回：

```python
return {
    "cumulative_return": cumulative,
    "annual_return": annual_return,
    "excess_return": excess,
    "sharpe": sharpe,
    "sortino": sortino,
    "calmar": calmar,
    "max_drawdown": maximum_drawdown,
    "annual_volatility": volatility,
    "var_95": var_95,
    "annual_turnover": float(frame["turnover"].mean() * 252.0),
    "average_holdings": float(frame["holdings"].mean()),
    "average_hhi": float(frame["hhi"].mean()),
    "average_cash_weight": float(frame["cash_weight"].mean()),
    "total_transaction_cost": float(frame["transaction_cost"].sum()),
}
```

## 20. 当前需要特别确认的口径

1. 最大回撤已经改为正数幅度，公式和代码一致。
2. Sharpe 默认无风险收益率为 0。
3. Sortino 当前采用负收益子样本的标准差，不是严格的目标收益 downside deviation。
4. `excess_return` 是组合终值与基准终值之差，不是年化超额收益。
5. VaR 是测试期单日历史 VaR。
6. HHI 不包含现金权重。
7. 总交易成本是成本率之和，不是货币金额。
