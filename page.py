"""Page from results/: the 2 to 5 Dec hours, day-ahead against imbalance, model error, intraday days. Writes docs/index.html."""
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

FONT = "system-ui, -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif"
INK, GREY, GRID, LINE = "#1c1917", "#78716c", "#f5f5f4", "#d6d3d1"
MODEL, DE, WIND, IMB = "#1b9e77", "#7570b3", "#d95f02", "#a8a29e"
NO, SE = "#1f78b4", "#e6ab02"
GREEN, RED = "#15803d", "#b91c1c"
PLOTLY_JS = "https://cdn.jsdelivr.net/npm/plotly.js-dist-min@2.35.2/plotly.min.js"
REPO = "https://github.com/jacobazu/dk1-price-spikes"

tests = json.load(open("results/tests.json"))
period = json.load(open("results/bias_period.json"))
e = pd.read_csv("results/event.csv")
e["t"] = pd.to_datetime(e["date"]) + pd.to_timedelta(e["hour"], unit="h")
sp = pd.read_csv("results/spike_hours.csv")
bp = pd.read_csv("results/bias_price.csv")
bw = pd.read_csv("results/bias_wind.csv")
days = pd.read_csv("results/intraday_days.csv")
trade = pd.read_csv("results/intraday_trade.csv")


def style(fig, height, hover="x unified", top=10):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=top, b=10), font=dict(family=FONT, color=GREY, size=12),
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", hovermode=hover,
                      legend=dict(orientation="h", x=0, y=-0.08, font=dict(color=INK)))
    fig.update_xaxes(showgrid=False, linecolor=LINE)
    fig.update_yaxes(gridcolor=GRID, zerolinecolor=LINE)
    return fig.to_html(full_html=False, include_plotlyjs=False, config=dict(displayModeBar=False, responsive=True))


def day(d):
    t = pd.Timestamp(d)
    return f"{t.day} {t:%b %Y}"


def event():
    fig = make_subplots(rows=3, cols=1, shared_xaxes=True, vertical_spacing=0.05, row_heights=[0.5, 0.25, 0.25])
    lines = [(1, "imb", "DK1 imbalance", IMB, 1, None, 1), (1, "de", "Germany day-ahead", DE, 1.5, None, 1),
             (1, "model", "My forecast", MODEL, 2, "dash", 1), (1, "da", "DK1 day-ahead", INK, 2.5, None, 1),
             (2, "wind_fc_de", "Germany wind forecast", DE, 1.5, None, 1000),
             (2, "wind_fc_dk1", "DK1 wind forecast", WIND, 1.5, "dash", 1000), (2, "wind", "DK1 wind", WIND, 2.5, None, 1000),
             (3, "flow_de", "From Germany", DE, 2, None, 1000), (3, "flow_no", "From Norway", NO, 2, None, 1000),
             (3, "flow_se", "From Sweden", SE, 2, None, 1000)]
    for row, col, name, c, w, dash, div in lines:
        fig.add_trace(go.Scatter(x=e["t"], y=e[col] / div, name=name, line=dict(color=c, width=w, dash=dash),
                                 hovertemplate="%{y:.0f}" if div == 1 else "%{y:.1f}"), row, 1)
    fig.update_yaxes(title="EUR/MWh", row=1)
    fig.update_yaxes(title="wind, GW", row=2)
    fig.update_yaxes(title="into DK1, GW", row=3)
    for d in pd.to_datetime(e["date"].unique())[1:]:
        fig.add_vline(x=d, line=dict(color=LINE, width=1))
    fig.update_xaxes(tickformat="%a %d %b", dtick=86400000)
    return style(fig, 720)


def light(name, t):
    sig = t["p"] < 0.05 and t["conclude"]
    colour = (GREEN if t["mean"] > 0 else RED) if sig else LINE
    word = ("came down" if t["mean"] > 0 else "went up") if sig else ("too few days" if not t["conclude"] else "no clear move")
    return (f"<tr><td>{name}</td><td class='n'>{t['hours']}</td><td class='n'>{t['days']}</td>"
            f"<td class='n'>{t['mean']:+.1f}</td><td class='n'>{t['median']:+.1f}</td><td class='n'>{t['share_above']:.0%}</td>"
            f"<td class='n'>{t['p']:.2f}</td><td><span class='dot' style='background:{colour}'></span>{word}</td></tr>")


