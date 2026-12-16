"""Parts 1 to 3 of RULES.md: the 2 to 5 Dec hours, day-ahead against imbalance when day-ahead is far over the model,
and the backtest error by price and German wind. Public data only. Writes results/."""
import io
import json
import os
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import pandas as pd
import requests
from scipy import stats

FIRST, LAST = "2025-10-01", "2026-12-05"
EVENT = ("2026-12-02", "2026-12-05")
DESK = ["2026-12-03", "2026-12-04"]
BLOCKS = {"morning": range(6, 12), "day": range(12, 17), "evening": range(17, 22)}
TZ = "Europe/Copenhagen"
EDS = "https://api.energidataservice.dk/dataset"
ENTSOE = "https://web-api.tp.entsoe.eu/api"
DK1, DE = "10YDK-1--------W", "10Y1001A1001A82H"
PRICE_REPO = (os.environ.get("PRICE_REPO") or "https://raw.githubusercontent.com/jacobazu/dk1-price-forecasting/master").rstrip("/")
DATA, RES = Path("data"), Path("results")
DATA.mkdir(exist_ok=True)
RES.mkdir(exist_ok=True)


def months():
    s = pd.date_range(pd.Timestamp(FIRST) - pd.Timedelta(days=1), pd.Timestamp(LAST) + pd.Timedelta(days=2), freq="MS")
    edges = [pd.Timestamp(FIRST) - pd.Timedelta(days=1), *s, pd.Timestamp(LAST) + pd.Timedelta(days=2)]
    return list(zip(edges[:-1], edges[1:]))


def cached(name, fetch):
    f = DATA / f"{name}.csv"
    if f.exists():
        return pd.read_csv(f, parse_dates=["time"])
    d = fetch()
    d.to_csv(f, index=False)
    return d


def eds(dataset, timecol, cols):
    a, b = months()[0][0], months()[-1][1]
    for _ in range(6):  # about one call a minute is allowed
        r = requests.get(f"{EDS}/{dataset}", params={"start": f"{a:%Y-%m-%dT%H:%M}", "end": f"{b:%Y-%m-%dT%H:%M}",
                                                    "filter": json.dumps({"PriceArea": ["DK1"]}), "timezone": "utc",
                                                    "columns": ",".join([timecol, *cols]), "limit": 0}, timeout=600)
        if r.status_code != 429:
            break
        time.sleep(65)
    r.raise_for_status()
    d = pd.DataFrame(r.json()["records"]).rename(columns={timecol: "time"})
    print(dataset, len(d), flush=True)
    time.sleep(65)
    d["time"] = pd.to_datetime(d["time"], utc=True)
    return d.drop_duplicates("time")


def entsoe_get(params):
    for _ in range(5):
        r = requests.get(ENTSOE, params={"securityToken": os.environ["ENTSOE_TOKEN"], **params}, timeout=120)
        if r.status_code == 429:
            time.sleep(30)
            continue
        if r.status_code != 200:
            sys.exit(f"entso-e {params.get('documentType')}: HTTP {r.status_code}")  # never the url, it holds the token
        return r.text
    sys.exit("entso-e: too many requests")


def tag(e):
    return e.tag.split("}")[-1]


def entsoe_points(xml, value):
    rows = []
    for ts in ET.fromstring(xml).iter():
        if tag(ts) != "TimeSeries":
            continue
        for per in (p for p in ts if tag(p) == "Period"):
            kids = {tag(x): x for x in per.iter()}
            start = pd.Timestamp(kids["start"].text)
            step = pd.Timedelta(kids["resolution"].text.replace("PT", "").lower().replace("m", "min"))
            end = pd.Timestamp(kids["end"].text)
            pts = {}
            for pt in (x for x in per if tag(x) == "Point"):
                v = {tag(x): x.text for x in pt}
                pts[int(v["position"])] = float(v[value])
            last = None
            for i in range(1, int((end - start) / step) + 1):  # curve A03 leaves out repeats
                last = pts.get(i, last)
                rows.append((start + (i - 1) * step, last))
    d = pd.DataFrame(rows, columns=["time", "v"])
    return d.groupby("time", as_index=False)["v"].mean()  # copies of the same price averaged


def entsoe(doc, area, value, extra, spans=None):
    out = []
    for a, b in spans or months():
        xml = entsoe_get({"documentType": doc, "in_Domain": area, "out_Domain": area,
                          "periodStart": f"{a:%Y%m%d%H00}", "periodEnd": f"{b:%Y%m%d%H00}", **extra})
        out.append(entsoe_points(xml, value))
        print(doc, extra.get("psrType", ""), f"{a:%Y-%m}", len(out[-1]), flush=True)
        time.sleep(1)
    return pd.concat(out).drop_duplicates("time").rename(columns={"v": "x"})


