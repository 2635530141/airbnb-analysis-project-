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
shares = pd.crosstab(df["borough"], df["llm_sentiment"], normalize="index")
print(shares.round(3))

# Faceted scatter plots
sns.lmplot(data=listings, x="price", y="net", col="borough", ci=None)
plt.savefig("outputs/borough_price_scatter.png")
sns.lmplot(data=listings, x="rating", y="net", col="borough", ci=None)
plt.savefig("outputs/borough_rating_scatter.png")

# Grouped bar chart
shares.plot(kind="bar", rot=0, ylabel="Share of reviews")
plt.savefig("outputs/borough_sentiment_bars.png")