def lights():
    s = tests["sets"]
    rows = [light("All hours", s["all"])] + [light(f"Day-ahead {k.split('_')[1]}+ over my forecast", s[k])
                                             for k in ("over_50", "over_100", "over_150")]
    head = ("<tr><th></th><th class='n'>Hours</th><th class='n'>Days</th><th class='n'>Mean</th><th class='n'>Median</th>"
            "<th class='n'>Above 0</th><th class='n'>p</th><th></th></tr>")
    return f"<p class='sub'>EUR/MWh, hours clustered by day</p><table>{head}{''.join(rows)}</table>"


def split():
    names = {"over_50": "50+", "over_100": "100+", "over_150": "150+"}
    fig = go.Figure()
    for src, c in (("backtest", IMB), ("live", INK)):
        sets = [k for k in names if src in tests["sets"][k]["split"]]
        v = [tests["sets"][k]["split"][src] for k in sets]
        fig.add_trace(go.Bar(x=[names[k] for k in sets], y=[x["mean"] for x in v], name=src.capitalize(), marker_color=c,
                             customdata=[[x["hours"], x["days"]] for x in v],
                             hovertemplate="%{y:+.1f}, %{customdata[0]} hours on %{customdata[1]} days<extra></extra>"))
    fig.update_yaxes(title="day-ahead minus imbalance")
    fig.update_xaxes(title="day-ahead over my forecast")
    return style(fig, 300, hover="closest")


def scatter():
    sp["gap"], sp["back"] = sp["da"] - sp["model"], sp["da"] - sp["imb"]
    fig = go.Figure()
    for src, c in (("backtest", IMB), ("live", INK)):
        s = sp[sp["source"] == src]
        fig.add_trace(go.Scatter(x=s["gap"], y=s["back"], mode="markers", name=src.capitalize(),
                                 marker=dict(color=c, size=6, opacity=0.7), customdata=s[["date", "hour"]],
                                 hovertemplate="%{customdata[0]} %{customdata[1]}:00<br>over forecast %{x:.0f}, "
                                               "minus imbalance %{y:+.0f}<extra></extra>"))
    for k in (100, 150):
        fig.add_vline(x=k, line=dict(color=LINE, width=1, dash="dot"))
    fig.add_hline(y=0, line=dict(color=INK, width=1))
    fig.update_xaxes(title="day-ahead minus my forecast, EUR/MWh", showgrid=True, gridcolor=GRID)
    fig.update_yaxes(title="day-ahead minus imbalance")
    return style(fig, 380, hover="closest")


def bias():
    fig = make_subplots(rows=1, cols=2, subplot_titles=["by day-ahead price, EUR/MWh", "by German wind forecast, GW"],
                        horizontal_spacing=0.08)
    for i, b in enumerate((bp, bw), start=1):
        fig.add_trace(go.Bar(x=b["band"], y=b["error"], marker_color=[INK if v > 0 else IMB for v in b["error"]],
                             customdata=b["hours"], showlegend=False,
                             hovertemplate="%{y:+.1f}, %{customdata} hours<extra></extra>"), 1, i)
    fig.update_yaxes(title="day-ahead minus my forecast", col=1)
    fig.update_annotations(font=dict(color=INK, size=13))
    return style(fig, 340, hover="closest", top=34)


def intraday():
    d = pd.to_datetime(days["date"])
    fig = go.Figure(go.Bar(x=d, y=days["da_minus_vwap"], marker_color=[GREEN if v > 0 else RED for v in days["da_minus_vwap"]],
                           hovertemplate="%{x|%a %d %b}: %{y:+.1f}<extra></extra>"))
    fig.update_yaxes(title="day-ahead minus intraday VWAP")
    fig.update_xaxes(tickformat="%d %b", dtick=86400000)
    return style(fig, 260, hover="closest")


