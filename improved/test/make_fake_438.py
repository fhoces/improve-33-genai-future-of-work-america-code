# Copied from the improvement of row 438 (test/make_fake.py); used here unchanged for its four files.
"""Made-up input files shaped like the real ones (O*NET 2014 activities and frequency scores, the authors'
capability ratings, today's technology levels, BLS national employment). Every value is random.
usage: python3 test/make_fake.py <out folder> [seed]"""
import os, sys
import numpy as np
import pandas as pd

out = sys.argv[1]
rng = np.random.default_rng(int(sys.argv[2]) if len(sys.argv) > 2 else 438)
os.makedirs(out, exist_ok=True)

# about 800 O*NET-SOC codes; some SOC codes carry several O*NET codes (.00, .01, ...), as in O*NET
socs = sorted({f"{rng.integers(11, 54)}-{rng.integers(1000, 9999)}" for _ in range(700)})
onet = []
for s in socs:
    k = 1 + (rng.random() < 0.12) + (rng.random() < 0.04)
    onet += [f"{s}.{j:02d}" for j in range(k)]
# about 2,000 detailed work activities with O*NET-style ids
acts = sorted({f"4.A.{rng.integers(1, 5)}.{'abcd'[rng.integers(0, 4)]}.{rng.integers(1, 12)}.I{rng.integers(1, 40):02d}.D{rng.integers(1, 9):02d}"
               for _ in range(2300)})[:2000]
rows = []
for o in onet:
    for a in rng.choice(acts, size=rng.integers(12, 40), replace=False):
        f = round(float(np.clip(rng.normal(4.6, 1.0), 1, 7)), 2)
        rows.append((o, a, np.nan if rng.random() < 0.03 else f))
pd.DataFrame(rows, columns=["O*NET-SOC Code", "DWA ID", "Frequency"]).to_csv(os.path.join(out, "occupation_activity.csv"), index=False)

caps = [f"cap_{i:02d}" for i in range(1, 19)]
r = rng.choice([0, 1, 2, 3], size=(len(acts), 18), p=[0.7, 0.15, 0.1, 0.05])
pd.concat([pd.DataFrame({"DWA ID": acts}), pd.DataFrame(r, columns=caps)], axis=1).to_csv(
    os.path.join(out, "activity_capability.csv"), index=False)
pd.DataFrame({"capability": caps, "level_today": rng.choice([1, 2, 3], size=18, p=[0.3, 0.5, 0.2])}).to_csv(
    os.path.join(out, "capability_tech_level.csv"), index=False)
pd.DataFrame({"OCC_CODE": socs, "TOT_EMP": rng.lognormal(10.5, 1.3, len(socs)).round(-1),
              "H_MEAN": rng.lognormal(3.1, 0.4, len(socs)).round(2)}).to_csv(
    os.path.join(out, "occupation_employment.csv"), index=False)
print(f"made-up files in {out}: {len(onet)} O*NET codes, {len(socs)} SOC codes, {len(acts)} activities, {len(rows)} pairs")
