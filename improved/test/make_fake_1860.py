# Copied unchanged from the improvement of "Jobs lost, jobs gained" (census row 1860), test/make_fake.py.
"""Made-up input files shaped like the real ones. The four files of row 438 come from its generator (copied as
make_fake_438.py); four capability columns are renamed to the hardware capabilities of the settings, so that the
hardware rule has something to find. Three new files: capability timelines, about 100 historical solutions, 46
countries' wage levels. Every value is random.
usage: python3 test/make_fake.py <out folder> [seed]"""
import os, subprocess, sys
import numpy as np
import pandas as pd

out = sys.argv[1]
seed = int(sys.argv[2]) if len(sys.argv) > 2 else 1860
here = os.path.dirname(os.path.abspath(__file__))
subprocess.run([sys.executable, os.path.join(here, "make_fake_438.py"), out, str(seed)], check=True)
rng = np.random.default_rng(seed + 1)

hw = {"cap_01": "sensory_perception", "cap_02": "fine_motor_skills", "cap_03": "gross_motor_skills", "cap_04": "mobility"}
ac = pd.read_csv(os.path.join(out, "activity_capability.csv"), dtype={"DWA ID": str}).rename(columns=hw)
ac.to_csv(os.path.join(out, "activity_capability.csv"), index=False)
tl = pd.read_csv(os.path.join(out, "capability_tech_level.csv"))
tl["capability"] = tl["capability"].replace(hw)
tl.to_csv(os.path.join(out, "capability_tech_level.csv"), index=False)

# timelines: a row for every level above today's
rows = []
for _, r in tl.iterrows():
    y = 2016
    for lev in range(int(r["level_today"]) + 1, 4):
        y += int(rng.integers(2, 12))
        rows.append((r["capability"], lev, y, y + int(rng.integers(5, 25))))
pd.DataFrame(rows, columns=["capability", "level", "year_earliest", "year_latest"]).to_csv(
    os.path.join(out, "capability_progression.csv"), index=False)

# about 100 historical solutions, one to three capabilities each; every capability appears at least once
caps = list(tl["capability"])
sols = []
for i in range(108):
    k = 1 + (rng.random() < 0.6) + (rng.random() < 0.4)
    c = list(rng.choice(caps, size=k, replace=False))
    if i < len(caps):
        c[0] = caps[i]
    c = list(dict.fromkeys(c)) + [None] * 3
    sols.append((f"solution {i + 1:03d}", int(rng.integers(1, 16)), c[0], c[1], c[2]))
pd.DataFrame(sols, columns=["solution", "years_to_launch", "capability_1", "capability_2", "capability_3"]).to_csv(
    os.path.join(out, "solutions.csv"), index=False)

# 46 countries, the United States at level 1
names = ["United States"] + [f"Country {i:02d}" for i in range(1, 46)]
lev = np.r_[1.0, rng.uniform(0.04, 1.25, 45).round(3)]
cagr = np.r_[0.0195, rng.uniform(0.005, 0.06, 45).round(4)]
pd.DataFrame({"country": names, "wage_level_vs_us": lev, "wage_cagr_2016_2030": cagr}).to_csv(
    os.path.join(out, "country_wages.csv"), index=False)
print(f"plus {len(rows)} timeline rows, {len(sols)} solutions, {len(names)} countries")
