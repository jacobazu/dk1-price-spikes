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
REPO = "https://codeberg.org/jacobazu/dk1-price-spikes"

tests = json.load(open("results/tests.json"))
period = json.load(open("results/bias_period.json"))
e = pd.read_csv("results/event.csv")
e["t"] = pd.to_datetime(e["date"]) + pd.to_timedelta(e["hour"], unit="h")
sp = pd.read_csv("results/spike_hours.csv")
bp = pd.read_csv("results/bias_price.csv")
bw = pd.read_csv("results/bias_wind.csv")
days = pd.read_csv("results/intraday_days.csv")
trade = pd.read_csv("results/intraday_trade.csv")
dk = json.load(open("results/desk.json"))
idk = pd.read_csv("results/intraday_desk.csv")
BLOCKS = {"morning": (6, 11), "day": (12, 16), "evening": (17, 21)}


def style(fig, height, hover="x unified", top=10, legend_y=-0.08):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=top, b=10), font=dict(family=FONT, color=GREY, size=12),
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", hovermode=hover,
                      legend=dict(orientation="h", x=0, y=legend_y, font=dict(color=INK)))
    fig.update_xaxes(showgrid=False, linecolor=LINE)
    fig.update_yaxes(gridcolor=GRID, zerolinecolor=LINE)
    return fig.to_html(full_html=False, include_plotlyjs=False, config=dict(displayModeBar=False, responsive=True))


def day(d):
    t = pd.Timestamp(d)
    return f"{t.day} {t:%b %Y}"


def wd(d):
    return f"{pd.Timestamp(d):%a %d %b}"


def n(v, sign=False):
    return f"{v:+,.0f}" if sign else f"{v:,.0f}"


def gw(v):
    return f"{v / 1000:.1f}"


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
            "<th class='n'>Imbalance under day-ahead</th><th class='n'>p</th><th></th></tr>")
    return (f"<p class='sub'>Day-ahead minus imbalance price, EUR/MWh, {day(tests['first'])} to {day(tests['last'])}</p>"
            f"<table>{head}{''.join(rows)}</table>")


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


def flagged():
    fig = make_subplots(rows=1, cols=len(dk["days"]), subplot_titles=[wd(d) for d in dk["days"]], horizontal_spacing=0.06,
                        shared_yaxes=True)
    for i, d in enumerate(dk["days"], start=1):
        x = e[e["date"] == d]
        flag = x[(x["da"] - x["model"]) > 100]
        fig.add_trace(go.Scatter(x=x["hour"], y=x["model"], name="My forecast", line=dict(color=MODEL, width=2, dash="dash"),
                                 showlegend=i == 1, hovertemplate="%{y:.0f}"), 1, i)
        fig.add_trace(go.Scatter(x=x["hour"], y=x["da"], name="Day-ahead", line=dict(color=INK, width=2.5),
                                 showlegend=i == 1, hovertemplate="%{y:.0f}"), 1, i)
        fig.add_trace(go.Scatter(x=flag["hour"], y=flag["da"], mode="markers", name="100+ over, short 1 MW",
                                 marker=dict(color=RED, size=8), showlegend=i == 1, hoverinfo="skip"), 1, i)
    fig.update_yaxes(title="EUR/MWh", col=1)
    fig.update_xaxes(title="hour", dtick=3)
    fig.update_annotations(font=dict(color=INK, size=13))
    return style(fig, 330, top=34, legend_y=-0.3)


