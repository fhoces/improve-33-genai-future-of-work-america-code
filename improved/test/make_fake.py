"""Made-up input files shaped like the real ones. Seven files come from the generator of row 1860 (make_fake_1860.py,
which calls row 438's); the 18 capability columns get the names of the 18 capabilities, the base year moves to 2022, and
there are 47 countries. Three new files: the 2023 update of the timelines of the 11 capabilities named by the survey, the
updated solution development times, and a map of occupations to the 17 categories of Exhibit E2. Every value is random.
usage: python3 test/make_fake.py <out folder> [seed]"""
import json, os, subprocess, sys
import numpy as np
import pandas as pd

out = sys.argv[1]
seed = int(sys.argv[2]) if len(sys.argv) > 2 else 33
here = os.path.dirname(os.path.abspath(__file__))
subprocess.run([sys.executable, os.path.join(here, "make_fake_1860.py"), out, str(seed)], check=True)
rng = np.random.default_rng(seed + 2)
genai = json.load(open(os.path.join(here, "..", "code", "settings.json")))["genai_capabilities"]

# names of the 18 capabilities (A future that works, Exhibit A1); the four hardware names were set by row 1860's generator
names = {f"cap_{i:02d}": n for i, n in enumerate(
    ["natural_language_understanding", "natural_language_generation", "social_emotional_reasoning", "social_emotional_output",
     "social_emotional_sensing", "coordination_multiple_agents", "generating_novel_patterns", "creativity",
     "logical_reasoning_problem_solving", "output_articulation_display", "retrieving_information", "recognizing_known_patterns",
     "optimization_planning", "navigation"], start=5)}
p = lambda f: os.path.join(out, f)
ac = pd.read_csv(p("activity_capability.csv"), dtype={"DWA ID": str}).rename(columns=names)
ac.to_csv(p("activity_capability.csv"), index=False)
for f in ["capability_tech_level.csv", "capability_progression.csv"]:
    t = pd.read_csv(p(f))
    t["capability"] = t["capability"].replace(names)
    t.to_csv(p(f), index=False)
for f in ["solutions.csv"]:
    t = pd.read_csv(p(f))
    for c in ["capability_1", "capability_2", "capability_3"]:
        t[c] = t[c].replace(names)
    t.to_csv(p(f), index=False)

# the 2017 view: the 11 capabilities of the survey at most at level 1 (row 4, p. 35: natural-language understanding was to
# reach median human performance only in 2027); timelines redrawn as in row 1860's generator, a row for every level above
# today's; some are reached before 2022, which counts as reached at the base year
tl = pd.read_csv(p("capability_tech_level.csv"))
tl.loc[tl["capability"].isin(genai), "level_today"] = np.minimum(tl.loc[tl["capability"].isin(genai), "level_today"], 1)
tl.to_csv(p("capability_tech_level.csv"), index=False)
rows = []
for _, r in tl.iterrows():
    y = 2016
    for lev in range(int(r["level_today"]) + 1, 4):
        y += int(rng.integers(2, 12))
        rows.append((r["capability"], lev, y, y + int(rng.integers(5, 25))))
prog = pd.DataFrame(rows, columns=["capability", "level", "year_earliest", "year_latest"])
prog.to_csv(p("capability_progression.csv"), index=False)
up = prog[prog["capability"].isin(genai)].copy()
up = up[rng.random(len(up)) < 0.8]                      # most rows of the 11 capabilities move, some do not
up["year_earliest"] = up["year_earliest"] - rng.integers(0, 9, len(up))
span = (up["year_latest"] - up["year_earliest"]).clip(lower=1)
up["year_latest"] = up["year_earliest"] + np.maximum(1, (span * rng.uniform(0.4, 0.9, len(up))).round()).astype(int)
up["year_latest"] = np.minimum(up["year_latest"], prog.loc[up.index, "year_latest"])   # the range compresses (row 4, p. 36)
up.to_csv(p("genai_capability_update.csv"), index=False)

sols = pd.read_csv(p("solutions.csv"))
uses = sols[["capability_1", "capability_2", "capability_3"]].isin(genai).any(axis=1)
sg = sols.copy()
sg.loc[uses, "years_to_launch"] = np.maximum(1, sg.loc[uses, "years_to_launch"] - rng.integers(0, 3, uses.sum()))
sg.to_csv(p("solutions_genai.csv"), index=False)

# 47 countries, the United States at level 1, growth 2022 to 2030
cn = ["United States"] + [f"Country {i:02d}" for i in range(1, 47)]
pd.DataFrame({"country": cn, "wage_level_vs_us": np.r_[1.0, rng.uniform(0.04, 1.25, 46).round(3)],
              "wage_cagr_2022_2030": np.r_[0.021, rng.uniform(0.005, 0.06, 46).round(4)]}).to_csv(p("country_wages.csv"), index=False)

# 17 categories of Exhibit E2, uneven sizes
cats = ["STEM professionals", "Education and workforce training", "Creatives and arts management", "Business and legal professionals",
        "Managers", "Community services", "Office support", "Health professionals", "Builders", "Property maintenance",
        "Customer service and sales", "Food services", "Transportation services", "Mechanical installation and repair",
        "Production work", "Health aides, technicians, and wellness", "Agriculture"]
emp = pd.read_csv(p("occupation_employment.csv"), dtype={"OCC_CODE": str})
pr = rng.dirichlet(np.full(len(cats), 2.0))
pd.DataFrame({"OCC_CODE": emp["OCC_CODE"], "category": rng.choice(cats, size=len(emp), p=pr)}).to_csv(p("occupation_category.csv"), index=False)
print(f"plus {len(up)} update rows of {len(prog)}, {int(uses.sum())} solutions with updated times, {len(cn)} countries, {len(cats)} categories")
