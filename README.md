# Improvement of "Generative AI and the future of work in America" (McKinsey Global Institute, 2023)

Report by Kweilin Ellingrud, Saurabh Sanghvi, Gurneet Singh Dandona, Anu Madgavkar, Michael Chui, Olivia White and Paige Hasebe, July 2023.

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code, written by the census
project from this report and from the technical appendix of "The economic potential of generative AI" (June 2023) that it cites for its
scenarios. The code replaces the capability timelines and solution development times of the earlier automation model with those updated by the
2023 expert survey, and runs the same adoption model with and without the update, to the share of US work hours automated by 2030 in the early,
late and midpoint scenarios (21.5 percent without generative AI and 29.5 percent with it, at the midpoint, in the report). The code is tested on
made-up files only: it was never run on the authors' data. It reuses unchanged, with credit, the code of the improvement of "Jobs lost, jobs
gained" (https://github.com/fhoces/improve-1860-jobs-lost-jobs-gained-automation-code), which itself reuses that of "A future that works"
(https://github.com/fhoces/improve-438-future-that-works-automation-code). Everything is in `improved/`. It holds none of the authors' materials
and no input data.

## Where to get the original materials

- **The report**: https://www.mckinsey.com/mgi/our-research/generative-ai-and-the-future-of-work-in-america. The authors published no code and no
  data file. Section 2 of the report lists the places searched.
- **"The economic potential of generative AI" and its technical appendix** (how the 2023 update was made):
  https://www.mckinsey.com/capabilities/mckinsey-digital/our-insights/the-economic-potential-of-generative-ai-the-next-productivity-frontier.
- **"A future that works" and its technical appendix** (the method of the adoption model):
  https://www.mckinsey.com/featured-insights/mckinsey-global-institute/harnessing-automation-for-a-future-that-works.
- **O*NET** detailed work activities and their frequencies, public: https://www.onetcenter.org/database.html. The release the authors used is not
  stated.
- **Employment and mean hourly wage by occupation**: US Bureau of Labor Statistics, Occupational Employment Statistics, national, May 2022,
  https://www.bls.gov/oes/tables.htm (the site refuses scripts; download in a browser).
- **Ratings of activities on 18 capabilities, today's capability levels, the 2017 and 2023 years at which each capability reaches each level, the
  development times of past and updated solutions, wages of 47 countries to 2030, and the map of occupations to the 17 categories**: held by the
  authors, not published.

## Running

Python 3 with pandas, numpy and scipy. From `improved/`:

    python3 test/make_fake.py inputs/made-up        # the ten made-up input files (seed 33)
    python3 code/run_all.py inputs/made-up          # both variants; writes out/
    python3 test/test_build.py inputs/made-up       # toy cases worked by hand, printed midpoints, guards, planted errors, full-size run