def first_day():
    d = list(dk["days"])[0]
    x = e[e["date"] == d]
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.08, row_heights=[0.6, 0.4])
    for b, (a, z) in BLOCKS.items():
        fig.add_vrect(x0=a - 0.5, x1=z + 0.5, fillcolor=GRID, line_width=0, layer="below")
        fig.add_annotation(x=(a + z) / 2, y=1.04, yref="paper", text=b, showarrow=False, font=dict(color=GREY, size=11))
    for col, name, c, w, dash, row in [("imb", "Imbalance price", IMB, 2, None, 1), ("da", "Day-ahead", INK, 2.5, None, 1),
                                        ("wind_fc_dk1", "DK1 wind, day-ahead forecast", WIND, 1.5, "dot", 2),
                                        ("wind_id_dk1", "DK1 wind, intraday forecast", WIND, 1.5, "dash", 2),
                                        ("wind", "DK1 wind", WIND, 2.5, None, 2)]:
        div = 1000 if row == 2 else 1
        fig.add_trace(go.Scatter(x=x["hour"], y=x[col] / div, name=name, line=dict(color=c, width=w, dash=dash),
                                 hovertemplate="%{y:.0f}" if div == 1 else "%{y:.2f}"), row, 1)
    fig.update_yaxes(title="EUR/MWh", row=1)
    fig.update_yaxes(title="GW", row=2)
    fig.update_xaxes(title="hour", dtick=3, row=2)
    bl = dk["days"][d]["blocks"]
    rows = "".join(f"<tr><td>{b} ({BLOCKS[b][0]:02d} to {BLOCKS[b][1]:02d})</td><td class='n'>{v['da'] - v['imb']:+.0f}</td>"
                   f"<td class='n'>{v['wind_fc']}</td><td class='n'>{v['wind_id']}</td><td class='n'>{v['wind']}</td></tr>"
                   for b, v in sorted(bl.items(), key=lambda kv: BLOCKS[kv[0]][0]))
    head = ("<tr><th></th><th class='n'>Day-ahead minus imbalance</th><th class='n'>Wind forecast, day-ahead, MW</th>"
            "<th class='n'>Intraday forecast, MW</th><th class='n'>Actual, MW</th></tr>")
    return style(fig, 420, top=24) + f"<table>{head}{rows}</table>"


def choices():
    names = {"all": "every flagged hour", "evening": "evening only", "none": "no trade"}
    fig = make_subplots(rows=1, cols=len(dk["days"]), subplot_titles=[wd(d) for d in dk["days"]], shared_yaxes=True,
                        horizontal_spacing=0.06)
    for i, d in enumerate(dk["days"], start=1):
        ie = dk["days"][d]["imbalance_exit"]
        it = idk[idk["date"] == d].set_index("choice")
        fig.add_trace(go.Bar(x=[names[k] for k in names], y=[it.loc[k, "eur"] for k in names], name="Bought back intraday",
                             marker_color=INK, showlegend=i == 1, hovertemplate="%{y:+.0f} EUR<extra></extra>"), 1, i)
        fig.add_trace(go.Bar(x=[names[k] for k in names], y=[ie[k] for k in names], name="Day-ahead minus imbalance",
                             marker_color=IMB, showlegend=i == 1, hovertemplate="%{y:+.0f} EUR<extra></extra>"), 1, i)
    fig.update_yaxes(title="EUR, 1 MW per hour", col=1)
    fig.update_annotations(font=dict(color=INK, size=13))
    return style(fig, 340, top=34, legend_y=-0.2)


def p(*text):
    return "".join(f"<p>{t}</p>" for t in text)


# the numbers the text uses, all from results/
s = tests["sets"]
o50, o100, o150, al = s["over_50"], s["over_100"], s["over_150"], s["all"]
before = o100["before"]
d1, d2 = list(dk["days"])
D1, D2 = dk["days"][d1], dk["days"][d2]
T1, T2 = f"{pd.Timestamp(d1):%A}", f"{pd.Timestamp(d2):%A}"
long1, long2 = f"{T1} {pd.Timestamp(d1).day} {pd.Timestamp(d1):%B}", f"{T2} {pd.Timestamp(d2).day} {pd.Timestamp(d2):%B}"
wed = (pd.Timestamp(d1) - pd.Timedelta(days=1))
W = f"{wed:%A}"
mean = e.groupby("date").mean(numeric_only=True)
x1 = e[e["date"] == d1]
spike = x1.loc[x1["imb"].idxmax()]
two = e[e["date"].isin([d1, d2])]
m1, ev1 = D1["blocks"]["morning"], D1["blocks"]["evening"]
ie1, ie2 = D1["imbalance_exit"], D2["imbalance_exit"]
a1 = idk[idk["date"] == d1].set_index("choice")["eur"]
a2 = idk[idk["date"] == d2].set_index("choice")["eur"]
tr = trade.set_index("date")
t1, t2 = tr.loc[d1], tr.loc[d2]
dv = days.set_index("date")["da_minus_vwap"]
pb, pw = bp.set_index("band"), bw.set_index("band")
flag = D1["flagged"] + D2["flagged"]
live = o100["split"]["live"]
bt = o100["split"]["backtest"]
hrs = lambda b: f"{BLOCKS[b][0]:02d} to {BLOCKS[b][1]:02d}"

