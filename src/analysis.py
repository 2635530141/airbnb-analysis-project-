"""
Fills the gaps in the RQ1 / RQ2 analysis on docs/index.md.

What it adds
  RQ1  citywide topic shares; tests of whether topic shares differ by borough;
       whether the "#1 topic" in each borough is a real lead or a tie.
  RQ2  confidence intervals + a formal test of whether the borough correlations
       differ; a review-level model that puts price and rating in one model.

Run     python src/analysis.py   (from the repository root)
Reads   outputs/sample_2500_classified.csv, data/processed/listings_combined_cleaned.csv
Writes  docs/img/topic_share_citywide.png, docs/img/rating_price_model_by_borough.png,
        outputs/rq_gap_results.csv (numbers behind the figures)
Prints  the numbers quoted in the new sections of docs/index.md

Needs   pandas, numpy, scipy, statsmodels, matplotlib   (all in requirements.txt)
"""
import argparse
import warnings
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
from scipy import stats
from scipy.special import expit
from scipy.stats import rankdata
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.proportion import proportion_confint

warnings.filterwarnings("ignore")

# ------------------------------------------------------------------ paths
# Project folder = the one that holds outputs/, whether this file sits in the project root or in src/
HERE = Path(__file__).resolve().parent
DEFAULT_ROOT = HERE if (HERE / "outputs").is_dir() else HERE.parent
ap = argparse.ArgumentParser()
ap.add_argument("--root", type=Path, default=DEFAULT_ROOT, help="project folder")
ap.add_argument("--img-dir", type=Path, help="where the PNGs go (default: <root>/docs/img)")
ap.add_argument("--data-dir", type=Path, help="where the results CSV goes (default: <root>/outputs)")
args = ap.parse_args()
ROOT = args.root
IMG_DIR = args.img_dir or ROOT / "docs" / "img"
OUT_DIR = args.data_dir or ROOT / "outputs"
IMG_DIR.mkdir(parents=True, exist_ok=True)
OUT_DIR.mkdir(parents=True, exist_ok=True)

TOPICS = ["Amenities", "Host", "Location", "Cleanliness", "Other", "Check-in", "Price"]  # same order as the heatmap on the page
BOROUGHS = ["Manhattan", "Brooklyn", "Queens", "Bronx", "Staten Island"]
SEED = 42
N_BOOT = 5000
RATING_CAP = 5.05   # rating curve: x = -log(5.05 - rating); ratings bunch near 5, so the curve must bend there
rng = np.random.default_rng(SEED)
rows = []           # table behind the figures -> outputs/rq_gap_results.csv


def add(figure, panel, group, est, lo=np.nan, hi=np.nan, n=np.nan):
    rows.append(dict(figure=figure, panel=panel, group=group, estimate=est, ci_low=lo, ci_high=hi, n=n))


# ------------------------------------------------------------------ data
reviews = pd.read_csv(ROOT / "outputs/sample_2500_classified.csv", dtype={"review_id": str, "listing_id": str})
listings = pd.read_csv(ROOT / "data/processed/listings_combined_cleaned.csv",
                       usecols=["id", "accommodates", "room_type"], dtype={"id": str})
df = reviews.merge(listings, left_on="listing_id", right_on="id")
assert len(df) == 2500 and df["review_id"].is_unique, "expected 2,500 unique reviews"
assert df["llm_sentiment"].isin(["Positive", "Negative", "Mixed", "Unclear"]).all()
df = df.rename(columns={"neighbourhood_group_cleansed": "borough", "review_scores_rating": "rating"})
df["price_pp"] = df["ave_price_quote_price_per_night"] / df["accommodates"]   # price per person per night
df["words"] = df["comments"].str.split().str.len()
for t in TOPICS:
    df[t] = df["llm_topic"].apply(lambda s, t=t: t in [x.strip() for x in s.split(";")]).astype(int)
df["sent"] = df["llm_sentiment"].map({"Positive": 1, "Negative": -1}).fillna(0)   # same coding as the page
df["not_pos"] = (df["llm_sentiment"] != "Positive").astype(int)

# one row per listing (as in borough_differences.py): net sentiment = mean of +1 / 0 / -1
lst = (df.groupby(["listing_id", "borough", "price_pp", "rating"])
         .agg(net=("sent", "mean"), n=("sent", "size")).reset_index())


def pct(x, d=0):
    return f"{x * 100:.{d}f}%"


