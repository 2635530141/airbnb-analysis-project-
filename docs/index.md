# How Airbnb Prices Vary by Neighbourhood in New York City

## Research Question

How do Airbnb prices vary by neighbourhood in New York City and over time?

## Team

- Justin Kaye, Stephen Wu, David He, Deanne Balsbaugh, Anne Kim

## Data

- Inside Airbnb, New York City
- Listings: Dec 2025, Mar 2026, Jun 2026, Sep 2026
- Reviews: Oct 2025 to Sep 2026

## Methods

Reviews were classified by topic and sentiment with an LLM (Gemini), checked against 250 hand-labeled reviews.

## Borough Differences

Do the links between review sentiment, price, and rating differ by borough? We used 2,500 reviews classified by an LLM (500 per borough). Each listing's net sentiment is (positive reviews − negative reviews) / number of reviews, from −1 to 1. Price is per person per night (price / number of guests the listing accommodates).

| Borough | Listings | ρ with price per person | ρ with rating | Positive | Mixed | Negative |
|---|---|---|---|---|---|---|
| Manhattan | 375 | 0.01 | 0.32 | 86% | 10% | 2% |
| Brooklyn | 407 | 0.07 | 0.31 | 92% | 5% | 2% |
| Queens | 349 | 0.00 | 0.17 | 91% | 6% | 2% |
| Bronx | 164 | −0.10 | 0.28 | 86% | 9% | 4% |
| Staten Island | 92 | −0.26 | 0.36 | 94% | 3% | 2% |

ρ = Spearman correlation with net sentiment. Percentages are shares of reviews.

![Net sentiment vs. price per person by borough](img/borough_price_scatter.png)

![Net sentiment vs. rating by borough](img/borough_rating_scatter.png)

![Sentiment shares by borough](img/borough_sentiment_bars.png)

- Price per person is not related to sentiment in most boroughs. Staten Island is the exception: cheaper listings there get slightly more positive reviews (ρ = −0.26, p = 0.01), but it has only 92 listings.
- Rating is related to sentiment in every borough (all p < 0.01), most in Staten Island and least in Queens.
- The pattern is similar across boroughs. Manhattan and the Bronx have more Mixed reviews; Staten Island has the most Positive.

## Summary of Findings

**RQ1: What do reviews talk about in each borough?** Amenities, Host, and Location are the top three topics in every borough. Price and Check-in are rarely mentioned anywhere. The main differences:

- Manhattan is the outlier. Location is its top topic (64%), Host is mentioned much less than elsewhere (41% vs. 57–63%), and Price is mentioned about twice as often (11% vs. 5–7%).
- Brooklyn reviews mention Amenities the most (69%).
- The Bronx is the only borough where Host is the top topic (59%).
- Staten Island reviews mention Cleanliness the most (32%).

**RQ2: How does review sentiment relate to price and rating?** Reviews are more positive for listings with higher ratings (ρ = 0.25, p < 0.001), but not for more expensive listings (price per person: ρ = 0.02, p = 0.33).

**Across boroughs:** This holds in every borough. Sentiment is linked to rating everywhere (ρ = 0.17 to 0.36), and not to price per person, except a weak negative link in Staten Island, which has few listings.

Overall, what guests talk about depends on where they stay, but how positive they are tracks the listing's rating, not its price.

## Limitations

- Dec 2025 has no price data.
- About 90% of reviews are Positive, so there is little variation in sentiment.
- 998 of 1,387 listings have only one sampled review, so their net sentiment is just 1, 0, or −1.
- Staten Island and the Bronx have fewer listings, so their correlations are less certain.
- These are correlations, not causes. Ratings and review tone likely both reflect the same guest experiences, so one does not necessarily cause the other.
- Topics and sentiment come from an LLM, so some labels are wrong. We checked it against 250 hand-labeled reviews, but errors remain.

## Reproducibility

Repository: <https://github.com/2635530141/airbnb-analysis-project->

Raw data is not in the repository. To rerun the analysis:

1. Download the New York City `listings.csv.gz` (Mar, Jun, Sep 2026) and `reviews.csv.gz` (Sep 2026) from [Inside Airbnb](https://insideairbnb.com/get-the-data/). Save them in `data/raw/` as `listings_mar.csv`, `listings_jun.csv`, `listings_sep.csv`, and `reviews.csv`.
2. Run `src/merging_data.ipynb` to combine and clean the listings (`data/processed/listings_combined_cleaned.csv`).
3. Run `src/sample_validation_reviews.py` to draw the 250-review validation sample, then `src/validation.py` and `src/validation_compare.py` to compare LLM and hand labels.
4. Add a Gemini API key to a `.env` file (`GEMINI_API_KEY=...`) and run `src/ai_classification.py` to classify the 2,500-review sample (`outputs/sample_2500_classified.csv`).
5. Run `src/analysis.ipynb` for the topic and sentiment figures (`outputs/figures/`).
6. Run `src/borough_differences.py` for the borough comparison.

## References

- Inside Airbnb. (2026). *New York City Airbnb listings and reviews data, March–September 2026* [Data set]. <https://insideairbnb.com/get-the-data/>. Licensed under CC BY 4.0.
- Google. Gemini 3.5 Flash-Lite (`gemini-3.5-flash-lite`), used to classify review topics and sentiment.
- Python libraries: pandas, NumPy, scikit-learn, SciPy, matplotlib, seaborn.