story = (
    p(f"At noon on {W} {wed.day} {wed:%B} the day-ahead auction for {T1} cleared in western Denmark (DK1) at "
      f"{n(D1['da'])} EUR/MWh on average, with one hour at {n(x1['da'].max())}. My forecast for the day had said "
      f"{n(D1['model'])}. The next day went the same way: {n(D2['da'])} from the auction, {n(D2['model'])} from me.",
      "A miss like that first makes me ask what my model got wrong. It also made me wonder about something else. The "
      "auction is only the first price for an hour. After it, the intraday market keeps trading until shortly before "
      "delivery, and in the hour itself every MWh that is off plan is settled at Energinet's imbalance price. So when "
      "the auction clears far above my forecast, does the price come back down by delivery? And could the size of the "
      "gap tell me that in advance?",
      "The four days around it, hour by hour:")
    + event()
    + p(f"The wind is the first thing that stands out. Germany's wind forecast fell from "
        f"{gw(mean.loc[wed.strftime('%Y-%m-%d'), 'wind_fc_de'])} GW on average on {W} to {gw(D1['wind_fc_de'])} GW on "
        f"{T1} and {gw(D2['wind_fc_de'])} GW on {T2}, and DK1 had only about {gw(two['wind'].mean())} GW of its own over "
        f"the two days. On {T1} DK1 even cleared above Germany ({n(D1['da'])} against {n(mean.loc[d1, 'de'])}) while "
        f"sending {gw(-mean.loc[d1, 'flow_de'])} GW south and taking in {gw(mean.loc[d1, 'flow_no'])} GW from Norway "
        f"and {gw(mean.loc[d1, 'flow_se'])} GW from Sweden.",
        "None of that explains the price on its own. What it gave me was a place to start. The low wind was visible in "
        "the forecasts around the auction, so if my model has a weak spot, days like these are where I would expect to "
        "find it. That is where I looked next.")

    + "<h2>First, my own forecast</h2>"
    + p(f"Before blaming the market I looked at my model. Over the backtest, {day(period['first'])} to "
        f"{day(period['last'])}, it is close at normal prices and too low at high ones. Below 100 EUR/MWh it is off by "
        f"{pb.loc['under 100', 'error']:+.1f} on average. In the {pb.loc['over 400', 'hours']} hours above 400 it was "
        f"{pb.loc['over 400', 'error']:.0f} too low. It also runs low when Germany is short of wind: "
        f"{pw.loc['under 5', 'error']:+.1f} in hours with less than 5 GW forecast, {pw.loc['over 40', 'error']:+.1f} "
        f"with more than 40 GW.")
    + bias()
    + p(f"So the direction on {T1} was no surprise. In the backtest my forecast ran low in hours with little German "
        f"wind. By about {pw.loc['under 5', 'error']:.0f} EUR/MWh. The miss was {n(D1['da'] - D1['model'])}.",
        f"That leaves two ways to read a gap like {T1}'s. One is that the market overshot, and the auction price was "
        f"higher than the hour turned out to be worth. The other is that my model underestimates expensive hours, and "
        f"the auction was about right. From the gap alone I can't tell which.")

    + "<h2>Does the price come back down?</h2>"
    + p("The two readings say different things about delivery. If the market overshot, the price should tend to come "
        "down by the time the hour is delivered. If it is mostly my model, the auction should be about right on average, "
        "and there is nothing to come down from. The imbalance price is the natural place to check: it is what anyone off "
        "plan pays or gets in the hour itself. So I compared the two prices hour by hour.",
        f"First a baseline. Across every hour from {day(tests['first'])} to {day(tests['last'])}, all {n(al['hours'])} "
        f"of them, the two prices are about level: day-ahead ends {-al['mean']:.1f} below the imbalance price on "
        f"average, with a median of {al['median']:+.1f}. On an ordinary hour there is nothing to see. Then I narrowed it "
        f"down to the hours where the auction cleared at least 50, 100 and 150 above my forecast.")
    + lights()
    + p(f"Reading down the table, the averages move the way I would expect if the market sometimes overshoots. In hours where the auction cleared 50 or more above "
        f"my forecast, the imbalance price ended about {o50['mean']:.0f} below day-ahead on average. At 100 or more it "
        f"was about {o100['mean']:.0f}, and {o100['share_above']:.0%} of those hours ended with the imbalance price under "
        f"day-ahead. At 150 or more, about {o150['mean']:.0f}. The bigger the gap, the further below it ended.",
        f"None of it clears the usual 5% bar, though. At 50 or more the p-value is {o50['p']:.2f}. The 100+ row comes "
        f"closest at {o100['p']:.2f}, which is still short of it, and 150+ has only {o150['days']} days, too few to "
        f"conclude anything. Hours on the same day move together, so I count the evidence by day: {o100['hours']} hours "
        f"turn into {o100['days']} days, and a few of those days carry much of the average.")
    + "<p class='sub'>Each dot is one hour that cleared 50 or more over my forecast. Above the line the imbalance price "
      "ended under day-ahead.</p>" + scatter()
    + p(f"Then I noticed a problem with my own sample. It runs to {day(tests['last'])}, so {T1} and {T2} are in it: "
        f"{flag} of the {o100['hours']} hours at 100 or more. Using only the hours before {pd.Timestamp(d1).day} "
        f"{pd.Timestamp(d1):%B}, which is what the history looked like on {W} afternoon, the average is "
        f"{before['mean']:+.0f} (median {before['median']:+.0f}), p = {before['p']:.2f} on {before['days']} days. "
        f"Weaker, and much less clear.",
        f"Most of the history is also backtest: forecasts my model made afterwards for past days. In the live months, "
        f"with forecasts saved before each auction, the 100+ hours ended {live['mean']:.0f} over the imbalance price "
        f"against {bt['mean']:.0f} in the backtest months. That live figure rests on {live['days']} days, and {T1} and "
        f"{T2} are two of them.")
    + split()

    + "<h2>Two days, one idea</h2>"
    + p(f"Averages only go so far when the question is whether something could be traded. A signal is held one day at "
        f"a time. The mean says nothing about how the result is spread across hours, how often a day goes against you, "
        f"or how much one bad hour can cost, and those decide whether a signal is usable at all. You only see them by "
        f"going through days.",
        f"{T1} and {T2} started this, and both are in the live record, with my forecast saved before the auction. So I "
        f"went through them hour by hour.",
        "Say I had acted on it. The simplest version: in every hour where the auction cleared more than 100 above my "
        "forecast, go short 1 MW and close it before delivery. Once the auction has cleared you can no longer sell at its "
        "price, so the trade I can actually test is in the intraday market: sell at the first intraday trade for the hour "
        "and buy back at the average price of its last three hours of trading. Next to it I show day-ahead minus the "
        "imbalance price for the same hours. That one measures how far the price moved. Nobody could have sold at the "
        "auction price after seeing it.",
        f"The idea flagged {D1['flagged']} hours on {T1} and {D2['flagged']} on {T2}, most of each day from morning to "
        f"evening.")
    + flagged()

    + f"<h2>{long1}</h2>"
    + p(f"{T1} did not go the way the history suggested. The trouble was the morning. At {spike['hour']:02.0f}:00 the "
        f"auction had cleared at {n(spike['da'])}, and the imbalance price ended at {n(spike['imb'])}. Against "
        f"imbalance, that one hour cost {n(spike['imb'] - spike['da'])} on a 1 MW short. Across the morning "
        f"({hrs('morning')}) the imbalance price ended {m1['imb'] - m1['da']:.0f} above day-ahead on average. The "
        f"evening went the other way: from {hrs('evening')} it ended {ev1['da'] - ev1['imb']:.0f} below.")
    + first_day()
    + p(f"I checked whether wind could have warned me. In the evening DK1 wind came in {ev1['wind'] - ev1['wind_fc']:.0f} "
        f"MW above its day-ahead forecast, and ENTSO-E's intraday wind forecast had only "
        f"{ev1['wind_id'] - ev1['wind_fc']:+.0f} MW of that. So no warning there. The morning had more wind than "
        f"forecast as well ({n(m1['wind'])} MW against {n(m1['wind_fc'])}), and the imbalance price still went up. I "
        f"don't know what drove that morning, and this data can't say.",
        f"The intraday market hardly moved off the auction that day: day-ahead minus the intraday average price was "
        f"{dv[d1]:+.1f} over the 24 hours. The short made {n(t1['eur'], True)} EUR over the {t1['hours']:.0f} hours, but "
        f"{t1['losing']:.0f} of them lost money, the worst by {n(-t1['worst'])} EUR, and in one hour the intraday price at "
        f"some point stood {n(t1['worst_move'])} above where the short was sold. Day-ahead minus imbalance for the same "
        f"hours came to {n(ie1['all'], True)}.")

    + f"<h2>{long2}</h2>"
    + p(f"{T2} is a fair second test, because on everything I could see before delivery it looked like {T1}. "
        f"Germany's wind forecast was even lower, {gw(D2['wind_fc_de'])} GW against {gw(D1['wind_fc_de'])}. The auction "
        f"cleared {n(D2['da'] - D2['model'])} over my forecast on average, against {n(D1['da'] - D1['model'])}. The "
        f"signal flagged {D2['flagged']} hours, against {D1['flagged']}. Same signal, same 1 MW per hour.",
        f"This time the price came down. Over the day the imbalance price ended {n(mean.loc[d2, 'da'] - mean.loc[d2, 'imb'])} "
        f"below day-ahead, and intraday traded {dv[d2]:.0f} below it on average. The short made "
        f"{n(t2['eur'], True)} EUR with {'no losing hour' if t2['losing'] == 0 else f'{t2.losing:.0f} losing hours'}, "
        f"and the largest move against it inside an hour was {n(t2['worst_move'])}. Day-ahead minus imbalance came to "
        f"{n(ie2['all'], True)}.")

    + "<h2>Same signal, two outcomes</h2>"
    + choices()
    + p(f"Looking back at {T1} it is tempting to make a new plan: skip the morning, short only the evening. On {T1} that "
        f"would have made {n(a1['evening'], True)} instead of {n(a1['all'], True)}. On {T2} the same plan made "
        f"{n(a2['evening'], True)} against {n(a2['all'], True)}. A plan picked from one day did not carry to the next.",
        f"Both days started from the same signal, and on both the auction cleared well above my forecast. What differed "
        f"was what happened between the auction and delivery. On {T2} the price moved down toward my forecast. On {T1} "
        f"intraday traded at about the auction level on average, and at delivery the imbalance price jumped in the morning and fell in "
        f"the evening. Nothing I had on {W} separated the two days.")

    + "<h2>What I learned</h2>"
    + p(f"So, does the price come back down when the auction clears far above my forecast? In this history it leans "
        f"that way, more so the bigger the gap, but the evidence is thin. At 100 or more the p-value is "
        f"{o100['p']:.2f} with {T1} and {T2} in the sample and {before['p']:.2f} without them, and a handful of days "
        f"carry the average. Part of the pattern may also come from my own model being too low whenever prices are "
        f"high, and a gap between my forecast and the auction mixes the two.",
        f"The two days add what the averages can't show. The same signal, at the same size, made money on both days, but on "
        f"{T1} {t1['losing']:.0f} of {t1['hours']:.0f} hours lost and the morning went the wrong way at imbalance before "
        f"the evening pulled it back. Hours picked with hindsight from one day did not carry to the next. Two days are far "
        f"too few to call this a strategy.",
        "What stays with me is that the auction is a forecast too: everyone's best guess at noon the day before. On both "
        "days it was far above mine. On one, delivery moved toward me. On the other, it first moved further away. The "
        "real question is whether the auction's own misses carry information about what happens at delivery, and so "
        "far the data only hints at an answer.")
)