def pfmt(p):
    """'< 0.001', '= 0.015', '= 0.07' style p-values."""
    return "< 0.001" if p < 0.001 else f"= {p:.3f}" if p < 0.05 else f"= {p:.2f}"


# =================================================================== RQ1
print("=" * 70, "\nRQ1  topics\n" + "=" * 70)
city = {}
for t in TOPICS:
    lo, hi = proportion_confint(df[t].sum(), len(df), method="wilson")
    city[t] = (df[t].mean(), lo, hi)
    print(f"citywide {t:12s} {pct(df[t].mean(), 1)}  [{lo*100:.1f}, {hi*100:.1f}]")
print("mean topics per review:", round(df[TOPICS].sum(axis=1).mean(), 2),
      "| share of reviews at the 3-topic cap:", pct((df[TOPICS].sum(axis=1) == 3).mean(), 1),
      "| sum of citywide shares:", pct(sum(v[0] for v in city.values())))

oo = df[df["llm_topic"] == "Other"]
print(f"'Other' is the ONLY topic in {len(oo)} reviews ({pct(len(oo)/len(df),1)}); "
      f"{pct((oo.words <= 10).mean())} of them have <=10 words; median words {oo.words.median():.0f} vs "
      f"{df[df.llm_topic != 'Other'].words.median():.0f} for other reviews")

share = {}   # (borough, topic) -> (share, lo, hi)
for b in BOROUGHS:
    s = df[df.borough == b]
    for t in TOPICS:
        lo, hi = proportion_confint(s[t].sum(), len(s), method="wilson")
        share[(b, t)] = (s[t].mean(), lo, hi)

# does each topic differ across the five boroughs?  chi-square, Holm over 7 topics
chi = []
for t in TOPICS:
    c2, p, _, _ = stats.chi2_contingency(pd.crosstab(df.borough, df[t]), correction=False)
    chi.append((t, c2, p))
chi = pd.DataFrame(chi, columns=["topic", "chi2", "p"])
chi["p_holm"] = multipletests(chi.p, method="holm")[1]
chi["V"] = np.sqrt(chi.chi2 / len(df))
print("\nchi-square across boroughs (Holm over 7 topics):\n", chi.round(4).to_string(index=False))

nm = df[df.borough != "Manhattan"]
chi_nm = []
for t in TOPICS:
    c2, p, _, _ = stats.chi2_contingency(pd.crosstab(nm.borough, nm[t]), correction=False)
    chi_nm.append((t, p))
chi_nm = pd.DataFrame(chi_nm, columns=["topic", "p"])
chi_nm["p_holm"] = multipletests(chi_nm.p, method="holm")[1]
print("\namong the 4 NON-Manhattan boroughs only:\n", chi_nm.round(4).to_string(index=False))

print("\nManhattan vs the other four boroughs combined:")
for t in TOPICS:
    a, o = df[df.borough == "Manhattan"][t], df[df.borough != "Manhattan"][t]
    se = np.sqrt(a.mean() * (1 - a.mean()) / len(a) + o.mean() * (1 - o.mean()) / len(o))
    p = stats.fisher_exact([[a.sum(), len(a) - a.sum()], [o.sum(), len(o) - o.sum()]])[1]
    print(f"  {t:12s} {pct(a.mean(),1)} vs {pct(o.mean(),1)}  diff {100*(a.mean()-o.mean()):+.1f} pp "
          f"[{100*(a.mean()-o.mean()-1.96*se):+.1f}, {100*(a.mean()-o.mean()+1.96*se):+.1f}]  p={p:.4f}")

print("\nBrooklyn vs the other three non-Manhattan boroughs:")
for t in ["Amenities", "Location"]:
    a = df[df.borough == "Brooklyn"][t]
    o = df[~df.borough.isin(["Brooklyn", "Manhattan"])][t]
    p = stats.fisher_exact([[a.sum(), len(a) - a.sum()], [o.sum(), len(o) - o.sum()]])[1]
    print(f"  {t:10s} {pct(a.mean(),1)} vs {pct(o.mean(),1)}  p={p:.4f}")

print("\nIs the #1 topic a real lead?  (exact paired test on the same reviews)")
tie_p = {}
for b in BOROUGHS:
    s = df[df.borough == b]
    order = s[TOPICS].mean().sort_values(ascending=False).index.tolist()
    x, y, z = order[:3]
    for lab, (u, v) in {"1st vs 2nd": (x, y), "2nd vs 3rd": (y, z)}.items():
        n10 = ((s[u] == 1) & (s[v] == 0)).sum()
        n01 = ((s[u] == 0) & (s[v] == 1)).sum()
        p = stats.binomtest(n10, n10 + n01, 0.5).pvalue
        tie_p[(b, lab)] = p
        print(f"  {b:14s} {lab}: {u} {pct(s[u].mean(),1)} vs {v} {pct(s[v].mean(),1)}  p={p:.3f}")

