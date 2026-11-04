**TagaTrend: Documentation**

**What this project is**

TagaTrend studies how Filipino viral terms rise, peak and fade in Google searches in the Philippines, and forecasts where a term's interest goes next. It began as two notebooks on four terms (Sana All, Pabebe Girls, Never Grow Old and Fox Silica). It is now a Python pipeline covering 18 terms, a set of GPU forecasting models scored on terms they never trained on, and a website with live search.

The code lives in the tagatrend package (fetching, stitching, analysis, features, models and evaluation), the scripts folder (build the dataset, train the models), the server folder (the website's API) and the web folder (the dashboard). Three notebooks sit alongside it: google_trends.ipynb (peaks and the weeks around them), google_trends_ml.ipynb (the first per-term model comparison) and google_trends_forecasting.ipynb (shared lifecycles, decay fits, the main backtest and model explanations).

**Results as of**

The data runs through 27 October 2026. The series were rebuilt, and the models retrained and backtested, on 29 October 2026 (Philippine time). Every number in this document comes from that run.

**A note on the numbers**

Google Trends does not give search counts. It gives a relative score from 0 to 100, where 100 is the busiest point in the requested date range. Each term is on its own scale, so compare weeks within one term, not scores across terms. A 0 can mean "too few searches to report" rather than no searches. Google also samples its data: the same window pulled on different days differed by about 6.5 points on average, so smaller differences are not meaningful.

**How the pipeline works**

Step 1, collect. Each term is requested from Google Trends through the pytrends library, limited to the Philippines. Requests are spaced out to respect Google's rate limits, every response is cached with a record of when it was pulled, and pulls of the same window from different days are averaged.

Step 2, build each term's series. Long requests only return monthly values, which hide a trend's rise and fall. So each term gets a monthly history from 2004, a weekly series built from overlapping four-year windows around the peak, and a daily series covering about 260 days around the peak. Overlapping windows are stitched onto one scale using the days they share. Each term also gets regional interest for its peak week and for the last 30 days.

Step 3, clean. Zeros that appear right after busy days are treated as reporting gaps, not real drops. A series too quiet for Google to report properly (all zeros except one lone spike) is dropped, and the term falls back to its weekly or monthly series. A monthly peak years away from when a term actually went viral (for example, Werpa reading 100 in 2005) is ignored as noise.

Step 4, describe the lifecycle. For each term the pipeline finds the peak day, compares the week before, the peak week and the week after, and measures the rise (days from 10 percent of the peak to the peak), the half-life (days to fall back to 50 percent), the fade (days to fall to 10 percent) and how much is left after four weeks. It labels each term's shape (Flash, Wave or Slow burn) and its current phase (Rising, Peaking, Fading, Dormant or Evergreen).

Step 5, forecast. From any date, the models predict the next 28 days (daily) or 12 weeks (weekly), giving a middle estimate and an 80 percent range. Inputs are scaled by the highest value seen so far, because the final 0-100 scale would otherwise reveal whether the peak has already happened.

Step 6, test fairly. Each term is forecast by models trained only on the other terms (leave-one-term-out). Terms from the same slang wave are held out together (Lodi, Petmalu and Werpa; Sana All and Naol) so a sibling cannot give the answer away. Forecasts are only scored while a term is active, not in long dead periods where predicting zero looks perfect.

**The trends**

The library has 18 terms. The four set trends are Sana All, Pabebe Girls, Never Grow Old and Fox Silica. The other fourteen are Jejemon, AlDub, Pak Ganern and Charot (2010 to 2016); Lodi, Petmalu and Werpa (the 2017 reversed-slang wave); Naol, Budol, Marites, Forda and Dasurv (2020 to 2023); and What Haffen Vella and Trentahin (2025). Charot is the evergreen control.

**Sana All.** Peaked on 17 November 2019 after rising for 58 days. Weekly interest went from 51.7, to 66.0 in the peak week, to 77.4 the week after. It has the second-longest half-life in the library (44 days) and kept 66 percent of its peak four weeks later. It is a Wave and is now Dormant, at about 5 percent of its peak.

**Pabebe Girls.** Peaked on 12 July 2015 after a 16-day rise. Weekly interest went from 12.6, to 37.1, to 52.4. The peak day fell on the last day of the peak week, which is why the week after is higher. It then collapsed fast: a 6-day half-life and only 8 percent left after four weeks. It is a Flash and has been Dormant since.

**Never Grow Old.** Peaked on 11 September 2026 after only 7 days of rise. Weekly interest jumped from 8.0 to 88.9 in the peak week. It halved in 6 days, fell under 10 percent within 15 days and had under 1 percent left after four weeks. It is a Flash and is already Dormant.

**Fox Silica.** Peaked on 29 July 2026. Half of its interest was gone in 3 days and all of it within 6. It is the sharpest burst in the library and should be checked against another source before it is treated as a real trend.

**Across the library.** The typical term rises in about 16 days and loses half its interest within about a week (a median half-life of 7.5 days). The fastest to fade were Fox Silica and Pak Ganern (3-day half-lives); the longest-lived were Marites (81 days) and Sana All (44 days). After the peak, 10 of 14 terms decay at a steady rate (Sana All, Pabebe Girls, Never Grow Old, Fox Silica, Pak Ganern, Lodi, Petmalu, Werpa, Forda and Trentahin). The other four drop fast and then leave a long tail (Jejemon, AlDub, Budol and Marites). Right now Forda is the only term Rising (back to 52 percent of its 2022 peak). Budol, Marites, Charot and Trentahin are Fading, and the rest are Dormant.

**The models**

**Baselines.** Naive repeats the last value, Mean of last 7 repeats the recent average and Drift extends the recent trend. Every model is measured against Naive.

**XGBoost.** Gradient-boosted decision trees trained on all terms together, on the GPU.

**MLP.** A small neural network (two layers of 64), trained on all terms together on the GPU. Five copies with different random starts are averaged.

**TimesFM 2.5.** Google's pretrained forecasting model. It is used as is and never trains on these terms.

**Ensemble.** A weighted mix of XGBoost, the MLP and TimesFM. Each model's weight is set by how well it did on the training terms, never on the term being forecast. The weights came out roughly even: about a third each, with TimesFM slightly highest.

XGBoost and the MLP predict how far a term will move from its last value, not the level itself. "No change" is then exactly the naive forecast, so the models only have to learn when and how far a term departs from it. They are "global" models because one term has too little history on its own; trained on every term at once, they learn what a rise, peak and decay usually look like.

Results are scored by mean absolute error (MAE), the average miss in index points, and by skill, the percentage improvement over Naive. Positive skill means the model beat Naive.

**Results**

**Weekly, 12 weeks ahead.** 3,633 forecast dates across 16 terms. The Ensemble had an MAE of 6.75 against 8.16 for Naive, 17 percent better. TimesFM was also 17 percent better, the MLP 15 percent and XGBoost 8 percent. The baselines that try to be clever did worse than Naive (Mean of last 7 by 4 percent, Drift by 14 percent).

**Daily, 28 days ahead.** 3,079 forecast dates across 14 terms. The Ensemble had an MAE of 8.65 against 10.12 for Naive, 15 percent better. TimesFM was 13 percent better and XGBoost 5 percent, while the MLP only matched Naive. Drift was 56 percent worse.

**By lifecycle phase.** Before a term peaks, every model at best roughly matches Naive (from 11 percent worse to 8 percent better). In the two weeks after the peak, the models are 22 to 58 percent better, and in the long decay up to 20 percent better.

**By how far ahead.** The models gain more over Naive the further ahead they look. The weekly Ensemble is 12 percent better at 1 to 4 weeks and 22 percent better at 9 to 12 weeks. The daily Ensemble is 11 percent better in the first week and 17 percent better at 15 to 28 days.

**By term.** On the daily series the Ensemble did best on Pak Ganern (53 percent better), Petmalu (50 percent) and Pabebe Girls (40 percent). It did worst on Trentahin (8 percent worse), Werpa (7 percent worse) and Never Grow Old (6 percent worse). For the other set trends it was 25 percent better on Fox Silica and 7 percent better on Sana All. TimesFM alone was 32 percent better on Never Grow Old.

**Forecast ranges.** The 80 percent ranges held the real value 72 to 79 percent of the time for the Ensemble, TimesFM and the MLP, slightly too narrow. Daily XGBoost's ranges held it only 57 percent of the time.

**Where it started.** The first notebooks tested one model per term, one step ahead. The naive forecast was very hard to beat, and the per-term neural network lost to it by 500 percent on Never Grow Old because it never saw a decay during training. That result is why the project moved to global models.

**Insights**

Filipino viral terms share a lifecycle. Most rise in about two weeks and lose half their interest within a week of the peak. Long-lived terms like Marites and Sana All are the exception.

Search data alone cannot see a spike coming. No model beats Naive before the peak, because nothing in a flat line says an explosion is near.

Once a term has peaked, its decay is predictable. That is where all the skill comes from, and it comes from pooling: every other term teaches the models how a decay usually goes.

A pretrained model is as good as the trained ones. TimesFM, which never saw these terms, matches or beats XGBoost and the MLP. With only 14 to 16 terms to learn from, the trained models are still short of data.

More terms made the trained models better. With 6 terms, daily XGBoost lost to Naive by 19 percent; with 14, it beats Naive by 5 percent.

Data quality changes the score more than the model does. One run scored the daily Ensemble at 32 percent better, but four of its series were single fake spikes. With them removed, 15 percent is the honest figure.

Weekly forecasts are easier than daily ones (errors of about 6.8 against 8.7 points), because weekly values smooth out Google's day-to-day sampling noise.

**Recommendations**

Pull every window again on several different days and average the pulls. Each window has only one pull so far, and the 6.5-point sampling noise is close to the gaps between models.

Add more terms, especially recent daily flash spikes like Never Grow Old and Trentahin, which are the hardest cases. More lifecycles improve the trained models.

Add a signal that moves before the search spike. The planned next phase uses Reddit posts asking what a term means; it is the only route to skill in the rise phase.

Widen the forecast ranges so they actually cover 80 percent of outcomes, for example by calibrating them on past errors. Daily XGBoost needs this most.

Check a few terms by hand. Werpa's "days since peak" still counts from the 2005 noise month, not its 2017 peak. Lodi's searches in 2022 to 2024 run higher than its 2017 peak, which may reflect a different meaning of the word. Fox Silica should be confirmed with another source.

Mark the first two notebooks as the earlier stage. google_trends_ml.ipynb has no saved outputs and now reads the rebuilt data, and the summary table in section 7 of google_trends.ipynb no longer matches what that notebook computes.

**The website**

The website is a Flask API serving a React dashboard. It is deployed with deploy.bat on port 18723 and reachable only from devices on the owner's Tailscale network, not the public internet.

The Overview page shows the median rise and half-life across the library, the four set trends with their phase, a list of the other terms and every term's lifecycle side by side. The Library page lists all terms with their phase and a strip of their interest by year, sortable by peak date, half-life or name. Each term has its own page with its search-interest chart (monthly, weekly or daily), the weeks around the peak, a forecast replay that shows what the models predicted from past dates, the top regions and where the numbers come from. The Search page pulls any new term live from Google Trends, builds it with the same pipeline and opens its page; searched terms are never trained on, so their forecasts are a true test. The Models page shows the backtest results by phase, by term and by how far ahead, and the Docs page shows the full pipeline write-up.
