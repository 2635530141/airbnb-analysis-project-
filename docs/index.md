# What Airbnb Guests Talk About Across New York City

## Research Questions

1. What topics do guests discuss in Airbnb reviews, and how do they differ across New York City's five boroughs?
2. How is the sentiment of reviews related to a listing's price and rating, and does this relationship differ by borough?

## Why It Matters

Guests rely on reviews to decide where to stay, and hosts rely on them for future bookings. Star ratings are almost all near 5, so they say little about what guests actually value. Review text can show what matters to guests in different parts of the city, such as location in Manhattan versus the space itself in the outer boroughs. It also lets us test a common assumption: that paying more leads to a better experience.

## Team

- Justin Kaye, Stephen Wu, David He, Deanne Balsbaugh, Anne Kim

## Data

- Inside Airbnb, New York City
- Listings: Dec 2025, Mar 2026, Jun 2026, Sep 2026
- Reviews: Oct 2025 to Sep 2026

## Methods

Reviews were classified by topic and sentiment with an LLM (Gemini), checked against 250 hand-labeled reviews.

## Review Topics by Borough (RQ1)

Each review was tagged with up to three of seven topics. Amenities, Host, and Location are the most common topics in every borough, but their order differs.

![Percentage of reviews mentioning each topic, by borough](img/topic_proportion_heatmap.png)

Manhattan reviews focus on Location and mention the host much less than other boroughs. In the outer boroughs, Amenities and Host lead.

![Top three topics in each borough](img/top3_topics_map.png)

## Sentiment, Price, and Rating (RQ2)

We split the reviews into ten equal-sized groups (deciles) by the listing's price per person and by its rating, then took the average net sentiment in each group. Error bars show 95% confidence intervals.

![Net sentiment across price and rating deciles](img/sentiment_correlation_deciles.png)

Sentiment rises steadily with rating but stays flat across price. The lowest-rated listings have clearly less positive reviews.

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

## Repository

<https://github.com/2635530141/airbnb-analysis-project->