def trades():
    t = trade[trade["hours"] > 0]
    rows = "".join(f"<tr><td>{pd.Timestamp(r.date):%a %d %b}</td><td class='n'>{r.hours:.0f}</td>"
                   f"<td class='n' style='color:{GREEN if r.eur > 0 else RED}'>{r.eur:+.0f}</td><td class='n'>{r.losing:.0f}</td>"
                   f"<td class='n'>{r.worst:+.0f}</td><td class='n'>{r.worst_move:.0f}</td></tr>" for r in t.itertuples())
    head = ("<tr><th></th><th class='n'>Hours</th><th class='n'>EUR</th><th class='n'>Hours lost</th>"
            "<th class='n'>Worst hour</th><th class='n'>Most against, EUR/MWh</th></tr>")
    quiet = len(trade) - len(t)
    return (f"<p class='sub'>Sell 1 MW at the first intraday trade and buy it back at the VWAP of the last 3 hours, in hours "
            f"where day-ahead is 100+ over my forecast. No trade on the other {quiet} days.</p><table>{head}{rows}</table>")


def section(title, body):
    return f"<h2>{title}</h2>{body}"


body = (section(f"Day-ahead minus imbalance price, {day(tests['first'])} to {day(tests['last'])}", lights())
        + section("Each hour where day-ahead was 50+ over my forecast", scatter())
        + section("Backtest and live months apart", split())
        + section(f"{day(e['date'].min())} to {day(e['date'].max())}, hourly", event())
        + section(f"Where my forecast misses, backtest {day(period['first'])} to {day(period['last'])}", bias())
        + section(f"Intraday, {day(days['date'].min())} to {day(days['date'].max())}", intraday() + trades()))
updated = datetime.now(timezone.utc).strftime("%d %b %Y")

html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>DK1 price spikes</title>
<script src="{PLOTLY_JS}"></script>
<style>
  body {{ margin: 0; color: {INK}; font: 15px/1.55 {FONT}; background: #fff; }}
  header {{ padding: 16px 24px 14px; border-bottom: 1px solid #e7e5e4; display: flex; flex-wrap: wrap; align-items: baseline;
           gap: 4px 24px; }}
  header h1 {{ font-size: 18px; font-weight: 600; margin: 0; }}
  header p {{ margin: 0; color: {GREY}; }}
  header .links {{ margin-left: auto; font-size: 14px; }}
  header .links a {{ color: {GREY}; text-decoration: none; margin-left: 18px; }} header .links a:hover {{ color: {INK}; }}
  main {{ max-width: 1100px; margin: 0 auto; padding: 8px 24px 24px; }}
  h2 {{ font-size: 16px; font-weight: 600; margin: 30px 0 8px; }}
  .sub {{ color: {GREY}; font-size: 13px; margin: 0 0 6px; }}
  table {{ border-collapse: collapse; width: 100%; font-size: 14px; }}
  th, td {{ text-align: left; padding: 7px 8px 7px 0; border-bottom: 1px solid #e7e5e4; }}
  th {{ color: {GREY}; font-weight: 500; font-size: 13px; }} .n {{ text-align: right; font-variant-numeric: tabular-nums; }}
  .dot {{ width: 9px; height: 9px; border-radius: 50%; display: inline-block; margin-right: 6px; }}
  footer {{ max-width: 1100px; margin: 0 auto; padding: 0 24px 28px; color: {GREY}; font-size: 13px; }}
  footer a {{ color: {GREY}; }}
</style></head>
<body>
<header><h1>DK1 price spikes (WIP)</h1><p>Day-ahead far above my forecast, and the price at delivery</p>
<span class="links"><a href="https://jacobazu.github.io/">jacobazu.github.io</a><a href="{REPO}">code</a></span></header>
<main>{body}</main>
<footer>Data: <a href="https://www.energidataservice.dk">Energi Data Service</a> (Energinet, CC BY 4.0),
<a href="https://transparency.entsoe.eu">ENTSO-E</a>. Intraday: Nord Pool, daily sums only. Updated {updated}.</footer>
</body></html>"""

Path("docs").mkdir(exist_ok=True)
Path("docs/index.html").write_text(html, encoding="utf-8")
print("page written,", len(html) // 1024, "kB")
