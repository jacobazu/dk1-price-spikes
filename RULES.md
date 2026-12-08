# Rules

Changes go in a new dated section below; this one is not edited.

## 6 Dec 2026

### Question

When DK1 day-ahead clears far above my price forecast, does the price come back down before delivery?

### Data

- DK1 day-ahead: Energi Data Service `DayAheadPrices`, DK1, EUR. Quarter hours averaged to the hour, Danish time.
- DK1 imbalance price: Energi Data Service `ImbalancePrice`, DK1, `ImbalancePriceEUR`, averaged to the hour.
  An hour is used only if all four quarters have a price.
- Flows and actual wind: Energi Data Service `ElectricityProdex5MinRealtime`, DK1, averaged to the hour.
  Exchange columns: above 0 is import into DK1. Wind = `OffshoreWindPower` + `OnshoreWindPower`.
- German day-ahead: ENTSO-E A44, DE-LU (`10Y1001A1001A82H`), averaged to the hour.
- Wind forecasts: ENTSO-E A69, day-ahead (process A01), wind onshore + offshore (B19 + B18), DK1
  (`10YDK-1--------W`) and DE-LU, averaged to the hour.
- My forecast ("model"): the mean of bmtx, learx and xgbx from
  [dk1-price-forecasting](https://github.com/jacobazu/dk1-price-forecasting). Backtest
  (`results/backtest_forecasts.csv`) from 1 Oct 2025 to 10 Oct 2026, then the live forecast (`ensemble` in
  `forecasts/forecasts_live.csv`, the same mean), saved before the auction. Days in the backfill file are left out.
- Hours are joined on date and Danish hour. On the autumn clock change the two 02:00 hours are averaged; the
  missing spring hour is dropped.
- Period: 1 Oct 2025 to 5 Dec 2026.

### Part 1: 3 and 4 Dec 2026

Shown, no test. Wed 2 Dec to Sat 5 Dec, hourly: day-ahead, model, German day-ahead, imbalance price, DK1 and
German wind forecast, DK1 actual wind, flows to Germany, Norway and Sweden.

### Part 2: day-ahead against imbalance price

- Gap = day-ahead minus model. Hours with gap over 100 EUR/MWh are the main set; over 50 and over 150 are shown
  next to it. A quick look on 6 Dec already saw all three.
- For each set: mean of day-ahead minus imbalance price, with a t-test where hours are clustered by delivery day.
  H0: mean = 0. Two-sided, 5%. Also the median, the share of hours above 0, the number of hours and days.
- All hours are shown as a baseline, same measures.
- Each set also split into backtest months and live months, shown, no test.
- Fewer than 20 days in a set: shown, no conclusion.

### Part 3: where the model misses

Backtest only, shown, no test. Error = day-ahead minus model.
- Mean error and hours by day-ahead band: under 100, 100-200, 200-300, 300-400, over 400 EUR/MWh.
- Mean error and hours by German wind forecast band: under 5, 5-10, 10-20, 20-30, 30-40, over 40 GW.

### Part 4: intraday, 22 Nov to 5 Dec 2026

- Nord Pool DK1 intraday statistics saved on my laptop. Nord Pool does not allow publishing the data, so this part
  runs on the laptop and only daily sums and trade results are saved. No hourly intraday price is published.
- Per day: day-ahead minus intraday VWAP, mean over the hours of the day.
- Trade, in hours where day-ahead is more than 100 over the model: sell 1 MW at the first intraday trade, buy it
  back at the VWAP of the last 3 hours. Result per day in EUR, hours traded, hours lost, worst hour, and the largest
  move against the sale inside an hour (intraday high minus first trade). No fees, no slippage.
- Shown, no test: two days is too few.

## 6 Dec 2026, from the desk

### What it is

3 and 4 Dec 2026 walked through in four steps, the way a desk would: what could be seen, the call, what happened.
Each call is marked **known then** (only data that existed before the decision) or **hindsight** (picked after
seeing the day). Shown, no test.

### Steps

1. Before the auction (12:00 Danish time the day before). My forecast for the day; German and DK1 wind forecasts,
   ENTSO-E day-ahead (these are published around the auction and may have come after it, so marked as such); the
   backtest error in hours with German wind forecast under 5 GW (part 3). Call: expect day-ahead above my forecast;
   known then only if the wind forecasts were out before the auction.
2. Auction result. Day-ahead against my forecast per hour; the part 2 result for 100+. Call, known then: a small
   short in the flagged hours, sized as 1 MW per hour.
3. Which hours. Hourly day-ahead and imbalance price; DK1 wind, day-ahead forecast (ENTSO-E A69, process A01)
   against the intraday forecast (same, process A40) and actual. The intraday forecast is the latest version
   ENTSO-E holds, not necessarily what was on screen at the time, so it is marked as such. Hours split into morning
   (06 to 11), day (12 to 16) and evening (17 to 21).
4. Three choices, per day, in EUR for 1 MW per flagged hour, from part 4's trade (first intraday trade to the last
   3 hours' VWAP), laptop only, daily totals: short every flagged hour (known then), short only flagged evening hours
   (hindsight), no trade. The same three again with the imbalance price as the exit instead of intraday (public data:
   day-ahead minus imbalance).

## 8 Dec 2026

Each set in part 2 is also measured on the hours before 3 Dec 2026 only, the history as it stood before the two
days in "from the desk". Same measures, in `tests.json` as `before`.