long_ = df[df.words >= 10]
print(f"\nrobustness: reviews with >=10 words (n={len(long_)})")
for t in TOPICS:
    p = stats.chi2_contingency(pd.crosstab(long_.borough, long_[t]), correction=False)[1]
    print(f"  {t:12s} chi-square p={p:.4f}")

# =================================================================== RQ2
print("\n" + "=" * 70, "\nRQ2  sentiment vs price and rating\n" + "=" * 70)


def boot_rho(x, y, nb=N_BOOT):
    """Bootstrap Spearman rho: resample listings with replacement."""
    n = len(x)
    idx = rng.integers(0, n, (nb, n))
    rx, ry = rankdata(x[idx], axis=1), rankdata(y[idx], axis=1)
    rx -= rx.mean(1, keepdims=True)
    ry -= ry.mean(1, keepdims=True)
    with np.errstate(invalid="ignore", divide="ignore"):
        r = (rx * ry).sum(1) / np.sqrt((rx ** 2).sum(1) * (ry ** 2).sum(1))
    return r[np.isfinite(r)]


rho = {}
for g in BOROUGHS + ["All boroughs"]:
    s = lst if g == "All boroughs" else lst[lst.borough == g]
    for var, key in [("price_pp", "price"), ("rating", "rating")]:
        r, p = stats.spearmanr(s.net, s[var])
        bs = boot_rho(s.net.values, s[var].values)
        lo, hi = np.percentile(bs, [2.5, 97.5])
        z = np.arctanh(np.clip(bs, -0.9999, 0.9999))
        rho[(g, key)] = dict(rho=r, p=p, lo=lo, hi=hi, se_z=z.std(ddof=1), z=np.arctanh(r), n=len(s))
tab = pd.DataFrame(rho).T
p10 = [rho[(b, k)]["p"] for b in BOROUGHS for k in ("price", "rating")]
holm = dict(zip([(b, k) for b in BOROUGHS for k in ("price", "rating")], multipletests(p10, method="holm")[1]))
for (g, k), v in rho.items():
    extra = f"  Holm p={holm[(g, k)]:.4f}" if (g, k) in holm else ""
    print(f"rho {g:14s} {k:7s} n={v['n']:4d}  {v['rho']:+.2f}  [{v['lo']:+.2f}, {v['hi']:+.2f}]  p={v['p']:.4f}{extra}")

het = {}
for k in ("price", "rating"):
    s = pd.DataFrame([rho[(b, k)] for b in BOROUGHS])
    w = 1 / s.se_z ** 2
    zbar = (w * s.z).sum() / w.sum()
    Q = (w * (s.z - zbar) ** 2).sum()
    het[k] = stats.chi2.sf(Q, len(BOROUGHS) - 1)
    print(f"do the 5 borough correlations differ? {k}: Q(4)={Q:.2f}, p={het[k]:.3f}")

# sentiment mix
ct = pd.crosstab(df.borough, df.llm_sentiment).reindex(BOROUGHS)[["Positive", "Mixed", "Negative", "Unclear"]]
mix = ct.div(ct.sum(1), axis=0)
chi_mix = stats.chi2_contingency(ct)
chi_np = stats.chi2_contingency(pd.crosstab(df.borough, df.not_pos), correction=False)
print(f"\nsentiment mix by borough: 4-way chi2({chi_mix[2]})={chi_mix[0]:.1f}, p={chi_mix[1]:.4f}; "
      f"positive vs not: chi2(4)={chi_np[0]:.1f}, p={chi_np[1]:.2g}")
print((mix * 100).round(1))
notpos = {}
for b in BOROUGHS + ["All boroughs"]:
    s = df if b == "All boroughs" else df[df.borough == b]
    lo, hi = proportion_confint(s.not_pos.sum(), len(s), method="wilson")
    notpos[b] = (s.not_pos.mean(), lo, hi)
    print(f"  not positive {b:14s} {pct(s.not_pos.mean(),1)} [{lo*100:.1f}, {hi*100:.1f}]")
mb = df.borough.isin(["Manhattan", "Bronx"])
p_mb = stats.fisher_exact([[df[mb].not_pos.sum(), (1 - df[mb].not_pos).sum()],
                           [df[~mb].not_pos.sum(), (1 - df[~mb].not_pos).sum()]])[1]
