"""Part 4 of RULES.md, laptop only: Nord Pool intraday statistics may not be published, so only daily sums and trade
results are written (results/intraday_*.csv). No hourly intraday price leaves here.
    python intraday.py <path to nordpool_intraday.csv>
"""
import json
import os
import sys
from pathlib import Path

import pandas as pd
import requests

FIRST, LAST = "2026-11-22", "2026-12-05"
OVER = 100
PRICE_REPO = (os.environ.get("PRICE_REPO") or "https://raw.githubusercontent.com/jacobazu/dk1-price-forecasting/master").rstrip("/")

np_ = pd.read_csv(sys.argv[1])
np_ = np_[np_["source"] == "Nord Pool"]
np_["product"] = np_["product"].str.replace("DK1 intraday ", "")
t = pd.to_datetime(np_["contract"])
np_["date"], np_["hour"] = t.dt.strftime("%Y-%m-%d"), t.dt.hour
i = np_.pivot_table(index=["date", "hour"], columns="product", values="price", aggfunc="last")

r = requests.get("https://api.energidataservice.dk/dataset/DayAheadPrices",
                 params={"start": FIRST, "end": (pd.Timestamp(LAST) + pd.Timedelta(days=1)).strftime("%Y-%m-%d"),
                         "filter": json.dumps({"PriceArea": ["DK1"]}), "columns": "TimeDK,DayAheadPriceEUR", "limit": 0},
                 timeout=120)
r.raise_for_status()
da = pd.DataFrame(r.json()["records"])
t = pd.to_datetime(da["TimeDK"])
da["date"], da["hour"] = t.dt.strftime("%Y-%m-%d"), t.dt.hour
da = da.groupby(["date", "hour"])["DayAheadPriceEUR"].mean().rename("da")

lv = pd.read_csv(f"{PRICE_REPO}/forecasts/forecasts_live.csv").set_index(["date", "hour"])["ensemble"].rename("model")

h = i.join(da, how="inner").join(lv, how="left").reset_index()
h = h[(h["date"] >= FIRST) & (h["date"] <= LAST)].dropna(subset=["da", "VWAP"])

days = h.assign(x=h["da"] - h["VWAP"]).groupby("date").agg(hours=("x", "size"), da_minus_vwap=("x", "mean")).round(1)

s = h[(h["da"] - h["model"]) > OVER].dropna(subset=["open", "VWAP last 3h", "high"]).copy()
s["eur"] = s["open"] - s["VWAP last 3h"]  # sold 1 MW at the first trade, bought back late
s["against"] = s["high"] - s["open"]
trade = s.groupby("date").agg(hours=("eur", "size"), eur=("eur", "sum"), losing=("eur", lambda x: int((x < 0).sum())),
                              worst=("eur", "min"), worst_move=("against", "max"))
trade = trade.reindex(days.index).fillna({"hours": 0, "eur": 0, "losing": 0}).round(0)

Path("results").mkdir(exist_ok=True)
days.to_csv("results/intraday_days.csv")
trade.to_csv("results/intraday_trade.csv")

# from the desk: three choices on 3 and 4 Dec, daily totals
desk = []
for d in ("2026-12-03", "2026-12-04"):
    x = s[s["date"] == d]
    ev = x[x["hour"].between(17, 21)]
    desk += [dict(date=d, choice="all", hours=len(x), eur=round(x["eur"].sum())),
             dict(date=d, choice="evening", hours=len(ev), eur=round(ev["eur"].sum())),
             dict(date=d, choice="none", hours=0, eur=0)]
pd.DataFrame(desk).to_csv("results/intraday_desk.csv", index=False)
print(days.to_string())
print(trade.to_string())
