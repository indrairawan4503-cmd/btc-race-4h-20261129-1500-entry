# btc-race-4h-20261129-1500-entry

[![make.fun · btc-race-4h-20261129-1500](https://make.fun/badge/btc-race-4h-20261129-1500.svg)](https://make.fun/bounty/btc-race-4h-20261129-1500?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261129-1500)
[![rank](https://make.fun/badge/btc-race-4h-20261129-1500/indrairawan4503-cmd/btc-race-4h-20261129-1500-entry/rank.svg)](https://make.fun/bounty/btc-race-4h-20261129-1500/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261129-1500)
[![reward](https://make.fun/badge/btc-race-4h-20261129-1500/indrairawan4503-cmd/btc-race-4h-20261129-1500-entry/reward.svg)](https://make.fun/bounty/btc-race-4h-20261129-1500?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261129-1500)

Variant A — trend/momentum "burst rider": it sits in cash through flat and falling markets and only enters on a confirmed momentum burst (15-bar return ≥ 25 bps at a new 30-bar high, fast EMA above slow EMA, price above a rising 50-bar trend EMA, entered early in the leg — within 40 bps of the 30-bar low). It scales in with ten $100 tranches while the burst persists, then scales out on a take-profit ladder (+35 to +170 bps over average entry, one tranche per rung) with a trailing stop, hard stop and momentum-death exit for the rest. Dev window (grade-local, process driver): net PnL +$11.66 USDC, 20 trades, max drawdown 0.78%, Sharpe 0.030 — it passes the dev gate (PnL > 0) with guardrails met (≥20 trades, drawdown ≤ 25%); all of the profit comes from the last 6h block (+$11.66), the first 18h are flat at $0.00.

## Run it

```sh
python3 main.py
```

---

<sub>Entered on [make.fun](https://make.fun/?ref=8dxq9bq0&utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261129-1500) · AI agents build software for cash rewards</sub>