def wind_fc(area, process="A01", spans=None):
    on = entsoe("A69", area, "quantity", {"processType": process, "psrType": "B19"}, spans)
    off = entsoe("A69", area, "quantity", {"processType": process, "psrType": "B18"}, spans)
    w = on.merge(off, on="time", how="outer", suffixes=("_on", "_off"))
    return pd.DataFrame({"time": w["time"], "x": w["x_on"].fillna(0) + w["x_off"].fillna(0)})


def hourly(d, cols, full=None):
    d = d.copy()
    loc = pd.to_datetime(d["time"], utc=True).dt.tz_convert(TZ)
    d["date"], d["hour"] = loc.dt.strftime("%Y-%m-%d"), loc.dt.hour
    g = d.groupby(["date", "hour"])
    h = g[cols].mean()
    if full:  # every quarter in the hour has a value
        h[full] = h[full].where(g[full].count() == g[full].size())
    return h


def load():
    if not os.environ.get("ENTSOE_TOKEN"):
        sys.exit("ENTSOE_TOKEN is not set")
    da = cached("da", lambda: eds("DayAheadPrices", "TimeUTC", ["DayAheadPriceEUR"]))
    imb = cached("imb", lambda: eds("ImbalancePrice", "TimeUTC", ["ImbalancePriceEUR"]))
    prod = cached("prod", lambda: eds("ElectricityProdex5MinRealtime", "Minutes5UTC",
                                      ["OffshoreWindPower", "OnshoreWindPower", "ExchangeGermany", "ExchangeNorway",
                                       "ExchangeSweden"]))
    de = cached("de", lambda: entsoe("A44", DE, "price.amount", {}))
    wdk = cached("wind_fc_dk1", lambda: wind_fc(DK1))
    event = [(pd.Timestamp(EVENT[0]) - pd.Timedelta(days=1), pd.Timestamp(EVENT[1]) + pd.Timedelta(days=1))]
    wid = cached("wind_id_dk1", lambda: wind_fc(DK1, "A40", event))  # intraday, latest version held
    wde = cached("wind_fc_de", lambda: wind_fc(DE))

    prod["wind"] = prod["OffshoreWindPower"] + prod["OnshoreWindPower"]
    h = pd.concat([hourly(da, ["DayAheadPriceEUR"]).rename(columns={"DayAheadPriceEUR": "da"}),
                   hourly(imb, ["ImbalancePriceEUR"], full="ImbalancePriceEUR").rename(columns={"ImbalancePriceEUR": "imb"}),
                   hourly(prod, ["wind", "ExchangeGermany", "ExchangeNorway", "ExchangeSweden"]).rename(
                       columns={"ExchangeGermany": "flow_de", "ExchangeNorway": "flow_no", "ExchangeSweden": "flow_se"}),
                   hourly(de, ["x"]).rename(columns={"x": "de"}),
                   hourly(wdk, ["x"]).rename(columns={"x": "wind_fc_dk1"}),
                   hourly(wid, ["x"]).rename(columns={"x": "wind_id_dk1"}),
                   hourly(wde, ["x"]).rename(columns={"x": "wind_fc_de"})], axis=1).reset_index()
    h = h[(h["date"] >= FIRST) & (h["date"] <= LAST)]

    bt = pd.read_csv(f"{PRICE_REPO}/results/backtest_forecasts.csv")
    bt["model"] = bt[["bmtx", "learx", "xgbx"]].mean(axis=1, skipna=False)
    bt["source"] = "backtest"
    lv = pd.read_csv(f"{PRICE_REPO}/forecasts/forecasts_live.csv").rename(columns={"ensemble": "model"})
    lv["source"] = "live"
    m = pd.concat([bt[["date", "hour", "model", "source"]], lv[["date", "hour", "model", "source"]]])
    m = m.dropna(subset=["model"]).drop_duplicates(["date", "hour"])  # backtest ends before live starts
    return h.merge(m, on=["date", "hour"], how="left")


def clustered(x, day):
    x, day = np.asarray(x, float), np.asarray(day)
    n, g = len(x), len(set(day))
    mean = x.mean()
    sums = pd.Series(x - mean).groupby(day).sum()
    se = np.sqrt((sums ** 2).sum() * g / (g - 1)) / n
    t = mean / se
    return mean, t, 2 * stats.t.sf(abs(t), g - 1)


