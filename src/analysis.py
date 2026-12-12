"""
Draws two figures for the project website (docs/index.md).

  topic_share_citywide.png            % of reviews that mention each topic, all five boroughs together
  rating_price_model_by_borough.png   predicted chance of a Positive review by rating and by price, per borough

Run     python src/analysis.py   (from the repository root)
Reads   outputs/sample_2500_classified.csv, data/processed/listings_combined_cleaned.csv
Writes  docs/img/topic_share_citywide.png, docs/img/rating_price_model_by_borough.png
Needs   pandas, numpy, scipy, statsmodels, matplotlib   (all in requirements.txt)
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from matplotlib.lines import Line2D
from matplotlib.ticker import FixedLocator, FuncFormatter
from scipy.special import expit
from statsmodels.stats.proportion import proportion_confint

# ------------------------------------------------------------------ paths
ROOT = Path(__file__).resolve().parents[1]   # this file sits in src/
IMG_DIR = ROOT / "docs" / "img"

TOPICS = ["Amenities", "Host", "Location", "Cleanliness", "Other", "Check-in", "Price"]
BOROUGHS = ["Manhattan", "Brooklyn", "Queens", "Bronx", "Staten Island"]
RATING_CAP = 5.05   # rating curve: x = -log(5.05 - rating); ratings bunch near 5, so the curve must bend there

# ------------------------------------------------------------------ data
reviews = pd.read_csv(ROOT / "outputs/sample_2500_classified.csv", dtype={"review_id": str, "listing_id": str})
listings = pd.read_csv(ROOT / "data/processed/listings_combined_cleaned.csv",
                       usecols=["id", "accommodates"], dtype={"id": str})
df = reviews.merge(listings, left_on="listing_id", right_on="id")
assert len(df) == 2500 and df["review_id"].is_unique, "expected 2,500 unique reviews"
assert df["llm_sentiment"].isin(["Positive", "Negative", "Mixed", "Unclear"]).all()
df = df.rename(columns={"neighbourhood_group_cleansed": "borough", "review_scores_rating": "rating"})
df["price_pp"] = df["ave_price_quote_price_per_night"] / df["accommodates"]   # price per person per night
for t in TOPICS:
    df[t] = df["llm_topic"].apply(lambda s, t=t: t in [x.strip() for x in s.split(";")]).astype(int)


def pct(x, d=0):
    return f"{x * 100:.{d}f}%"


def pfmt(p):
    """'< 0.001', '= 0.015', '= 0.07' style p-values."""
    return "< 0.001" if p < 0.001 else f"= {p:.3f}" if p < 0.05 else f"= {p:.2f}"


# ------------------------------------------------------------------ numbers behind topic_share_citywide.png
# share of all reviews that mention each topic, with a 95% Wilson confidence interval
city = {}
for t in TOPICS:
    lo, hi = proportion_confint(df[t].sum(), len(df), method="wilson")
    city[t] = (df[t].mean(), lo, hi)

# ------------------------------------------------------------------ model behind rating_price_model_by_borough.png
# review-level logistic regression: Positive vs Mixed/Negative (Unclear dropped), listing-clustered SEs
rv = df[df.llm_sentiment != "Unclear"].copy()
rv["pos"] = (rv.llm_sentiment == "Positive").astype(int)
rv["x"] = -np.log(RATING_CAP - rv.rating)                       # curved rating term
PRICE_MED = rv.price_pp.median()
rv["lp2"] = np.log2(rv.price_pp) - np.log2(PRICE_MED)           # 0 = median price; +1 = price doubled
rv["bor"] = pd.Categorical(rv.borough, categories=BOROUGHS)
rv["g"] = pd.factorize(rv.listing_id)[0]


def logit(formula, data=rv):
    return smf.glm(formula, data=data, family=sm.families.Binomial()).fit(
        cov_type="cluster", cov_kwds={"groups": data["g"]})


def wald_interaction(formula, token):
    m = logit(formula)
    names = list(m.params.index)
    idx = [i for i, n in enumerate(names) if ":" in n and token in n]
    R = np.zeros((len(idx), len(names)))
    for k, i in enumerate(idx):
        R[k, i] = 1
    w = m.wald_test(R, scalar=True)
    return float(w.statistic), float(w.pvalue), len(idx)


def predict_ci(res, newdata, cols=("x", "lp2")):
    """Predicted probability with a 95% CI (cluster-robust, on the logit scale).
    Works for the one-borough fits 'pos ~ x + lp2' (intercept + the columns in `cols`)."""
    names = ["Intercept", *cols]
    X = np.column_stack([np.ones(len(newdata))] + [newdata[c].values for c in cols])
    beta = res.params[names].values
    cov = res.cov_params().loc[names, names].values
    eta = X @ beta
    se = np.sqrt(np.einsum("ij,jk,ik->i", X, cov, X))
    return expit(eta), expit(eta - 1.96 * se), expit(eta + 1.96 * se)


m_common = logit("pos ~ x + lp2 + C(bor)")                               # one slope for all boroughs (grey lines)
w_r = wald_interaction("pos ~ x*C(bor) + lp2", "x")                      # do the rating curves differ by borough?
w_p = wald_interaction("pos ~ x + lp2*C(bor)", "lp2")                    # do the price curves differ by borough?
fit_b = {b: logit("pos ~ x + lp2", rv[rv.bor == b]) for b in BOROUGHS}   # one fit per borough (blue lines)

# ------------------------------------------------------------------ figure style
INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
BLUE, GRAY = "#257de0", "#8c8c8c"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "figure.facecolor": "white", "axes.facecolor": "white",
    "axes.edgecolor": AXIS, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.9, "axes.axisbelow": True,
    "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
    "xtick.labelsize": 12.5, "ytick.labelsize": 13, "savefig.dpi": 200,
})


def header(fig, title, subtitle, n_title_lines=1):
    H = fig.get_figheight()
    y = 1 - 0.26 / H
    fig.text(0.012, y, title, fontsize=21, fontweight="bold", color=INK, ha="left", va="top", linespacing=1.15)
    y -= (0.37 * n_title_lines + 0.16) / H
    fig.text(0.012, y, subtitle, fontsize=13, color=INK2, ha="left", va="top", linespacing=1.45)


def panel_title(ax, title, sub, size=15.5):
    """Bold title with a grey line under it, placed in points so the spacing never depends on panel height."""
    ax.annotate(title, xy=(0, 1), xycoords="axes fraction", xytext=(0, 27), textcoords="offset points",
                fontsize=size, fontweight="bold", color=INK, ha="left", va="bottom", annotation_clip=False)
    ax.annotate(sub, xy=(0, 1), xycoords="axes fraction", xytext=(0, 7), textcoords="offset points",
                fontsize=12, color=INK2, ha="left", va="bottom", annotation_clip=False)


# ---- topic_share_citywide.png: citywide topic shares ------------------------------------------------------------
def fig_city():
    order = sorted(TOPICS, key=lambda t: -city[t][0])
    fig, ax = plt.subplots(figsize=(12, 5.9))
    fig.subplots_adjust(left=0.13, right=0.97, top=0.755, bottom=0.10)
    header(fig, "Guests mostly talk about the space, the host, and the location",
           "% of reviews that mention each topic, all five boroughs together (2,500 reviews, 500 per borough).\n"
           "Whiskers are 95% confidence intervals. A review can carry up to three topics, so shares add up to more than 100%.")
    y = np.arange(len(order))[::-1]
    for yi, t in zip(y, order):
        m, lo, hi = city[t]
        ax.barh(yi, m * 100, height=0.5, color=BLUE, zorder=2)
        ax.hlines(yi, lo * 100, hi * 100, color=INK, lw=1.8, zorder=3)
        for e in (lo, hi):
            ax.vlines(e * 100, yi - 0.12, yi + 0.12, color=INK, lw=1.8, zorder=3)
        ax.text(hi * 100 + 1.3, yi, pct(m), va="center", ha="left", fontsize=14, color=INK, fontweight="bold")
    ax.set_yticks(y); ax.set_yticklabels(order)
    ax.set_xlim(0, 80)
    ax.xaxis.set_major_locator(FixedLocator([0, 20, 40, 60, 80]))
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0f}%"))
    ax.grid(axis="y", visible=False); ax.tick_params(axis="y", length=0)
    yo = y[order.index("Other")]
    ax.text(25.5, yo, "mostly short, generic praise such as “Great stay”", va="center", fontsize=12, color=INK2)
    fig.savefig(IMG_DIR / "topic_share_citywide.png"); plt.close(fig)


# ---- rating_price_model_by_borough.png: model-based curves by borough -------------------------------------------
def fig_model():
    fig, axes = plt.subplots(2, 5, figsize=(14, 8.6), sharey=True)
    fig.subplots_adjust(left=0.085, right=0.985, top=0.735, bottom=0.165, wspace=0.10, hspace=0.42)
    header(fig, "Higher-rated listings get more positive reviews in every borough;\nprice shows no clear link",
           "Predicted chance that a review is Positive, from a logistic regression on 2,477 reviews (band = 95% CI, clustered by listing).\n"
           f"Do the curves differ by borough?  Rating: p {pfmt(w_r[1])}.  Price: p {pfmt(w_p[1])}  (tests of borough × predictor interactions).",
           n_title_lines=2)
    rate_grid = np.linspace(4.3, 5.0, 80)
    price_grid = np.geomspace(25, 300, 80)
    for j, b in enumerate(BOROUGHS):
        s = rv[rv.bor == b]
        fb = fit_b[b]
        r_med, p_med = s.rating.median(), s.price_pp.median()   # the variable not on the x-axis stays at the borough's own median
        for i, kind in enumerate(["rating", "price"]):
            ax = axes[i, j]
            if kind == "rating":
                g = rate_grid[rate_grid >= max(rate_grid[0], s.rating.quantile(0.03))]
                new = pd.DataFrame({"x": -np.log(RATING_CAP - g), "lp2": np.log2(p_med) - np.log2(PRICE_MED)})
                by, xcol = s.rating, "rating"
            else:
                g = price_grid[(price_grid >= s.price_pp.quantile(0.03)) & (price_grid <= s.price_pp.quantile(0.97))]
                new = pd.DataFrame({"x": -np.log(RATING_CAP - r_med), "lp2": np.log2(g) - np.log2(PRICE_MED)})
                by, xcol = s.price_pp, "price_pp"
            mid, lo, hi = predict_ci(fb, new)
            ref = m_common.predict(new.assign(bor=pd.Categorical([b] * len(g), categories=BOROUGHS)))
            ax.fill_between(g, lo, hi, color=BLUE, alpha=0.14, linewidth=0, zorder=1)
            ax.plot(g, ref, color=INK2, lw=1.7, zorder=2)
            ax.plot(g, mid, color=BLUE, lw=2.4, zorder=3)
            fifth = pd.qcut(by.rank(method="first"), 5, labels=False)      # observed share in each fifth of the borough's reviews
            ob = s.groupby(fifth).agg(x=(xcol, "mean"), y=("pos", "mean"))
            ax.scatter(ob.x, ob.y, s=52, facecolor="white", edgecolor=GRAY, linewidth=1.6, zorder=4)
            ax.set_ylim(0.5, 1.02)
            ax.yaxis.set_major_locator(FixedLocator([0.5, 0.6, 0.7, 0.8, 0.9, 1.0]))
            ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v*100:.0f}%"))
            ax.grid(axis="x", visible=False)
            ax.tick_params(axis="y", length=0, labelsize=12, labelleft=(j == 0))
            if kind == "rating":
                ax.set_xlim(4.3, 5.02); ax.xaxis.set_major_locator(FixedLocator([4.4, 4.6, 4.8, 5.0]))
                ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.1f}"))
            else:
                ax.set_xscale("log", base=2); ax.set_xlim(25, 300)
                ax.xaxis.set_major_locator(FixedLocator([30, 60, 120, 240]))
                ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"${v:.0f}"))
                ax.xaxis.set_minor_locator(FixedLocator([]))
            ax.tick_params(axis="x", labelsize=11.5)
            if i == 0:
                panel_title(ax, b, f"{len(s)} reviews", size=15)
    axes[0, 2].set_xlabel("Listing rating (out of 5)", fontsize=12.5)
    axes[1, 2].set_xlabel("Price per person per night (log scale)", fontsize=12.5)
    axes[0, 0].set_ylabel("Chance of a\nPositive review", fontsize=12.5)
    axes[1, 0].set_ylabel("Chance of a\nPositive review", fontsize=12.5)
    handles = [Line2D([], [], color=BLUE, lw=2.4, label="Borough's own fit"),
               Line2D([], [], color=INK2, lw=1.7, label="Citywide slope, shifted to the borough's level"),
               Line2D([], [], marker="o", color="none", markerfacecolor="white", markeredgecolor=GRAY,
                      markeredgewidth=1.6, markersize=8, label="Observed, in fifths of the borough's reviews")]
    fig.legend(handles=handles, loc="lower center", ncol=3, frameon=False, fontsize=12.5, labelcolor=INK,
               bbox_to_anchor=(0.5, 0.0))
    fig.text(0.5, 0.066, "Top row: price held at the borough's median. Bottom row: rating held at the borough's median.",
             fontsize=11.5, color=INK2, ha="center")
    fig.savefig(IMG_DIR / "rating_price_model_by_borough.png"); plt.close(fig)


fig_city()
fig_model()
print("Saved 2 figures to", IMG_DIR)
