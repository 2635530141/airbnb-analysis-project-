# What Airbnb Guests Talk About Across New York City

Final project for COMPSS 211A (Master of Computational Social Science, UC Berkeley, Fall 2026). The project website is built from `docs/index.md` and published with GitHub Pages.

**Authors:** Justin Kaye, Stephen Wu, David He, Deanne Balsbaugh, Minkyung (Anne) Kim

## Overview

This project uses LLM-based text classification to study guest reviews of New York City Airbnb listings. It addresses two research questions:

1. What topics do guests discuss in Airbnb reviews, and how do they differ across New York City's five boroughs?
2. How is the sentiment of reviews related to a listing's price and rating, and does this relationship differ by borough?

**Principal findings.** Amenities, Host, and Location are the most prevalent topics in every borough, though Manhattan reviews place disproportionate emphasis on Location. Listing-level net sentiment is positively associated with listing rating in all five boroughs (Spearman ρ = 0.19–0.36) but shows no reliable association with price per person. Tests of heterogeneity across boroughs do not reject equal correlations.

## Data

The analysis uses publicly available data from [Inside Airbnb](https://insideairbnb.com/get-the-data/), released under a Creative Commons Attribution 4.0 license. Raw files are excluded from version control. To reconstruct the pipeline, download the New York City files below and decompress them into `data/raw/`:

| Inside Airbnb file | Direct link | Local path |
|---|---|---|
| `listings.csv.gz`, March 2026 | [2026-03-16 snapshot](https://data.insideairbnb.com/united-states/ny/new-york-city/2026-03-16/data/listings.csv.gz) | `data/raw/listings_mar.csv` |
| `listings.csv.gz`, June 2026 | [2026-06-14 snapshot](https://data.insideairbnb.com/united-states/ny/new-york-city/2026-06-14/data/listings.csv.gz) | `data/raw/listings_jun.csv` |
| `listings.csv.gz`, September 2026 | [2026-09-14 snapshot](https://data.insideairbnb.com/united-states/ny/new-york-city/2026-09-14/data/listings.csv.gz) | `data/raw/listings_sep.csv` |
| `reviews.csv.gz`, September 2026 | [2026-09-14 snapshot](https://data.insideairbnb.com/united-states/ny/new-york-city/2026-09-14/data/reviews.csv.gz) | `data/raw/reviews.csv` |

As of December 2026, the Inside Airbnb download page links only the September snapshot, but the March and June files can still be downloaded from the direct links above. Inside Airbnb removes older snapshots over time; if a link no longer works, the snapshot can be requested from Inside Airbnb.

Processed listings files, validation data, and the classified review sample are committed, so steps 4–9 can be reproduced without the raw data or API access.

## Environment

Python 3.11 or later (tested on 3.11 and 3.13). Package versions are pinned in `requirements.txt`; the full dependency tree is locked in `uv.lock` (from `pyproject.toml`).

With pip:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Or with [uv](https://docs.astral.sh/uv/), which installs the exact locked versions:

```bash
uv sync
```

Classifying reviews with Gemini (step 5) requires a Gemini API key, read from a `.env` file in the repository root (`GEMINI_API_KEY=...`). This file is excluded by `.gitignore` and must not be committed. The key is only needed when there are reviews left to classify: with the committed sample and labels in `outputs/`, step 5 makes no API calls and runs without a key. The borough map in step 7 downloads New York City borough boundaries through `geodatasets` on first run, so it needs an internet connection.

## Pipeline

Scripts are executed from the repository root; notebooks are executed from `src/`.

| Step | Command | Purpose | Output |
|---|---|---|---|
| 1 | `src/merging_data.ipynb` | Data cleaning, identifying variables to be used, exclusion criterion, prepare listing-level covariates, including guest capacity | `data/processed/listings_combined_cleaned.csv` |
| 2 | `python src/merge_listings.py` | Combine listing snapshots and apply inclusion/ exclusion criteria identified earlier | `data/processed/listings_combined_cleaned_2.csv` |
| 3 | `python src/sample_validation_reviews.py` | Draw a stratified validation sample (50 per borough) for manual annotation | `outputs/validation_250_reviews.csv` |
| 4 | `python src/validation.py`; `python src/validation_compare.py` | Compare human and model labels across prompt versions | `outputs/disagreements.csv` and validation accuracy summaries |
| 5 | `python src/ai_classification.py` | Draw the analytic sample (500 per borough) and classify it with the final prompt | `outputs/sample_2500_reviews.csv`, `outputs/sample_2500_ai.csv`, `outputs/sample_2500_classified.csv` |
| 6 | `src/overall_sentiment_distribution.ipynb` | Generate the overall sentiment distribution chart | `outputs/figures/overall_sentiment_distribution.png` |
| 7 | `src/topic_sentiment_analysis.ipynb` | Analyze topic prevalence and relationships between sentiment, price, and rating | `outputs/figures/` |
| 8 | `python src/borough_differences.py` | Calculate borough-level correlations, bootstrap intervals, multiplicity adjustments, and heterogeneity tests | `outputs/borough_correlations.csv`, `outputs/borough_sentiment_shares.csv` |
| 9 | `python src/analysis.py` | Generate the citywide topic share chart, conduct RQ1 statistical tests, and perform RQ2 logistic regression and robustness checks | `docs/img/topic_share_citywide.png`, `docs/img/rating_price_model_by_borough.png`, `outputs/rq_gap_results.csv` |

Four of the figures on the website are copies of step 6 and step 7 outputs: `overall_sentiment_distribution.png`, `topic_proportion_heatmap_revised2.png`, `top3_topics_map_revised2.png`, and `sentiment_correlation_deciles_revised2.png` in `docs/img/` are identical to the files with the same names in `outputs/figures/`. After regenerating those figures, copy them to `docs/img/` to update the website.

`notebooks/exploration/topic_sentiment_analysis_original.ipynb` contains the original version of the analysis and is retained for reference. `src/topic_sentiment_analysis.ipynb` contains the revised analysis and visualizations.

### Reproducing the downstream analyses

To reproduce steps 4–9 using the committed processed data, validation data, and classified reviews, install the required dependencies and run the analysis notebooks and scripts in the order listed above. No Gemini API key or raw data is required for these steps.

### Validation data

The manually annotated validation sample and model labels from earlier prompt versions are already included in `outputs/`. Step 4 can be run directly using these files.

Step 4 writes `outputs/disagreements.csv`, which is regenerated on every run and not version-controlled. `outputs/disagreements_reviewed.csv` is the hand-reviewed copy made during prompt development, with the reviewers' decisions and notes.

Do not rerun step 3 unless reconstructing the validation sample from scratch, as it overwrites the existing manually annotated validation file.

## Reproducibility notes

- **Randomness.** Review sampling uses a fixed seed (42). Bootstrap confidence intervals in `src/borough_differences.py` use 2,000 resamples with the same seed.
- **Model nondeterminism.** Gemini is called with default decoding settings, so classifications may vary across runs. The sampled reviews (`outputs/sample_2500_reviews.csv`), AI classification results (`outputs/sample_2500_ai.csv`), and final classified dataset (`outputs/sample_2500_classified.csv`) are included in the repository. All reported results are computed from the frozen labels in `outputs/sample_2500_classified.csv`.
- **Prompt versions.** Model labels in `outputs/validation_*` were produced by earlier prompt versions (V1–V3) during prompt development and are not regenerated by the current script. Prompt revisions and accuracy are documented on the project website.
- **Reproducibility testing.** The full pipeline was tested in fresh clones of the repository using Python 3.13 and the locked dependencies in `uv.lock`. The reproduced statistical results agree with those reported on the project website at the reported precision. Steps 4–9 regenerated the committed outputs without raw data or a Gemini API key.

## Repository structure

```
data/raw/              Inside Airbnb source files (not version-controlled)
data/processed/        Cleaned listing-level data
src/                   Analysis scripts and notebooks
notebooks/exploration/ Preliminary data-cleaning notebooks and the original analysis notebook, retained for reference
outputs/               Classified reviews, validation files, and result tables
outputs/figures/       Generated analysis figures
docs/                  Project website (GitHub Pages)
docs/img/              Figures displayed on the project website
```

## Team Roles and Contributions

- Minkyung (Anne) Kim – Led the development of the LLM-based classification approach, contributed to data preprocessing, prompt development and validation, conducted overall sentiment analysis, reviewed data visualizations, and contributed to website development, documentation, and README editing.
- David He – Led review sampling (2,500 reviews), analyzed review topics across boroughs and sentiment in relation to price and rating, conducted statistical tests and robustness checks, and contributed to the website design and layout.
- Stephen Wu – Led data visualization, contributed to data preprocessing, analyzed review topics across boroughs and sentiment in relation to price and rating, and contributed to website and README editing.
- Deanne Balsbaugh – Led borough-level comparisons of sentiment, price, and rating relationships, contributed to data preprocessing, performed reproducibility testing, and contributed to website and README editing.
- Justin Kaye – Contributed to website development.
