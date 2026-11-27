import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt

# Test data for now; swap in the full labeled file later
reviews = pd.read_csv("outputs/validation_250_reviews.csv", dtype={"review_id": str})
labels = pd.read_csv("outputs/validation_250_ai.csv", dtype={"review_id": str})
df = reviews.merge(labels, on="review_id")
df = df.rename(columns={"neighbourhood_group_cleansed": "borough",
                        "ave_price_quote_price_per_night": "price",
                        "review_scores_rating": "rating"})

# Net sentiment per listing: +1 positive, -1 negative, 0 otherwise, averaged
df["net"] = df["llm_sentiment"].map({"Positive": 1, "Negative": -1}).fillna(0)
listings = df.groupby(["listing_id", "borough", "price", "rating"])["net"].mean().reset_index()

# Correlations by borough
corr = listings.groupby("borough")[["net", "price", "rating"]].corr()["net"].unstack()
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