details = (
    "<h2>Details</h2>"
    + p(f"Day-ahead and imbalance prices are hourly averages of the quarter-hours, Danish time. An hour counts only if "
        f"all four imbalance quarters have a price. My forecast is the mean of three models from "
        f"<a href='https://codeberg.org/jacobazu/dk1-price-forecasting'>dk1-price-forecasting</a>: backtest to "
        f"{day(period['last'])}, then the live forecast saved before each auction. Backfilled days are left out. The "
        f"p-values are two-sided t-tests on the mean of day-ahead minus imbalance, with standard errors clustered by "
        f"delivery day. Sets with fewer than 20 days are shown without a conclusion. "
        f"<a href='{REPO}/src/branch/main/RULES.md'>Method</a>, "
        f"<a href='{REPO}/src/branch/main/results/tests.json'>numbers</a>.")
    + f"<h3>Intraday, {day(days['date'].min())} to {day(days['date'].max())}</h3>"
    + p("Nord Pool does not allow publishing its intraday data, so this part runs on my laptop and only daily results "
        "are here.")
    + intraday() + trades()
    + "<h3>Limits</h3><ul>"
      "<li>Most of the history is backtest, forecasts made afterwards for past days.</li>"
      "<li>ENTSO-E's day-ahead wind forecasts were fetched later and may have changed after the auction. The intraday "
      "wind forecast is the latest version ENTSO-E holds, which may differ from what was on screen at the time.</li>"
      "<li>The imbalance price is what an unbalanced position pays at delivery. Day-ahead minus imbalance measures the "
      "move; nobody can sell at the day-ahead price after seeing it.</li>"
      "<li>Intraday: the first trade can be thin. No fees, no slippage.</li></ul>"
)

