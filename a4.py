"""ECO346 Assignment 4, FA24-BED-003. Run from the repository root: python code/a4.py
Needs: pandas numpy geopandas matplotlib mapclassify"""
from pathlib import Path
import numpy as np
import pandas as pd
import geopandas as gpd
import mapclassify
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, Normalize
from matplotlib.cm import ScalarMappable
from matplotlib.patches import Patch
from matplotlib.lines import Line2D

BASE = "https://raw.githubusercontent.com/rafi-amiruddin/DVTE/main/data/"
FIG = Path("figures"); FIG.mkdir(exist_ok=True)
GRAY, CMAP = "#bdbdbd", "YlOrRd"
SRC = "Source: PSLM 2019–20"
VAR = "Food-insecure households (FIES ≥ 4), 2019–20"
AEA = "+proj=aea +lat_1=26 +lat_2=35 +lat_0=30 +lon_0=69 +datum=WGS84 +units=m"
PROJ = "Projection: Albers Equal-Area Conic (standard parallels 26°N, 35°N; central meridian 69°E)"

gdf = gpd.read_file(BASE + "geo/pak_districts_pslm2019.gpkg")
hh = pd.read_csv(BASE + "pslm_hh_subset.csv", usecols=["dist_code", "psu", "hhweight", "fies_raw"])
codes = pd.read_csv(BASE + "geo/pslm2019_district_codes.csv")

N = 3
k = (N - 1) % 126 + 1
focus = int(codes.dist_code.iloc[k - 1])

valid = hh.dropna(subset=["fies_raw"]).copy()
valid["fi"] = (valid.fies_raw >= 4).astype(float)
valid["wfi"] = valid.fi * valid.hhweight

def share(d, key):
    s = d.groupby(key)[["wfi", "hhweight"]].sum()
    return 100 * s.wfi / s.hhweight

# Q1
d = pd.DataFrame({"share": share(valid, "dist_code"),
                  "n": hh.groupby("dist_code").size(),
                  "n_valid": valid.groupby("dist_code").size()})
m = gdf.merge(d, left_on="dist_code", right_index=True, how="left")
print("Q1 districts:", len(d), "| map units with a value:", m.share.notna().sum(), "of", len(m))
print("Q1 districts with n < 50:", (d.n < 50).sum(), "| using non-missing FIES:", (d.n_valid < 50).sum())
print("households:", len(hh), "| missing fies_raw:", hh.fies_raw.isna().sum())

# Q2
vals = m.share.dropna()
schemes = {"Quantile": mapclassify.Quantiles(vals, k=5), "Fisher–Jenks": mapclassify.FisherJenks(vals, k=5)}
for name, s in schemes.items():
    print(f"Q2 {name} breaks: min {vals.min():.2f},", np.round(s.bins, 2).tolist(), "counts", s.counts.tolist())
    m[name] = np.where(m.share.notna(), np.searchsorted(s.bins, m.share.fillna(0)) + 1, np.nan)

mp = m.to_crs(AEA)
small = mp[mp.n < 50]

def base(ax, data):
    data[data.share.isna()].plot(ax=ax, color=GRAY, edgecolor="white", linewidth=0.3)
    ax.set_axis_off()

def mark(ax):
    if len(small):
        pts = small.geometry.representative_point()
        ax.scatter(pts.x, pts.y, marker="x", s=20, c="black", linewidths=0.9, zorder=5)

def handles():
    return [Patch(color=GRAY, label="Not surveyed"),
            Line2D([], [], marker="x", ls="", color="black", label="Fewer than 50 households")]

def classed(ax, name):
    s = schemes[name]
    edges = np.r_[vals.min(), s.bins]
    cmap = plt.get_cmap(CMAP, 5)
    base(ax, mp)
    colors = [cmap(int(c) - 1) for c in mp[name].dropna()]
    mp[mp.share.notna()].plot(ax=ax, color=colors, edgecolor="white", linewidth=0.3)
    mark(ax)
    lab = [Patch(color=cmap(i), label=f"{i+1}: {edges[i]:.1f}–{edges[i+1]:.1f}%") for i in range(5)]
    ax.legend(handles=lab, title="Class (share of households)", loc="lower right", fontsize=8, title_fontsize=8, frameon=False)
    ax.set_title(f"{name} breaks", fontsize=11)

fig, axes = plt.subplots(1, 2, figsize=(16, 9))
for ax, name in zip(axes, schemes):
    classed(ax, name)
fig.suptitle(f"{VAR}, by district\n{SRC}", fontsize=13)
fig.legend(handles=handles(), loc="lower center", bbox_to_anchor=(0.5, 0.05), ncol=2, frameon=False)
fig.text(0.5, 0.02, PROJ, ha="center", fontsize=8)
fig.savefig(FIG / "q2_quantile_vs_fisherjenks.svg", bbox_inches="tight"); plt.close(fig)

fig, ax = plt.subplots(figsize=(9, 9))
classed(ax, "Quantile")
ax.set_title(f"{VAR}, by district\n{SRC}", fontsize=12)
fig.legend(handles=handles(), loc="lower center", bbox_to_anchor=(0.5, 0.05), ncol=2, frameon=False)
fig.text(0.5, 0.02, PROJ, ha="center", fontsize=8)
fig.savefig(FIG / "q5_original_quantile.svg", bbox_inches="tight"); plt.close(fig)

