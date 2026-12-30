# Improvement report: Generative AI and the future of work in America, hours automated by 2030 with and without generative AI

| | |
|---|---|
| Study | Generative AI and the future of work in America |
| Authors | Kweilin Ellingrud, Saurabh Sanghvi, Gurneet Singh Dandona, Anu Madgavkar, Michael Chui, Olivia White and Paige Hasebe (McKinsey Global Institute), 2023 |
| Version used | Full report, July 2023 (76-page PDF from https://www.mckinsey.com/mgi/our-research/generative-ai-and-the-future-of-work-in-america; the census copy of 16 November 2026 was used, the page did not answer the census project's script on 28 December 2026) |
| Census score before | 2 of 6: method described in detail; no code or data published |
| Census score after | 3 of 6: code written from the report and the technical appendix it cites, tested on made-up files; mark "our code, never run on the authors' data" |
| Date | 28 December 2026 |
| Done by | Claude Opus 5.5, under the census project's improvement protocol |
| Cost | 5.90 dollars at API list prices: 2.68 for the searches, the code and its checks and 3.22 for the second check and this repository |

## 1. Summary
The report states that automation could take over 21.5 percent of US work hours by 2030 without generative AI and 29.5 percent with it (midpoint scenario, Exhibit E2), but publishes no code and none of the inputs of its model. This repository adds Python code that runs the authors' adoption model twice, once with the capability timelines and solution development times from before generative AI and once with those updated by the 2023 expert survey, and reports the two shares and the gap for the early, late and midpoint scenarios, overall and by occupational category. The new score means that the method can now be run as code, but the code has never seen the authors' inputs, so 21.5 and 29.5 percent are not computed.

## 2. What the authors published
The report, with a methodology brief (printed pages 63 to 65). For the scenarios it points to "The economic potential of generative AI" (McKinsey & Company, June 2023), whose technical appendix (printed pages 58 to 60) describes how the generative AI update was made, and through it to the appendix of "A future that works" (January 2017). No code, no data, no result file by occupation or activity, no capability timelines.
Places searched: at intake (18 November 2026), the report and its web page (no link to data or code), GitHub, Zenodo, OSF and Harvard Dataverse by title (none). On 28 December 2026: GitHub repositories by title and by method (none); DataCite by title (none). The web page's "Appendix PDF" slot was empty in the census copy of 16 November 2026; the live page did not answer the census project's script on 28 December 2026, so it was not checked again.

## 3. What was improved
The step that adds generative AI, as code (folder `code/`, file `genai.py`). The cited appendix says that experts in generative AI were surveyed and that, from their answers, the years at which each capability reaches each level of performance were updated for 11 named capabilities (printed page 58), and that solution development times were also updated from expert interviews (printed page 59). The rest of the model is the earlier one. The code therefore takes the earlier timelines, replaces the years of each capability and level that the update names (only those 11 capabilities may appear; an update with no earlier counterpart stops the run), swaps in the updated development times, and runs the same adoption model on both sets, from the same base year and with the same occupations and wages.

The adoption model itself is the code of the improvement of "Jobs lost, jobs gained" (repository https://github.com/fhoces/improve-1860-jobs-lost-jobs-gained-automation-code), reused unchanged with credit (`code/adoption.py`), which in turn reuses the code of the improvement of "A future that works" (https://github.com/fhoces/improve-438-future-that-works-automation-code, `code/potential_438.py`). Its steps are technical feasibility, solution development, cost against wages, Bass adoption to 2030, and the share of hours weighted by employment. The midpoint is the average of the early and late scenarios (Exhibit E2, note 1), and totals are weighted by 2022 employment in each occupation (note 2).

Added for this report: the base year 2022 (wage growth from 2022 to 2030 in the cited appendix, page 59; employment of 2022 in this report, page 64), the two variants and their gap, and the shares by the 17 occupational categories of Exhibit E2 when a map of occupations to categories is given. The made-up input files and their generator are in `test/`.

## 4. How it was checked
The builder ran the checks below; a second agent then wrote its own version of the update step from the two reports, ran it with the reused adoption code on the same made-up files and got the same shares and gap to four decimals (gap 0.5988 points). Results are in `out/checks.txt`, 22 of 22 passed.
- A toy case of two occupations and two activities, one needing a language capability that the update brings forward and one physical activity that it does not touch, worked by hand in the test file: the code agrees to 1e-9 for both variants in the early, late and midpoint scenarios, for the gap, and for the category share.
- The toy case had no wage growth, and its update did not reach 2030 in the late scenario, so an error in wage growth or an update written only into the early scenario passed every check at first (the second check found this). Two more toy cases are now worked by hand: one with wage growth of 3 percent in the United States and 5 percent in the other country, one whose update brings the late scenario forward before 2030.
- The midpoint step on values the report prints: the average of 3.7 and 55.3 percent (the range in note 4, printed page 5) is 29.5; with the gaps of 15 and 1 points labelled in Exhibit 7 (printed page 33) the range without generative AI is 2.7 to 40.3, whose average is 21.5. These numbers are in the test file only, never in the code. This is a check of the reading of the midpoint and of the printed numbers against each other, not of the code beyond one average.
- Seven planted errors each make a toy case fail: the update written into the wrong scenario, the update leaking into the variant without generative AI, the updated development times used without generative AI, categories weighted by number of occupations instead of employment, the update written into the early scenario only, the US wage path counted from 2016 (the base year of the reused code), and US wage growth left out. Three more errors planted at the second check (the country wage path counted from 2016, every country growing at the US rate, and the update matched on capability without its level) also fail.
- The run stops when the update names a capability outside the 11, has a level with no earlier row, has a blank year, or repeats a row; a run leaves the earlier timelines unchanged.
- An update equal to the earlier timelines, with unchanged development times, gives a gap of exactly zero on the full-size made-up files (817 occupations, 2,000 activities, 108 past solutions, 47 countries).
- On those files, where the made-up update only moves years earlier, the share with generative AI is at least the share without it in every scenario, and the employment-weighted mean of the 17 category shares equals the overall share.
- A run from a clean copy makes the same made-up files and the same outputs.
The reused adoption code was also checked in its own repository (toy cases by hand, with and without wage growth, and planted errors). No check compares the code with the printed 21.5 or 29.5 percent: no real inputs exist.

## 5. What it does not do
It does not compute 21.5 or 29.5 percent, or any number of the report: the capability ratings, the 2017 and 2023 timelines, the development times, the wages of 47 countries and the map to categories are held by the authors. It does not model how the expert answers became one early and one late year per capability and level (the cited Exhibit 6, printed page 35, draws a range of expert estimates; the method is not stated). It does not rebuild the report's other results (occupational transitions, the effects of federal investment and other trends). The drawn positions of the early-scenario dots in Exhibit 7 do not match the printed range; the test uses the printed text and labels.

## 6. Choices the paper does not state
Every switch is in `code/settings.json` with its place in the reports, and listed in `out/choices.tsv`.
- Base year 2022 (the report, printed page 63: "our analysis focuses on 2022 to 2030"; wage growth from 2022 in the cited appendix). Alternatives: 2023, the year the cited Exhibit 7 marks as today; 2021, the activity and occupation mix of the cited scenarios with generative AI (note to its Exhibit 8) and the start of the time axis in Exhibit 7 of this report. On the made-up files the midpoint gap is 1.17 points at 2021, 0.60 at 2022 and 0.24 at 2023: the choice matters.
- The variant without generative AI is the earlier model run again from the same base year, not the earlier report's own run from 2016. Exhibit 7 (printed page 33) draws all four curves from the same start in 2021, the text speaks of hours "currently worked", and 21.5 percent differs from the 23 percent printed for 2030 in "Jobs lost, jobs gained".
- Updated solution development times used (alternative: unchanged in both variants; midpoint gap on made-up files 0.14 points instead of 0.60).
- Both variants share the base year, the occupation mix and the wages; only the timelines and development times differ.
- All choices of the reused adoption model keep their defaults (cost range ends by scenario, cost decline from the solution year, Bass parameters solved from the printed 50 and 90 percent adoption times, highest US wage of an activity); see the report of the "Jobs lost, jobs gained" improvement.
- Scaling employment to the household survey total (printed page 64) is one factor for all occupations and does not change any share: not built.

## 7. How to get the data
- Detailed work activities and their frequencies: O*NET, public, https://www.onetcenter.org/database.html. The release the authors used is not stated.
- Employment and mean hourly wage by occupation: US Bureau of Labor Statistics, Occupational Employment Statistics, national, May 2022, https://www.bls.gov/oes/tables.htm (the site refuses scripts; download in a browser).
- Ratings of activities on 18 capabilities, today's capability levels, the 2017 and 2023 capability timelines, development times of past and updated solutions, wages of 47 countries to 2030, and the map of occupations to the 17 categories: held by the authors, not published.
Nothing was obtained from the authors. The repository holds no data.

## 8. How to run it
Python 3 with pandas, numpy and scipy. From `improved/`:

    python3 test/make_fake.py inputs/made-up        # the ten made-up input files (seed 33)
    python3 code/run_all.py inputs/made-up          # both variants; writes out/result.txt, out/by_category.csv, out/choices.tsv
    python3 test/test_build.py inputs/made-up       # toy case by hand, printed midpoints, guards, planted errors, full-size run

With real files in a folder of the same layout (country wage growth in a column named wage_cagr_2022_2030), the second command runs on them.

## 9. Files
- `improved/code/`: `genai.py` (the generative AI update, the two variants, categories), `run_all.py` (one command), `settings.json` (every switch with its place), `adoption.py` and `potential_438.py` (reused unchanged).
- `improved/test/`: `make_fake.py` (made-up files), `make_fake_1860.py` and `make_fake_438.py` (reused generators), `test_build.py`.
- `improved/out/`: results on made-up files, `checks.txt`, `choices.tsv`.
- `improved/inputs/SOURCES.tsv`: each input, where the real one is held, and the hash of each made-up file.
- `improved/README.md`: a pointer to this report and the folders.