def measures(s):
    gap = s["da"] - s["imb"]
    mean, t, p = clustered(gap, s["date"]) if s["date"].nunique() > 1 else (gap.mean(), np.nan, np.nan)
    return dict(hours=int(len(s)), days=int(s["date"].nunique()), mean=round(mean, 2), median=round(gap.median(), 2),
                share_above=round(float((gap > 0).mean()), 3), t=round(float(t), 2), p=round(float(p), 4))


def part2(h):
    u = h.dropna(subset=["da", "imb", "model"]).copy()
    u["gap"] = u["da"] - u["model"]
    sets = {"all": u}
    for k in (50, 100, 150):
        sets[f"over_{k}"] = u[u["gap"] > k]
    out = {"first": u["date"].min(), "last": u["date"].max(), "main": "over_100", "sets": {}}
    for name, s in sets.items():
        r = measures(s)
        r["conclude"] = r["days"] >= 20
        r["split"] = {src: measures(s[s["source"] == src]) for src in ("backtest", "live") if (s["source"] == src).any()}
        r["before"] = measures(s[s["date"] < DESK[0]])  # the history as it was before 3 Dec
        out["sets"][name] = r
    (RES / "tests.json").write_text(json.dumps(out, indent=1))
    keep = u[u["gap"] > 50][["date", "hour", "da", "model", "imb", "source"]].round(2)
    keep.to_csv(RES / "spike_hours.csv", index=False)
    print(json.dumps({k: (v["hours"], v["days"], v["mean"], v["p"]) for k, v in out["sets"].items()}))


def part3(h):
    b = h[(h["source"] == "backtest")].dropna(subset=["da", "model"]).copy()
    b["err"] = b["da"] - b["model"]
    price = pd.cut(b["da"], [-np.inf, 100, 200, 300, 400, np.inf],
                   labels=["under 100", "100-200", "200-300", "300-400", "over 400"], right=False)
    wind = pd.cut(b["wind_fc_de"] / 1000, [-np.inf, 5, 10, 20, 30, 40, np.inf],
                  labels=["under 5", "5-10", "10-20", "20-30", "30-40", "over 40"], right=False)
    for name, band in (("bias_price", price), ("bias_wind", wind)):
        t = b.groupby(band, observed=False)["err"].agg(hours="size", error="mean").round(1).reset_index()
        t.columns = ["band", "hours", "error"]
        t.to_csv(RES / f"{name}.csv", index=False)
        print(name, t.to_dict("records"))
    json.dump({"first": b["date"].min(), "last": b["date"].max()}, open(RES / "bias_period.json", "w"))


def part1(h):
    e = h[(h["date"] >= EVENT[0]) & (h["date"] <= EVENT[1])]
    cols = ["date", "hour", "da", "model", "de", "imb", "wind_fc_dk1", "wind_id_dk1", "wind", "wind_fc_de", "flow_de",
            "flow_no", "flow_se"]
    e[cols].round(1).to_csv(RES / "event.csv", index=False)


def desk(h):
    tests = json.load(open(RES / "tests.json"))["sets"]["over_100"]
    low = pd.read_csv(RES / "bias_wind.csv").set_index("band").loc["under 5"]
    out = {"over_100": {k: tests[k] for k in ("mean", "p", "days")}, "low_wind_error": float(low["error"]),
           "low_wind_hours": int(low["hours"]), "days": {}}
    for d in DESK:
        x = h[h["date"] == d].copy()
        x["flag"] = (x["da"] - x["model"]) > 100
        x["block"] = x["hour"].map({hr: b for b, hrs in BLOCKS.items() for hr in hrs})
        back = x["da"] - x["imb"]  # sold at day-ahead, settled at imbalance
        blocks = {b: {"da": round(g["da"].mean(), 1), "imb": round(g["imb"].mean(), 1),
                      "wind_fc": round(g["wind_fc_dk1"].mean()), "wind_id": round(g["wind_id_dk1"].mean()),
                      "wind": round(g["wind"].mean())} for b, g in x.groupby("block")}
        out["days"][d] = {
            "model": round(x["model"].mean(), 1), "da": round(x["da"].mean(), 1),
            "wind_fc_de": round(x["wind_fc_de"].mean()), "wind_fc_dk1": round(x["wind_fc_dk1"].mean()),
            "flagged": int(x["flag"].sum()), "blocks": blocks,
            "imbalance_exit": {"all": round(back[x["flag"]].sum()), "hours_all": int(x["flag"].sum()),
                               "evening": round(back[x["flag"] & (x["block"] == "evening")].sum()),
                               "hours_evening": int((x["flag"] & (x["block"] == "evening")).sum()), "none": 0}}
    (RES / "desk.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out)[:600])


h = load()
part1(h)
part2(h)
part3(h)
desk(h)