print(f"  Manhattan+Bronx {pct(df[mb].not_pos.mean(),1)} vs other three {pct(df[~mb].not_pos.mean(),1)}  p={p_mb:.1e}")

# ---- review-level logistic regression: Positive vs Mixed/Negative (Unclear dropped), listing-clustered SEs
rv = df[df.llm_sentiment != "Unclear"].copy()
rv["pos"] = (rv.llm_sentiment == "Positive").astype(int)
rv["x"] = -np.log(RATING_CAP - rv.rating)                       # curved rating term
rv["r10"] = (rv.rating - rv.rating.median()) * 10               # straight-line version (robustness)
PRICE_MED = rv.price_pp.median()
rv["lp2"] = np.log2(rv.price_pp) - np.log2(PRICE_MED)           # 0 = median price; +1 = price doubled
RATING_MED = rv.rating.median()
rv["bor"] = pd.Categorical(rv.borough, categories=BOROUGHS)
rv["g"] = pd.factorize(rv.listing_id)[0]
print(f"\nreview-level model: {len(rv)} reviews, {rv.g.nunique()} listings; median rating {RATING_MED}, median price pp ${PRICE_MED:.0f}")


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


m_common = logit("pos ~ x + lp2 + C(bor)")
ci = m_common.conf_int()
print(f"common-slope model: rating p={m_common.pvalues['x']:.1e}; price OR per doubling = "
      f"{np.exp(m_common.params['lp2']):.2f} [{np.exp(ci.loc['lp2'][0]):.2f}, {np.exp(ci.loc['lp2'][1]):.2f}] "
      f"p={m_common.pvalues['lp2']:.2f}")
w_r = wald_interaction("pos ~ x*C(bor) + lp2", "x")
w_p = wald_interaction("pos ~ x + lp2*C(bor)", "lp2")
w_b = wald_interaction("pos ~ x*C(bor) + lp2*C(bor)", ":")
print(f"borough x rating interaction: chi2({w_r[2]})={w_r[0]:.2f} p={w_r[1]:.2f} | "
      f"borough x price: chi2({w_p[2]})={w_p[0]:.2f} p={w_p[1]:.2f} | both: chi2({w_b[2]})={w_b[0]:.2f} p={w_b[1]:.2f}")


def avg_pred(rating=None, price=None):
    """Chance of a Positive review, equal weight on the five boroughs, other variable at its median."""
    X = pd.DataFrame({"x": -np.log(RATING_CAP - (RATING_MED if rating is None else rating)),
                      "lp2": 0.0 if price is None else np.log2(price) - np.log2(PRICE_MED),
                      "bor": pd.Categorical(BOROUGHS, categories=BOROUGHS)})
    return m_common.predict(X).mean()


print("predicted chance of a Positive review (price at median):",
      {r_: pct(avg_pred(rating=r_), 1) for r_ in (4.3, 4.5, 4.7, 4.85, 4.95, 5.0)})
print("predicted chance of a Positive review (rating at median):",
      {p_: pct(avg_pred(price=p_), 1) for p_ in (30, 60, 120, 250)})

# borough-by-borough fits (these are the blue lines in the last figure)
fit_b = {b: logit("pos ~ x + lp2", rv[rv.bor == b]) for b in BOROUGHS}
for b in BOROUGHS:
    f = fit_b[b]
    cb = f.conf_int()
    print(f"  {b:14s} n={int(f.nobs)} | rating coef {f.params['x']:.2f} (p={f.pvalues['x']:.4f}) | "
          f"price OR/doubling {np.exp(f.params['lp2']):.2f} [{np.exp(cb.loc['lp2'][0]):.2f}, {np.exp(cb.loc['lp2'][1]):.2f}] p={f.pvalues['lp2']:.2f}")

p_price_b = [fit_b[b].pvalues["lp2"] for b in BOROUGHS]
print("review-level price slopes by borough, Holm-adjusted p:",
      dict(zip(BOROUGHS, [round(float(p), 2) for p in multipletests(p_price_b, method="holm")[1]])))

