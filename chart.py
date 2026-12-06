"""Chart of 2 to 5 Dec 2026 from results/event.csv. Writes results/event.png."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

e = pd.read_csv("results/event.csv")
e["t"] = pd.to_datetime(e["date"]) + pd.to_timedelta(e["hour"], unit="h")

fig, ax = plt.subplots(3, 1, figsize=(9, 7.5), sharex=True, gridspec_kw=dict(height_ratios=[2.2, 1.3, 1.3]))
a = ax[0]
a.plot(e["t"], e["imb"], color="#bbb", lw=1, label="DK1 imbalance")
a.plot(e["t"], e["de"], color="#7570b3", lw=1.5, label="Germany day-ahead")
a.plot(e["t"], e["model"], color="#1b9e77", lw=1.5, ls="--", label="my forecast")
a.plot(e["t"], e["da"], color="#111", lw=2, label="DK1 day-ahead")
a.set_ylabel("EUR/MWh")
a.set_ylim(min(0, e["imb"].min()), max(e["da"].max(), e["de"].max()) * 1.6)

a = ax[1]
a.plot(e["t"], e["wind_fc_de"] / 1000, color="#7570b3", lw=1.5, label="Germany wind forecast")
a.plot(e["t"], e["wind_fc_dk1"] / 1000, color="#d95f02", lw=1.5, ls="--", label="DK1 wind forecast")
a.plot(e["t"], e["wind"] / 1000, color="#d95f02", lw=2, label="DK1 wind")
a.set_ylabel("GW")

a = ax[2]
for col, c, name in [("flow_de", "#7570b3", "Germany"), ("flow_no", "#1f78b4", "Norway"), ("flow_se", "#e6ab02", "Sweden")]:
    a.plot(e["t"], e[col] / 1000, color=c, lw=1.5, label=name)
a.axhline(0, color="#999", lw=0.8)
a.set_ylabel("GW into DK1")

for a in ax:
    a.legend(frameon=False, fontsize=8, ncol=4, loc="upper left")
    a.spines[["top", "right"]].set_visible(False)
    for d in pd.to_datetime(e["date"].unique())[1:]:
        a.axvline(d, color="#ddd", lw=0.8, zorder=0)
ax[2].xaxis.set_major_formatter(mdates.DateFormatter("%a %d %b"))
ax[2].xaxis.set_major_locator(mdates.DayLocator())
fig.tight_layout()
fig.savefig("results/event.png", dpi=150)
