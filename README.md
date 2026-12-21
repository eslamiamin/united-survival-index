# United Survival Index
Powered by statistics. Not by sympathy.

An unofficial experimental Manchester United relegation forecast by Amin Eslami. Amin predicts survival; Sepehr predicts relegation. One ice cream is at stake.

## Deployment
1. Create a repository named `united-survival-index` with default branch `main`.
2. Upload all extracted files, including `.github/workflows` (use Git locally if the browser omits hidden folders).
3. In Settings > Pages, select GitHub Actions as the source.
4. In Actions, run Rebuild USI, then Publish dashboard if necessary.
5. Open the URL reported by the Publish dashboard workflow.

## Weekly update
Append completed matches to `data/current.csv`, using the existing team names and ISO dates. Do not duplicate fixtures. Replace `data/fixtures.csv` with the next three or more dated United fixtures in chronological order. Commit both files together. Rebuild USI runs automatically and archives the forecast. No live feed is configured; do not assume the forecast is current without updating results. At season rollover replace both season files and review the model.

Local run: `pip install -r requirements.txt` then `python src/model.py`. Open `docs/index.html` in a browser.

## Data and limitations
The supplied data have not been independently verified. Confirm redistribution rights before making the repository public; the included reduced match tables are derived from supplied files. Validation CSVs are historical development outputs, not a fresh independent test. See METHODOLOGY.md. No official club affiliation.