# Q3: province codes come from the map's pslm_prov
lookup = gdf.dropna(subset=["dist_code"]).set_index("dist_code")
valid["prov"] = valid.dist_code.map(lookup.pslm_prov)
assert valid.prov.notna().all()
prov = share(valid, "prov")
names = (lookup[lookup.province.isin(["Khyber Pakhtunkhwa", "Punjab", "Sindh", "Balochistan"])]
         .groupby("pslm_prov").province.agg(lambda x: x.mode()[0]))
for code, v in prov.items():
    print(f"Q3 {names[code]}: {v:.1f}%")

norm = Normalize(0, np.ceil(vals.max() / 10) * 10)
pm = mp.dropna(subset=["pslm_prov"]).dissolve("pslm_prov")[["geometry"]]
pm["share"] = prov
fig, axes = plt.subplots(1, 2, figsize=(16, 9))
for ax, data, title in [(axes[0], mp[mp.share.notna()], "Districts"), (axes[1], pm, "Provinces")]:
    base(ax, mp)
    data.plot(ax=ax, column="share", cmap=CMAP, norm=norm, edgecolor="white", linewidth=0.3)
    ax.set_title(title)
mark(axes[0])
for code, row in pm.iterrows():
    p = row.geometry.representative_point()
    axes[1].text(p.x, p.y, f"{names[code]}\n{row.share:.1f}%", ha="center", fontsize=9,
                 bbox=dict(fc="white", ec="none", alpha=0.8))
cb = fig.colorbar(ScalarMappable(norm=norm, cmap=CMAP), ax=axes, orientation="horizontal",
                  fraction=0.04, pad=0.03, aspect=40)
cb.set_label("Share of households that are food insecure (%)")
fig.suptitle(f"{VAR}: district and province\n{SRC}", fontsize=13)
fig.legend(handles=handles(), loc="lower right", frameon=False)
fig.text(0.5, 0.01, PROJ, ha="center", fontsize=8)
fig.savefig(FIG / "q3_district_vs_province.svg", bbox_inches="tight"); plt.close(fig)

# Q4
f = m[m.dist_code == focus].iloc[0]
print(f"Q4 k={k}: {f.district} (code {focus}) share {f.share:.2f}% n={int(f.n)} n_valid={int(f.n_valid)} "
      f"quantile class {int(f['Quantile'])}, Fisher-Jenks class {int(f['Fisher–Jenks'])}")

# 95% intervals: linearised ratio estimator, households clustered by PSU
# (strata are not used because the subset does not include them)
def se(g):
    p = g.wfi.sum() / g.hhweight.sum()
    z = (g.hhweight * (g.fi - p)).groupby(g.psu).sum()
    c = len(z)
    return 100 * np.sqrt(c / (c - 1) * (z ** 2).sum()) / g.hhweight.sum()

d["se"] = pd.Series({code: se(g) for code, g in valid.groupby("dist_code")})
d["lo"] = (d.share - 1.96 * d.se).clip(0)
d["hi"] = (d.share + 1.96 * d.se).clip(upper=100)
r = d[["share", "lo", "hi"]].loc[focus]
print(f"Q4 95% interval: {r.lo:.1f} to {r.hi:.1f}")

# Q5: redesign as a ranked interval plot
info = lookup[["district", "province"]]
t = d.join(info).sort_values("share").reset_index()
q = schemes["Quantile"].bins
half = int(np.ceil(len(t) / 2))
fig, axes = plt.subplots(1, 2, figsize=(14, 13), sharex=True)
for ax, part in zip(axes, [t.iloc[half:], t.iloc[:half]]):
    y = np.arange(len(part))
    colors = np.where(part.dist_code == focus, "#0057b8", "#444444")
    ax.hlines(y, part.lo, part.hi, color=colors, linewidth=1.4)
    ax.scatter(part.share, y, s=20, facecolors=np.where(part.n < 50, "white", colors), edgecolors=colors, zorder=3)
    for b in q[:-1]:
        ax.axvline(b, color="#d7301f", linewidth=0.6, ls="--")
    ax.set_yticks(y, [f"{a} (n={n})" for a, n in zip(part.district, part.n)], fontsize=7)
    for lab, code in zip(ax.get_yticklabels(), part.dist_code):
        if code == focus:
            lab.set_color("#0057b8"); lab.set_fontweight("bold")
    ax.set_ylim(-1, len(part)); ax.grid(axis="x", alpha=0.3)
    ax.set_xlabel("Food-insecure households (%), with 95% interval")
axes[0].set_title("Higher half"); axes[1].set_title("Lower half")
fig.suptitle(f"{VAR}: district estimates and their uncertainty\n{SRC}", fontsize=13)
fig.text(0.5, 0.005, "Dashed red lines: quantile class breaks. Hollow dot: fewer than 50 households. "
         "Blue: focus district. Not a map, so no projection. Unsurveyed areas are not listed.", ha="center", fontsize=9)
fig.tight_layout(rect=(0, 0.015, 1, 0.97))
fig.savefig(FIG / "q5_redesign_intervals.svg"); plt.close(fig)

straddle = sum(((d.lo < b) & (d.hi > b)) for b in q[:-1]) > 0
print("Q5 districts whose interval crosses a quantile break:", int(straddle.sum()), "of", len(d))
print("Q5 median interval half-width:", round(float((1.96 * d.se).median()), 1))
for code, g in t.join(t.dist_code.map(lookup.pslm_prov).rename("p")).groupby("p"):
    print(names[code], "district range:", g.iloc[0].district, round(g.share.min(), 1), "to", g.iloc[-1].district, round(g.share.max(), 1))