# robustness
rob = {}
m_lin = logit("pos ~ r10 + lp2 + C(bor)")
rob["straight line"] = (m_lin.pvalues["r10"], np.exp(m_lin.params["lp2"]), m_lin.pvalues["lp2"])
alt = df.copy()
alt["pos"] = (alt.llm_sentiment == "Positive").astype(int)
alt["x"] = -np.log(RATING_CAP - alt.rating)
alt["lp2"] = np.log2(alt.price_pp) - np.log2(PRICE_MED)
alt["bor"] = pd.Categorical(alt.borough, categories=BOROUGHS)
alt["g"] = pd.factorize(alt.listing_id)[0]
m_alt = logit("pos ~ x + lp2 + C(bor)", alt)
rob["Unclear counted as not positive"] = (m_alt.pvalues["x"], np.exp(m_alt.params["lp2"]), m_alt.pvalues["lp2"])
m_room = logit("pos ~ x + lp2 + C(bor) + C(room_type)")
rob["+ room type"] = (m_room.pvalues["x"], np.exp(m_room.params["lp2"]), m_room.pvalues["lp2"])
for k, (pr, orp, pp_) in rob.items():
    print(f"  robustness [{k}]: rating p={pr:.1e}; price OR/doubling={orp:.2f}, p={pp_:.2f}")
w_lin_r = wald_interaction("pos ~ r10*C(bor) + lp2", "r10")
w_lin_p = wald_interaction("pos ~ r10 + lp2*C(bor)", "lp2")
print(f"  straight-line version: borough x rating p={w_lin_r[1]:.2f}, borough x price p={w_lin_p[1]:.2f}")
raw_price = df.groupby(["listing_id", "ave_price_quote_price_per_night", "rating"]).sent.mean().reset_index()
print("  listing-level rho, raw nightly price vs net sentiment:",
      round(stats.spearmanr(raw_price.sent, raw_price.ave_price_quote_price_per_night)[0], 3))
print("  listing-level rho, price per person vs rating:", round(stats.spearmanr(lst.price_pp, lst.rating)[0], 2))
print("  listings with only one sampled review:", int((lst.n == 1).sum()), "of", len(lst))
for var_, lab_ in [("rating", "rating"), ("price_pp", "price per person")]:   # the numbers under the deciles figure
    r_, p_ = stats.spearmanr(rv.sent, rv[var_])
    print(f"  review-level pooled rho on the {len(rv)} reviews with a clear sentiment label: {lab_} {r_:.2f} (p = {p_:.2g})")

# =================================================================== figures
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


def pct_axis(ax, ticks, axis="x"):
    fmt = FuncFormatter(lambda v, _: f"{v:.0f}%")
    if axis == "x":
        ax.xaxis.set_major_locator(FixedLocator(ticks)); ax.xaxis.set_major_formatter(fmt)
    else:
        ax.yaxis.set_major_locator(FixedLocator(ticks)); ax.yaxis.set_major_formatter(fmt)


def panel_title(ax, title, sub, size=15.5):
    """Bold title with a grey line under it, placed in points so the spacing never depends on panel height."""
    ax.annotate(title, xy=(0, 1), xycoords="axes fraction", xytext=(0, 27), textcoords="offset points",
                fontsize=size, fontweight="bold", color=INK, ha="left", va="bottom", annotation_clip=False)
    ax.annotate(sub, xy=(0, 1), xycoords="axes fraction", xytext=(0, 7), textcoords="offset points",
                fontsize=12, color=INK2, ha="left", va="bottom", annotation_clip=False)


# ---- Figure A (topic_share_citywide.png): citywide topic shares -------------------------------------------------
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
        add("A", "citywide", t, m * 100, lo * 100, hi * 100, len(df))
    ax.set_yticks(y); ax.set_yticklabels(order)
    ax.set_xlim(0, 80); pct_axis(ax, [0, 20, 40, 60, 80])
    ax.grid(axis="y", visible=False); ax.tick_params(axis="y", length=0)
    yo = y[order.index("Other")]
    ax.text(25.5, yo, "mostly short, generic praise such as “Great stay”", va="center", fontsize=12, color=INK2)
    fig.savefig(IMG_DIR / "topic_share_citywide.png"); plt.close(fig)


# ---- Figure D (rating_price_model_by_borough.png): model-based curves by borough ----------------------------------------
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
            for xv, mv, lv, hv in zip(g[[0, -1]], mid[[0, -1]], lo[[0, -1]], hi[[0, -1]]):
                add("D", f"{kind} curve", f"{b} @ {xv:.2f}", mv * 100, lv * 100, hv * 100, len(s))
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
pd.DataFrame(rows).to_csv(OUT_DIR / "rq_gap_results.csv", index=False)
print("\nSaved 2 figures to", IMG_DIR, "and", OUT_DIR / "rq_gap_results.csv")