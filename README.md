# DK1 price spikes (WIP)

When day-ahead clears far above my forecast, where does the price end up?

Page: [jacobq.dk/dk1-price-spikes](https://jacobq.dk/dk1-price-spikes/)

At noon on Wednesday 2 December 2026 the day-ahead auction for Thursday cleared in western Denmark (DK1) at 553
EUR/MWh on average, with one hour at 946. My forecast had said 290. Friday went the same way: 489 from the auction,
348 from me.

The auction is only the first price for an hour. The intraday market keeps trading until shortly before delivery,
and in the hour itself every MWh that is off plan is settled at Energinet's imbalance price. So when the auction
clears far above my forecast, does the price come back down by delivery? And could the size of the gap tell me that
in advance?

![2 to 5 Dec 2026, hourly](results/event.png)

Germany's wind forecast fell from 24.1 GW on average on Wednesday to 4.6 GW on Thursday and 2.8 GW on Friday. DK1
had about 1.1 GW of its own wind over the two days. On Thursday DK1 cleared above Germany (553 against 509) while
sending 1.9 GW south and taking in 1.1 GW from Norway and 0.7 GW from Sweden.

## First, my own forecast

Over the backtest (1 Oct 2025 to 10 Oct 2026) my forecast is close at normal prices and too low at high ones. Day-ahead
minus my forecast:

| Day-ahead | Hours | Error | | German wind forecast | Hours | Error |
|---|---|---|---|---|---|---|
| under 100 | 4457 | -1.8 | | under 5 GW | 1464 | +12.3 |
| 100-200 | 4157 | +10.0 | | 5-10 | 1783 | +7.9 |
| 200-300 | 333 | +36.1 | | 10-20 | 2632 | +5.0 |
| 300-400 | 32 | +97.1 | | 20-30 | 1920 | +4.4 |
| over 400 | 20 | +261.1 | | 30-40 | 840 | +1.8 |
| | | | | over 40 | 360 | -3.8 |

So the direction on Thursday was no surprise: with little German wind my forecast runs low. The backtest said by about
12. The miss was 263. A big gap between the auction and my forecast could mean the market overshot, or that my
model is weak when prices are high. From the gap alone I can't tell which.

## Does the price come back down?

Day-ahead minus the imbalance price, 1 Oct 2025 to 5 Dec 2026, hours clustered by day
([method](RULES.md), [numbers](results/tests.json)):

| Day-ahead over my forecast | Hours | Days | Mean | Median | p |
|---|---|---|---|---|---|
| All hours | 10271 | 428 | -1.4 | +9.7 | 0.30 |
| 50+ | 462 | 101 | +10.2 | +14.1 | 0.29 |
| 100+ | 112 | 33 | +43.3 | +47.4 | 0.08 |
| 150+ | 57 | 16 | +64.9 | +77.5 | 0.11 |

The further the auction clears over my forecast, the further the imbalance price ends below it. None of it clears 5%,
and a few days carry the average. 150+ has 16 days, too few to say anything.

The sample runs to 5 December, so Thursday and Friday are in it: 28 of the 112 hours at 100+. With only the hours
before 3 December, the history as it was on Wednesday, 100+ gives +31 (median +20), p = 0.28 on 31 days. In the live
months, with forecasts saved before each auction, 100+ hours ended +70 against +29 in the backtest months, but the
live figure has 5 days and Thursday and Friday are two of them.

## Two days, one idea

In every hour 100+ over my forecast, go short 1 MW: sell at the first intraday trade and buy back at the VWAP of the
last 3 hours. That flagged 15 hours on Thursday and 13 on Friday. Day-ahead minus imbalance for the same hours is shown
next to it as a measure of the move; nobody can sell at the auction price after seeing it. 1 MW per hour, no fees.

Thursday went against the history in the morning. At 08:00 the auction cleared at 794 and the imbalance price ended
at 2743. Over 06 to 11 the imbalance price ended 300 above day-ahead on average; over 17 to 21 it ended 244 below.
Evening wind came in 477 MW above the day-ahead forecast and ENTSO-E's intraday forecast had only 11 MW of it. The
morning had more wind than forecast too, and the imbalance price still went up. Intraday traded at about the
auction level over the day (+0.7). The short made +554 with 7 of 15 hours losing.

Friday looked the same on paper, with even less German wind. This time the price came down: imbalance ended 107 under
day-ahead over the day, intraday 84 under. The short made +2273 with no losing hour.

| | Every flagged hour | Evening only | No trade |
|---|---|---|---|
| Thu 3 Dec, intraday | +554 | +914 | 0 |
| Fri 4 Dec, intraday | +2273 | +685 | 0 |
| Thu 3 Dec, day-ahead minus imbalance | +463 | +1221 | 0 |
| Fri 4 Dec, day-ahead minus imbalance | +1780 | +540 | 0 |

Evening only is picked from Thursday afterwards. It made a third as much on Friday.

## What I learned

In this history the price leans back down when the auction clears far above my forecast, more so the bigger the gap.
The evidence is thin: p = 0.08 with Thursday and Friday in the sample, 0.28 without them, and part of the pattern may
come from my model being too low whenever prices are high. One December day went as hoped, the other lost money at
imbalance in the morning and was pulled back by the evening. Two days are far too few to call this a strategy.

## Limits

- Most of the history is backtest, forecasts made afterwards for past days.
- ENTSO-E day-ahead wind forecasts were fetched later and may have changed after the auction. The intraday wind
  forecast is the latest version ENTSO-E holds.
- The imbalance price is what an unbalanced position pays at delivery.
- Intraday: the first trade can be thin. No fees, no slippage. Nord Pool does not allow publishing its intraday data,
  so that part runs on my laptop and only daily results are here
  ([results/intraday_days.csv](results/intraday_days.csv), [results/intraday_trade.csv](results/intraday_trade.csv)).

## Data

- Day-ahead, imbalance prices, wind and flows: [Energi Data Service](https://www.energidataservice.dk), source:
  Energinet, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- German day-ahead and wind forecasts: [ENTSO-E Transparency Platform](https://transparency.entsoe.eu).
- My forecast: [dk1-price-forecasting](https://codeberg.org/jacobazu/dk1-price-forecasting).
- Intraday: Nord Pool, daily results only.

## License

Code: [MIT](LICENSE). Not trading advice.
