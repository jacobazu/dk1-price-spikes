# DK1 price spikes (WIP)

On Thu 3 and Fri 4 Dec 2026 DK1 day-ahead averaged 553 and 489 EUR/MWh, with a peak of 946. My price forecast
said 290 and 348. I wanted to see if the price comes back down before delivery when day-ahead clears this far
above my forecast.

Page: [jacobazu.github.io/dk1-price-spikes](https://jacobazu.github.io/dk1-price-spikes/)

![2 to 5 Dec 2026, hourly](results/event.png)

- German wind forecast fell from 24 GW on average on 2 Dec to under 5 GW on 3 Dec. DK1 wind was about 1 GW.
- DK1 cleared above Germany on 3 Dec (553 against 509) while sending 1.9 GW to Germany and taking about 1.1 GW
  from Norway and 0.7 GW from Sweden.
- Thursday evening (17 to 21) DK1 wind came in 0.5 GW over its forecast, and the imbalance price ended 244 under
  day-ahead. At 08:00 it went the other way: 2743 against 794.
- Friday the imbalance price ended 107 under day-ahead on average. German wind forecast for the day was even lower.

## Day-ahead minus imbalance price, 1 Oct 2025 to 5 Dec 2026

Method in [RULES.md](RULES.md), numbers in [results/tests.json](results/tests.json). Hours clustered by day.

| Day-ahead over my forecast | Hours | Days | Mean | Median | p |
|---|---|---|---|---|---|
| All hours | 10271 | 428 | -1.4 | +9.7 | 0.30 |
| 50+ | 462 | 101 | +10.2 | +14.1 | 0.29 |
| 100+ | 112 | 33 | +43.3 | +47.4 | 0.08 |
| 150+ | 57 | 16 | +64.9 | +77.5 | 0.11 |

- The further day-ahead clears over my forecast, the more the imbalance price ends under it, but the p values are
  above 0.05. A few days drive it, and hours on the same day move together.
- 150+ has 16 days, too few to say anything.
- Live months (13 Oct on) are 5 of the 33 days at 100+, with +70 against +29 in the backtest months.

## Why my forecast misses

Backtest, 1 Oct 2025 to 10 Oct 2026, day-ahead minus my forecast:

| Day-ahead | Hours | Error | | German wind forecast | Hours | Error |
|---|---|---|---|---|---|---|
| under 100 | 4457 | -1.8 | | under 5 GW | 1464 | +12.3 |
| 100-200 | 4157 | +10.0 | | 5-10 | 1783 | +7.9 |
| 200-300 | 333 | +36.1 | | 10-20 | 2632 | +5.0 |
| 300-400 | 32 | +97.1 | | 20-30 | 1920 | +4.4 |
| over 400 | 20 | +261.1 | | 30-40 | 840 | +1.8 |
| | | | | over 40 | 360 | -3.8 |

The forecast is too low when prices end high, and more so the less wind Germany has.

## Intraday

Nord Pool does not allow publishing its intraday data, so this part runs on my laptop and only daily results are
here ([results/intraday_days.csv](results/intraday_days.csv), [results/intraday_trade.csv](results/intraday_trade.csv)).

- Day-ahead minus intraday VWAP: Thu 3 Dec +1, Fri 4 Dec +84, Sat 5 Dec -29.
- Selling 1 MW at the first intraday trade and buying it back at the last 3 hours' VWAP, in hours 100+ over my
  forecast: Thu +554 EUR (15 hours, 7 lost, worst -144, one hour moved 442 against the sale), Fri +2273 EUR
  (13 hours, none lost). It did not trade on the other 12 days from 22 Nov.
- Two days is too few to say anything.

## Limits

- Most of the history is backtest, not forecasts saved at the time.
- ENTSO-E day-ahead wind forecasts were fetched after the fact; they may have been changed after the auction.
- The imbalance price is what an unbalanced position pays at delivery, not a price anyone traded at.
- Intraday: the first trade can be thin. No fees, no slippage.

## Data

- Day-ahead, imbalance prices, wind and flows: [Energi Data Service](https://www.energidataservice.dk), source:
  Energinet, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- German day-ahead and wind forecasts: [ENTSO-E Transparency Platform](https://transparency.entsoe.eu).
- My forecast: [dk1-price-forecasting](https://github.com/jacobazu/dk1-price-forecasting).
- Intraday: Nord Pool, daily results only.

## License

Code: [MIT](LICENSE). Not trading advice.