updated = datetime.now(timezone.utc).strftime("%d %b %Y")

html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>DK1 price spikes</title>
<script src="{PLOTLY_JS}"></script>
<style>
  body {{ margin: 0; color: {INK}; font: 16px/1.6 {FONT}; background: #fff; }}
  header {{ padding: 16px 24px 14px; border-bottom: 1px solid #e7e5e4; display: flex; flex-wrap: wrap; align-items: baseline;
           gap: 4px 24px; }}
  header h1 {{ font-size: 18px; font-weight: 600; margin: 0; }}
  header p {{ margin: 0; color: {GREY}; }}
  header .links {{ margin-left: auto; font-size: 14px; }}
  header .links a {{ color: {GREY}; text-decoration: none; margin-left: 18px; }} header .links a:hover {{ color: {INK}; }}
  main {{ max-width: 1000px; margin: 0 auto; padding: 8px 24px 24px; }}
  main > p, main > ul {{ max-width: 680px; }}
  h2 {{ font-size: 19px; font-weight: 600; margin: 40px 0 8px; }}
  h3 {{ font-size: 16px; font-weight: 600; margin: 26px 0 6px; }}
  a {{ color: {INK}; }}
  .sub {{ color: {GREY}; font-size: 13px; margin: 14px 0 6px; }}
  table {{ border-collapse: collapse; width: 100%; font-size: 14px; margin: 6px 0 10px; }}
  th, td {{ text-align: left; padding: 7px 8px 7px 0; border-bottom: 1px solid #e7e5e4; }}
  th {{ color: {GREY}; font-weight: 500; font-size: 13px; }} .n {{ text-align: right; font-variant-numeric: tabular-nums; }}
  .dot {{ width: 9px; height: 9px; border-radius: 50%; display: inline-block; margin-right: 6px; }}
  footer {{ max-width: 1000px; margin: 0 auto; padding: 0 24px 28px; color: {GREY}; font-size: 13px; }}
  footer a {{ color: {GREY}; }}
</style></head>
<body>
<header><h1>DK1 price spikes (WIP)</h1><p>When day-ahead clears far above my forecast, where does the price end up?</p>
<span class="links"><a href="https://jacobq.dk/">jacobq.dk</a><a href="{REPO}">code</a></span></header>
<main>{story}{details}</main>
<footer>Data: <a href="https://www.energidataservice.dk">Energi Data Service</a> (Energinet, CC BY 4.0),
<a href="https://transparency.entsoe.eu">ENTSO-E</a>. Intraday: Nord Pool, daily sums only. Updated {updated}.</footer>
</body></html>"""

Path("docs").mkdir(exist_ok=True)
Path("docs/index.html").write_text(html, encoding="utf-8")
print("page written,", len(html) // 1024, "kB")
