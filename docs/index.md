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

TF-IDF on listing descriptions and reviews, by borough, and by quarter.

## Preliminary Results

Top TF-IDF words in listing descriptions by borough:

| Borough | Top words (score) |
|---|---|
| Manhattan | building (0.024), location (0.013), elevator (0.013), doorman (0.012), heart (0.012) |
| Brooklyn | train (0.013), bars (0.009), backyard (0.008), stop (0.008), cafes (0.008) |
| Queens | airport (0.043), minutes (0.032), mins (0.019), parking (0.016), bus (0.015) |
| Bronx | yankee (0.043), stadium (0.037), zoo (0.028), botanical (0.018), montefiore (0.014) |
| Staten Island | ferry (0.100), bus (0.040), free (0.036), parking (0.030), medical (0.022) |

Top TF-IDF words in reviews by borough:

| Borough | Top words (score) |
|---|---|
| Manhattan | location (0.043), staff (0.025), small (0.008), perfect (0.006), building (0.006) |
| Brooklyn | home (0.011), neighborhood (0.011), lovely (0.010), comfortable (0.008), hosts (0.008) |
| Queens | airport (0.014), nice (0.013), clean (0.012), home (0.007), quiet (0.006) |
| Bronx | nice (0.012), stadium (0.009), yankee (0.008), good (0.007), parking (0.006) |
| Staten Island | ferry (0.047), home (0.017), wonderful (0.011), quiet (0.011), thank (0.011) |

Top TF-IDF words in reviews by quarter:

| Quarter | Top words (score) |
|---|---|
| Q4 2025 | subway (0.005), cozy (0.005), station (0.003), safe (0.002), warm (0.002), christmas (0.002), close (0.002), home (0.002), felt (0.002), restaurants (0.002) |
| Q1 2026 | staff (0.003), cozy (0.003), good (0.003), cold (0.003), warm (0.002), winter (0.002), price (0.002), location (0.002), snow (0.002), definitely (0.002) |
| Q2 2026 | neighborhood (0.002), quiet (0.002), location (0.001), beautiful (0.001), easy (0.001), value (0.001), lovely (0.001), access (0.001), train (0.001), subway (0.001) |
| Q3 2026 | staff (0.003), wonderful (0.002), air (0.002), clean (0.002), definitely (0.002), conditioning (0.002), nice (0.002), home (0.002), good (0.001), parking (0.001) |

Score = how much more the word is used in that group than everywhere else.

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
- Non-English reviews were removed with a simple word check, so a few may be missed.
- About 90% of reviews are Positive, so there is little variation in sentiment.
- 998 of 1,387 listings have only one sampled review, so their net sentiment is just 1, 0, or −1.
- Staten Island and the Bronx have fewer listings, so their correlations are less certain.

## Next Steps

- Compare TF-IDF words with price.

## Repository

Code: `src/tfidf_analysis.py`, `src/borough_differences.py`
