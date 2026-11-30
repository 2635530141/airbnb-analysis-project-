import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt

# 2,500 classified reviews (500 per borough)
df = pd.read_csv("outputs/sample_2500_classified.csv", dtype={"review_id": str})

# Add how many people each listing accommodates
listings = pd.read_csv("data/processed/listings_combined_cleaned.csv", usecols=["id", "accommodates"])
df = df.merge(listings, left_on="listing_id", right_on="id")

# Checks
assert df["review_id"].is_unique, "Duplicate reviews"
assert len(df) == 2500, "Expected 2,500 reviews"
assert df["llm_sentiment"].isin(["Positive", "Negative", "Mixed", "Unclear"]).all(), "Unexpected sentiment label"
df = df.rename(columns={"neighbourhood_group_cleansed": "borough",
                        "ave_price_quote_price_per_night": "price",
                        "review_scores_rating": "rating"})

# Price per person per night, so bigger listings aren't just "more expensive"
df["price"] = df["price"] / df["accommodates"]

# Net sentiment per listing: +1 positive, -1 negative, 0 otherwise, averaged
df["net"] = df["llm_sentiment"].map({"Positive": 1, "Negative": -1}).fillna(0)
listings = df.groupby(["listing_id", "borough", "price", "rating"])["net"].mean().reset_index()

# Spearman correlations by borough (same as Parts 2-3)
corr = listings.groupby("borough")[["net", "price", "rating"]].corr(method="spearman")["net"].unstack()
print(corr[["price", "rating"]].round(3))

# Sentiment shares by borough
order = ["Manhattan", "Brooklyn", "Queens", "Bronx", "Staten Island"]
shares = pd.crosstab(df["borough"], df["llm_sentiment"], normalize="index")
shares = shares.reindex(index=order, columns=["Positive", "Mixed", "Negative", "Unclear"])
print(shares.round(3))

# Faceted scatter plots
sns.set_theme(style="whitegrid")
labels = {"price": "Price per person per night ($, log scale)", "rating": "Listing rating (out of 5)"}
titles = {"price": "Review sentiment is not related to price per person in most boroughs",
          "rating": "Listings with higher ratings get more positive reviews in every borough"}
for var in ["price", "rating"]:
    g = sns.lmplot(data=listings, x=var, y="net", col="borough", col_order=order, ci=None,
                   fit_reg=(var == "rating"), height=3.5, scatter_kws={"alpha": 0.3, "s": 15})
    if var == "price":
        g.set(xscale="log", xticks=[10, 30, 100, 300], xticklabels=["$10", "$30", "$100", "$300"])
    g.set_axis_labels("", "Net sentiment (-1 to 1)")
    g.figure.supxlabel(labels[var])
    for ax, b in zip(g.axes.flat, order):
        ax.set_title(f"{b} (ρ = {corr.loc[b, var]:.2f})")
    g.figure.suptitle(titles[var], fontweight="bold", x=0.01, ha="left")
    g.figure.tight_layout()
    g.savefig(f"outputs/borough_{var}_scatter.png", dpi=150)

# Grouped bar chart
colors = ["#5b9bd5", "#bfbfbf", "#e8898a", "#f2d16b"]
ax = (shares * 100).plot(kind="bar", rot=0, color=colors, figsize=(9, 5), width=0.8)
ax.set_title("Manhattan and the Bronx have the most Mixed reviews,\nStaten Island the most Positive",
             fontweight="bold", loc="left")
ax.grid(axis="x", visible=False)
ax.set_ylabel("% of reviews (500 per borough)")
ax.set_xlabel("")
ax.legend(title="Sentiment", loc="upper left", bbox_to_anchor=(1, 1))
plt.tight_layout()
plt.savefig("outputs/borough_sentiment_bars.png", dpi=150)
