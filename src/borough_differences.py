"""Borough differences in how review sentiment relates to price and rating.

Run from the repo root: python src/borough_differences.py
Writes outputs/borough_correlations.csv and outputs/borough_sentiment_shares.csv.
"""
import numpy as np
import pandas as pd
from scipy.stats import chi2, chi2_contingency, spearmanr

BOROUGHS = ["Manhattan", "Brooklyn", "Queens", "Bronx", "Staten Island"]
N_BOOT = 2000
SEED = 42

# 2,500 classified reviews (500 per borough), plus guest capacity from the listings file
df = pd.read_csv("outputs/sample_2500_classified.csv", dtype={"review_id": str})
cap = pd.read_csv("data/processed/listings_combined_cleaned.csv", usecols=["id", "accommodates"])
df = df.merge(cap, left_on="listing_id", right_on="id")

# Checks
assert df["review_id"].is_unique, "Duplicate reviews"
assert len(df) == 2500, "Expected 2,500 reviews (some listings missing from the listings file?)"
assert df["llm_sentiment"].isin(["Positive", "Negative", "Mixed", "Unclear"]).all(), "Unexpected sentiment label"

df = df.rename(columns={"neighbourhood_group_cleansed": "borough",
                        "ave_price_quote_price_per_night": "price",
                        "review_scores_rating": "rating"})
df["price"] = df["price"] / df["accommodates"]  # price per person per night

# Sentiment shares by borough (all 2,500 reviews)
shares = pd.crosstab(df["borough"], df["llm_sentiment"], normalize="index")
shares = shares.reindex(index=BOROUGHS, columns=["Positive", "Mixed", "Negative", "Unclear"])

# Is the share of non-Positive reviews different across boroughs?
counts = pd.crosstab(df["borough"], df["llm_sentiment"] == "Positive")
chi_stat, chi_p, _, _ = chi2_contingency(counts)

# Net sentiment per listing: +1 Positive, 0 Mixed, -1 Negative; Unclear dropped (same as RQ2)
scored = df[df["llm_sentiment"] != "Unclear"].copy()
scored["net"] = scored["llm_sentiment"].map({"Positive": 1, "Mixed": 0, "Negative": -1})
listings = scored.groupby(["listing_id", "borough", "price", "rating"])["net"].mean().reset_index()

# Spearman correlation per borough, with bootstrap 95% CI (resampling listings)
rng = np.random.default_rng(SEED)
rows = []
for b in BOROUGHS:
    sub = listings[listings["borough"] == b]
    for var in ["price", "rating"]:
        rho, p = spearmanr(sub["net"], sub[var])
        boot = []
        for _ in range(N_BOOT):
            s = sub.sample(len(sub), replace=True, random_state=rng.integers(1e9))
            boot.append(spearmanr(s["net"], s[var])[0])
        lo, hi = np.nanpercentile(boot, [2.5, 97.5])
        rows.append({"borough": b, "variable": var, "n_listings": len(sub),
                     "rho": rho, "ci_low": lo, "ci_high": hi, "p": p})
corr = pd.DataFrame(rows)

# Holm adjustment for the 10 correlations
order = corr["p"].sort_values().index
adj = (corr.loc[order, "p"] * np.arange(len(corr), 0, -1)).cummax().clip(upper=1)
corr["p_holm"] = adj.reindex(corr.index)

# Do the correlations differ across boroughs? (Fisher z test of equal correlations)
het = {}
for var in ["price", "rating"]:
    c = corr[corr["variable"] == var]
    z = np.arctanh(c["rho"])
    w = c["n_listings"] - 3
    q = (w * (z - np.average(z, weights=w)) ** 2).sum()
    het[var] = chi2.sf(q, df=len(c) - 1)

# Results
pd.set_option("display.width", 120)
print(corr.round(3).to_string(index=False))
print("\nSentiment shares by borough")
print(shares.round(3))
print(f"\nNon-Positive share differs by borough: chi2 = {chi_stat:.1f}, p = {chi_p:.2g}")
print(f"Correlations differ by borough: price p = {het['price']:.2f}, rating p = {het['rating']:.2f}")

corr.round(4).to_csv("outputs/borough_correlations.csv", index=False)
shares.round(4).to_csv("outputs/borough_sentiment_shares.csv")
