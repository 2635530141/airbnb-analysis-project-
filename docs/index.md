<img width="251" height="293" alt="image" src="https://github.com/user-attachments/assets/78d3fff4-d2f5-4355-b166-1c55aff41992" />


# What Airbnb Guests Talk About Across New York City

## Research Questions

1. What topics do guests discuss in Airbnb reviews, and how do they differ across New York City's five boroughs?
2. How is the sentiment of reviews related to a listing's price and rating, and does this relationship differ by borough?

## Why It Matters

Guests rely on reviews to decide where to stay, and hosts rely on them for future bookings. Star ratings are almost all near 5, so they say little about what guests actually value. Review text can show what matters to guests in different parts of the city, such as location in Manhattan versus the space itself in the outer boroughs. It also lets us test a common assumption: that paying more leads to a better experience.

## Group Members 

Justin Kaye, Stephen Wu, David He, Deanne Balsbaugh, Minkyung (Anne) Kim

## Data

### Provenance

Our data come from [Inside Airbnb](https://insideairbnb.com/get-the-data/), an independent project that scrapes publicly visible Airbnb listing pages and publishes quarterly snapshots for each city. For New York City, we used three listings snapshots (scraped March 16–17, June 14–23, and September 14–15, 2026) and the reviews file released with the September 2026 snapshot. We also downloaded the December 2025 snapshot but excluded it because it has no price data.

### Coverage

The data cover all five boroughs. After preprocessing, the listings data contain 17,774 listings: Manhattan 7,222, Brooklyn 6,382, Queens 3,187, Bronx 709, and Staten Island 274. We restricted reviews to those written between October 1, 2025 and September 14, 2026. Our analytic sample contains 2,500 of these reviews (500 per borough) from 1,387 listings. A separate validation sample of 250 reviews (50 per borough) was drawn independently for manual labeling; 79 reviews appear in both samples.

### Access

Inside Airbnb data are free to download and released under a Creative Commons Attribution 4.0 license. Only recent snapshots are posted on the download page; older snapshots are available from Inside Airbnb on request. The raw files are not stored in our repository. The processed listings files and the classified review sample are included, and the repository README lists the exact files and names needed to rebuild them.

### Unit of Analysis

The primary unit of analysis is the **review**. Each review is classified by topic and sentiment, and RQ1 (topic prevalence) and the citywide RQ2 analyses (deciles and logistic regression) are computed over reviews, with each review carrying its listing's price and rating. For the borough comparison of correlations, reviews are aggregated to the **listing** level: each listing's net sentiment is the mean of its review scores. Boroughs are the comparison groups throughout.

### Data Preprocessing

1. **Listings.** We combined the three listings snapshots and kept listings that had a verified host, a non-missing nightly price, availability on the platform, recent activity (nonzero estimated occupancy or availability over the next year), and at least one review. Each listing was reduced to one row using its most recent snapshot, with its nightly price averaged across snapshots.
2. **Price per person.** We divided the averaged nightly price by the number of guests the listing accommodates, so that larger units are not treated as more expensive simply because they hold more people.
3. **Reviews.** We kept reviews in the date window above, dropped reviews with missing or empty text, removed duplicate review IDs, and kept only reviews of listings that passed the listing criteria.
4. **Sampling.** We drew a stratified random sample of 500 reviews per borough (random seed 42).
5. **Classification output.** Gemini's responses were constrained to the allowed topic and sentiment labels and checked in code before being saved. For net sentiment, reviews are scored +1 (Positive), 0 (Mixed), or −1 (Negative); Unclear reviews are excluded.

## Ethical Considerations

Privacy and bias are two main ethical considerations in our project. Although the Airbnb data used in this study is publicly available through Inside Airbnb, review text may contain potentially identifiable information, such as host names or specific property locations. Our analysis focuses on aggregate patterns across boroughs rather than evaluating individual hosts, guests, or listings.

Sampling bias is another consideration. We sampled an equal number of reviews from each borough to facilitate balanced comparisons, but this does not reflect the actual distribution of Airbnb reviews or the number of Airbnb listings across New York City. Hence, boroughs with a higher number of reviews may be underrepresented relative to their share of the review population. The sample size was chosen to ensure the feasibility of LLM-based classification, as running the analysis on all available reviews would require considerable processing time and API costs. Moreover, guests who choose to leave reviews may differ from those who do not, potentially introducing selection bias.

The use of an LLM for topic and sentiment classification may also introduce biases in interpreting language, cultural expressions, and ambiguous reviews. We conducted manual validation and prompt refinement to improve classification accuracy, although potential biases and classification errors remain.

## Methods

**Sampling:** We used stratified random sampling to select 500 reviews from each borough (2,500 in total). Equal sampling allows for balanced comparisons across boroughs while keeping API costs and processing time manageable.

**Review Classification:** Using Gemini, each review was assigned up to three of seven topics and one of four sentiment categories (Positive, Negative, Mixed, and Unclear). Classification was based solely on the review text, without considering listing prices, ratings, or boroughs.

**Validation and Prompt Refinement:** We manually labeled 250 reviews (50 per borough) and compared them with Gemini's classifications. After manually reviewing selected disagreements, we refined the prompt twice and evaluated the improvements using the same sample of 100 reviews.

**Accuracy comparison on the same 100 reviews:**

| Metric | V1 | V2 | V3 (Final) |
|---|---:|---:|---:|
| Topic Exact Match Accuracy | 57% | 67% | 71% |
| Sentiment Accuracy | 98% | 99% | 98% |

Topic exact match accuracy requires all assigned topics to match the human labels exactly. Since each review can have up to three topics, even a partial match is counted as incorrect.

We selected V3 as our final prompt because it improved topic accuracy by 14 percentage points while maintaining high sentiment accuracy.

## Overall Sentiment Distribution

**What it shows.** The distribution of the four sentiment categories across all 2,500 sampled reviews (500 per borough).

![Overall sentiment distribution](img/overall_sentiment_distribution.png)

**What we find.** The sentiment distribution is heavily skewed toward Positive reviews (89.7%), followed by Mixed (6.8%), Negative (2.6%), and Unclear (0.9%).

## Review Topics Across NYC (RQ1)

### Overall Topic Distribution

**What it shows.** The share of all 2,500 reviews (500 per borough) that mention each topic, with 95% confidence intervals. A review can have up to three topics, so the shares add up to more than 100% (227% in total; the average review has 2.3 topics).

![Percentage of reviews mentioning each topic, all boroughs combined](img/topic_share_citywide.png)

**What we find.** Amenities (62%), Host (57%), and Location (50%) are the three most frequently mentioned topics, followed by Cleanliness (27%). Check-in (8%) and Price (7%) are rarely mentioned. The confidence intervals are narrow (at most about ±2 percentage points), suggesting relatively precise estimates of topic mention rates. "Other" (16%) often captures short, generic comments such as "Great stay": among the 261 reviews tagged only Other, the median length is 4 words, and 85% have 10 words or fewer.

**What it means.** Guests mostly write about the place itself, the host, and where it is. Guests rarely mention price in their reviews. However, how often price is mentioned does not necessarily reflect how important it is when booking.

### Review Topics by Borough

**What it shows.** The heatmap shows the percentage of reviews mentioning each topic within each borough.

![Percentage of reviews mentioning each topic, by borough](img/topic_proportion_heatmap_revised2.png)

**What we find.** Amenities, Host, and Location are the three most frequently mentioned topics in every borough, but their order differs. Location is the most frequently mentioned topic in Manhattan (63.8%), while Host is mentioned considerably less often (40.8%) than in other boroughs.

![Top three topics in each borough](img/top3_topics_map_revised2.png)

### Statistical Differences Across Boroughs

**Are the borough differences real?** We tested each topic across the five boroughs, adjusting for testing seven topics.

- Boroughs differ significantly on Host, Location, and Price (all p < 0.01), as well as Amenities (p = 0.015). Cleanliness, Other, and Check-in show no clear difference.
- Most of the difference comes from Manhattan: Host 41% vs. 61% in the other four boroughs, Location 64% vs. 47%, and Price 11% vs. 6%.
- The top topic in a borough is often closely followed by the second. In no borough is the gap between the first and second topic statistically significant (p = 0.08 to 0.85). For example, Location (64%) and Amenities (62%) have similar mention rates in Manhattan, as do Host (59%) and Amenities (59%) in the Bronx.
- When very short reviews (under 10 words) are dropped, the Host and Location differences remain (p < 0.001), but the Amenities difference becomes weaker (p = 0.10).

## Sentiment, Price, and Rating (RQ2)

**What it shows.** We assigned sentiment scores of +1 to Positive reviews, −1 to Negative reviews, and 0 to Mixed reviews, excluding Unclear reviews. Price per person is calculated by dividing the nightly listing price by its maximum guest capacity.

We then split the reviews into ten groups (deciles) by the listing's price per person and by its rating, and took the average net sentiment in each group. Error bars show approximate 95% confidence intervals, and the dashed line represents the overall mean sentiment score.

![Net sentiment across price and rating deciles](img/sentiment_correlation_deciles_revised2.png)

**What we find.** Sentiment generally increases with listing ratings but shows no significant correlation with price per person. Reviews of the lowest-rated listings tend to be less positive.

### Price and Rating Together

To look at price and rating together, we fit logistic regressions predicting whether a review is Positive (vs. Mixed or Negative). They use 2,477 reviews in total (Unclear reviews dropped), with standard errors clustered by listing. These are separate models, and each one answers a different question:

- **Citywide model.** One model for all five boroughs, using the listing's rating, its price per person, and its borough. It gives one rating slope and one price slope for the whole city.
- **Borough models.** Five models, one fitted to each borough's reviews alone (493 to 498 reviews each), using rating and price per person. Each borough gets its own slopes.
- **Interaction models.** Three versions of the citywide model that let the rating slope, the price slope, or both differ by borough. They test whether the slopes differ across boroughs.

**What it shows.** Each panel shows the predicted chance that a review is Positive. The top row varies the listing's rating, with price per person held at the borough's median. The bottom row varies price per person (log scale), with rating held at the borough's median. The blue line is the borough model for that borough, with its 95% confidence band. The grey line is the slope from the citywide model, shifted to the borough's level. The circles are the actual share of Positive reviews in each fifth of the borough's reviews.

![Predicted chance of a Positive review by rating and price, for each borough](img/rating_price_model_by_borough.png)

**What we find.**

- Rating is significantly associated with review sentiment in the citywide model (p < 0.001), and in each of the five borough models (all p < 0.001). In the citywide model, with price held at the median, the predicted chance of a Positive review rises from 67% at a 4.3 rating to 93% at 4.85 and 99% at 5.0.
- Price has no clear link. The bottom-row lines are nearly flat. In the citywide model, doubling the price per person multiplies the odds of a Positive review by 0.88 (95% CI 0.71 to 1.08, p = 0.23). Among the borough models, Brooklyn alone shows a slight downward slope (p = 0.04), but not after adjusting for testing five boroughs (p = 0.22).
- The blue and grey lines nearly overlap. The interaction models find no clear difference between boroughs (rating slope: p = 0.29; price slope: p = 0.69; both together: p = 0.48).
- The citywide model's results hold when Unclear reviews are counted as not positive, when room type is added, and when rating enters as a straight line.

**What it means.** Each model supports a different part of the conclusion:

- **Citywide model:** at the same price and in the same borough, listings with higher ratings tend to receive more positive reviews. After accounting for rating, price per person shows no significant relationship with the probability of a Positive review. This supports the findings from the decile chart above.
- **Borough models:** the rating pattern appears in each borough on its own. No borough's price slope is significant after adjusting for five tests.
- **Interaction models:** we found no significant evidence that the rating or price relationships differ across boroughs.

Like the other results, these are associations, not causes.

### Borough Differences

**What it shows.** The table compares the relationships between review sentiment, price, and rating across the five boroughs.
We used 2,500 reviews classified by an LLM (500 per borough). Each listing's net sentiment is the average of its review scores (+1 Positive, 0 Mixed, −1 Negative; Unclear reviews dropped, as above), from −1 to 1. Price is per person per night (price / number of guests the listing accommodates).

| Borough | Listings | ρ with price per person | ρ with rating | Positive | Mixed | Negative |
|---|---|---|---|---|---|---|
| Manhattan | 371 | 0.02 | 0.34 | 86% | 10% | 2% |
| Brooklyn | 403 | 0.04 | 0.29 | 92% | 5% | 2% |
| Queens | 346 | 0.01 | 0.19 | 91% | 6% | 2% |
| Bronx | 163 | −0.10 | 0.29 | 86% | 9% | 4% |
| Staten Island | 92 | −0.21 | 0.36 | 94% | 3% | 2% |

ρ = Spearman correlation with listing-level net sentiment. Percentages represent review shares within each borough and may not sum to 100% due to rounding and the omission of Unclear reviews.

**What we find.**

- Price per person shows no significant relationship with sentiment in any borough. Staten Island shows a negative correlation (ρ = −0.21, p = 0.045), but it is not significant after adjusting for the 10 correlations in the table (Holm-adjusted p = 0.23).
- Rating is related to sentiment in every borough (all adjusted p < 0.01), most in Staten Island (0.36) and least in Queens (0.19).
- The pattern is similar across boroughs. Manhattan and the Bronx have more Mixed reviews; Staten Island has the most Positive.

#### How Certain Are the Borough Differences?

Adding 95% confidence intervals (bootstrap for the correlations) and tests to the table above (code: `src/borough_differences.py`; full results in `outputs/borough_correlations.csv`):

- Manhattan (14.0%) and the Bronx (13.8%) have more reviews that are not Positive than Brooklyn (8.4%), Queens (9.2%), and Staten Island (6.0%). This difference is clear (p < 0.001).
- The rating correlations overlap across boroughs; a test of whether they differ gives p = 0.26. The same test for price gives p = 0.18.
- Staten Island's price correlation (−0.21) has a wide interval (−0.41 to 0.00), so this is weak evidence.

## Summary of Findings

**RQ1: What do reviews talk about in each borough?** Amenities, Host, and Location are the top three topics in every borough. Price and Check-in are rarely mentioned anywhere. The main differences:

- Manhattan is the outlier. Location is its top topic (64%), Host is mentioned much less than elsewhere (41% vs. 57–63%), and Price is mentioned about twice as often (11% vs. 5–7%).
- Brooklyn has the highest proportion of reviews mentioning Amenities (69%).
- Host is the most frequently mentioned topic in the Bronx (59%), closely followed by Amenities.
- Staten Island has the highest proportion of reviews mentioning Cleanliness (32%).

**RQ2: How does review sentiment relate to price and rating?** We answered this with several separate analyses. They are different models, so each result is reported on its own:

- **Citywide correlations (2,477 reviews).** Reviews tend to be more positive for listings with higher ratings (ρ = 0.25, p < 0.001), while price per person shows no significant correlation with sentiment (ρ = 0.02, p = 0.33).
- **Citywide regression model (rating, price per person, and borough together).** Higher ratings are associated with a higher chance of a Positive review (p < 0.001). After accounting for rating, price per person shows no significant relationship (odds ratio 0.88 per doubling of price, p = 0.23).
- **Five separate borough regression models.** Rating is associated with a higher chance of a Positive review in each borough (all p < 0.001). No borough's price slope is significant after adjusting for five tests (Brooklyn: p = 0.04 before adjusting, 0.22 after).
- **Regression models with borough interactions.** These test whether the rating and price slopes differ across boroughs. We found no significant evidence that they do (rating: p = 0.29; price: p = 0.69).
- **Listing-level correlations by borough.** Sentiment is positively associated with listing ratings in every borough (ρ = 0.19 to 0.36). Staten Island shows a possible negative relationship between price and sentiment (ρ = −0.21), but this is not statistically significant after adjusting for multiple comparisons. Tests of whether these correlations differ across boroughs are not significant (rating: p = 0.26; price: p = 0.18).

These analyses differ in their unit (reviews or listings) and in their outcome (a sentiment score or the chance of a Positive review), so their numbers should not be combined into one estimate. They do point in the same direction.

Overall, what guests talk about varies across boroughs, while review sentiment is more closely associated with listing ratings than with price per person.

## Social Science Implications

Our findings highlight the importance of geographic context in understanding urban tourism and consumer experiences on digital platforms like Airbnb. The greater emphasis on location in Manhattan and the more frequent discussion of hosts in other boroughs may reflect differences in tourist preferences, motivations, and expectations across different urban environments.

The stronger association between review sentiment and listing ratings, compared with price per person, also suggests that price alone may not adequately capture guest satisfaction. Consumer reviews may depend on perceived value, expectations, and other aspects of the stay, although these factors were not directly measured in our study.

Furthermore, the predominance of positive reviews and the concentration of high listing ratings highlight the limitations of relying solely on numerical ratings to understand consumer experiences. Review text provides additional information about what guests discuss and how their reported experiences vary across geographic contexts. Combining quantitative listing characteristics with textual analysis can therefore contribute to a more nuanced understanding of consumer behavior and online reputation systems.

## Limitations

- Price data is unavailable for December 2025.
- Approximately 90% of reviews are Positive, resulting in limited variation in sentiment.
- 990 of 1,375 listings have only one sampled review, meaning their net sentiment scores are limited to +1, 0, or −1.
- Staten Island and the Bronx have fewer sampled listings, making their correlation estimates less precise.
- Correlation does not imply causation. Listing ratings and review sentiment may both reflect the same guest experiences.
- Review topics and sentiments were classified using an LLM. Although we validated the classifications against 250 hand-labeled reviews, some classification errors may remain.
- Equal sampling across boroughs allows for balanced comparisons but does not reflect the actual distribution of reviews across NYC.

## Future Research

Future research could include additional variables from Inside Airbnb, such as superhost status, property type, and amenities, to examine whether differences in review topics across boroughs remain after accounting for host and listing characteristics. Given that we found no significant relationship between price per person and review sentiment, guests' ratings of value for money could be examined alongside price per person to investigate whether perceived value is more closely associated with review sentiment than price alone. A larger sample of reviews could also help us better understand less common topics and sentiments. Finally, applying the same methods to other major cities and time periods could help determine whether our findings are specific to New York City or are also observed in other metropolitan areas.

## AI Use
Gemini was used for topic and sentiment classification, as described in the Methods section.

Claude was used as a coding aid for the borough analysis (`src/borough_differences.py`), parts of the website setup, and repository cleanup. Every reported statistic in those parts was regenerated by running the committed code, and the citywide correlations were cross-checked against an independently written notebook (`src/topic_sentiment_analysis.ipynb`). As we did not explicitly learn how to create data visualizations in Python, Claude was also used as a coding aid to create charts from our results by adapting the ggplot code we were familiar with in R.

ChatGPT was used to help debug code, resolve Git merge conflicts, review reproducibility instructions, and refine website wording.

## Reproducibility

Code and outputs: <https://github.com/2635530141/airbnb-analysis-project->

Raw data is not stored in the repository. To rerun the analysis:

1. Download the New York City `listings.csv.gz` files for March, June, and September 2026 and the September 2026 `reviews.csv.gz` file from [Inside Airbnb](https://insideairbnb.com/get-the-data/). Unzip them into `data/raw/` as `listings_mar.csv`, `listings_jun.csv`, `listings_sep.csv`, and `reviews.csv`. The repository README gives a direct link to each file.
2. Run `src/merging_data.ipynb` to build the listings file with guest capacity used for price per person (`data/processed/listings_combined_cleaned.csv`).
3. Run `python src/merge_listings.py` to combine and filter the listings used for sampling (`data/processed/listings_combined_cleaned_2.csv`).
4. Run `python src/sample_validation_reviews.py` only if reconstructing the 250-review validation sample (50 per borough) from scratch. The manually annotated validation sample is already included in `outputs/`. Run `python src/validation.py` and `python src/validation_compare.py` to compare the hand labels with Gemini's. The AI labels in `outputs/validation_*` came from earlier versions of the prompt.

   **Note:** Do not rerun `src/sample_validation_reviews.py` unless reconstructing the validation sample from scratch, as it overwrites the existing manually annotated validation file.

5. Run `python src/ai_classification.py` to sample and classify the 2,500 reviews (`outputs/sample_2500_classified.csv`). The sample uses a fixed random seed (42). The drawn sample (`outputs/sample_2500_reviews.csv`) and Gemini's labels for it (`outputs/sample_2500_ai.csv`) are included in the repository, so the script reuses them, makes no new Gemini calls, and needs no API key. To classify again from scratch, add a Gemini API key to a `.env` file (`GEMINI_API_KEY=...`) and delete `outputs/sample_2500_ai.csv` first; Gemini's labels may vary between runs.
6. Run `src/overall_sentiment_distribution.ipynb` to generate the overall sentiment distribution chart (`outputs/figures/overall_sentiment_distribution.png`).
7. Run `src/topic_sentiment_analysis.ipynb` for the topic and sentiment figures (`outputs/figures/`).
8. Run `python src/borough_differences.py` for the borough comparison (`outputs/borough_correlations.csv` and `outputs/borough_sentiment_shares.csv`).
9. Run `python src/analysis.py` for the citywide topic chart, RQ1 statistical tests, and RQ2 logistic regression and robustness checks (`docs/img/topic_share_citywide.png`, `docs/img/rating_price_model_by_borough.png`, and `outputs/rq_gap_results.csv`).

Run the scripts from the repository root and the notebooks from `src/`.

The processed listings files, validation data, and classified review sample are included in the repository, so steps 4–9 can be reproduced without downloading the raw data or making additional Gemini API calls. See the Environment section below for setup and the repository README for detailed execution instructions.

## Environment

The analysis runs on Python 3.11 or later and was tested on Python 3.11 and 3.13. Package versions are pinned in `requirements.txt`, and the full dependency tree is locked in `uv.lock`:

```text
# Data and analysis
numpy==2.4.6
pandas==3.1.2
scipy==1.17.1
statsmodels==0.15.0

# Figures
matplotlib==3.11.2
plotnine==0.15.9
geopandas==1.2.1
geodatasets==2026.11.0

# LLM classification (src/ai_classification.py)
google-genai==3.9.0
python-dotenv==1.2.4

# Notebooks
jupyter==1.1.1
ipykernel==7.4.0
```

To set up the environment with pip, run the following from the repository root:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Or, with [uv](https://docs.astral.sh/uv/), run `uv sync` to install the exact locked versions.

The borough map in `src/topic_sentiment_analysis.ipynb` downloads New York City borough boundaries through `geodatasets` the first time it runs, so that step needs an internet connection.

## References

- Inside Airbnb. (2026). *New York City Airbnb listings and reviews, March–September 2026* [Data set]. <https://insideairbnb.com/get-the-data/>. Licensed under CC BY 4.0.
- Google. (2026). Gemini 3.5 Flash-Lite (`gemini-3.5-flash-lite`) [Large language model]. Used to classify review topics and sentiment.
- Python libraries: pandas, NumPy, SciPy, statsmodels, plotnine, GeoPandas, geodatasets, matplotlib, google-genai, python-dotenv.
