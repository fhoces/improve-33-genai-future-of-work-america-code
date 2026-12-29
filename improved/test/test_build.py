"""Tests of the build (log/frozen.txt, T1 to T7). Writes out/checks.txt.
usage: python3 test/test_build.py <full-size made-up inputs folder>"""
import copy, filecmp, importlib, json, math, os, shutil, subprocess, sys, tempfile
import pandas as pd
from scipy.optimize import fsolve

here = os.path.dirname(os.path.abspath(__file__))
root = os.path.join(here, "..")
code = os.path.join(root, "code")
S0 = json.load(open(os.path.join(code, "settings.json")))
tempfile.tempdir = os.path.join(root, ".tmp")
os.makedirs(tempfile.tempdir, exist_ok=True)
lines, failed = [], []


def check(name, ok, detail):
    lines.append(f"{'PASSED' if ok else 'FAILED'}\t{name}\t{detail}")
    if not ok:
        failed.append(name)


def load_module(plant=None):
    """Import genai.py from a temporary copy, with one planted error (old, new) when given."""
    d = tempfile.mkdtemp()
    for f in ["genai.py", "adoption.py", "potential_438.py"]:
        shutil.copy(os.path.join(code, f), d)
    if plant:
        f, old, new = plant if len(plant) == 3 else ("genai.py", *plant)
        p = os.path.join(d, f)
        t = open(p).read()
        assert t.count(old) == 1, f"planted text not found once: {old[:40]}"
        open(p, "w").write(t.replace(old, new))
    sys.path.insert(0, d)
    for m in ["genai", "adoption", "potential_438"]:
        sys.modules.pop(m, None)
    mod = importlib.import_module("genai")
    sys.path.remove(d)
    return mod


# ---------- T1: toy case worked by hand ----------
OCC, ACT = "O*NET-SOC Code", "DWA ID"
NLU, SEN = "natural_language_understanding", "sensory_perception"
toy = dict(
    oa=pd.DataFrame({OCC: ["11-1011.00"] * 2 + ["13-2011.00"] * 2, ACT: ["a1", "a2", "a1", "a2"], "Frequency": [5.0] * 4}),
    ratings=pd.DataFrame({ACT: ["a1", "a2"], SEN: [0, 1], NLU: [2, 0]}),
    tech=pd.DataFrame({"capability": [SEN, NLU], "level_today": [1, 1]}),
    emp=pd.DataFrame({"OCC_CODE": ["11-1011", "13-2011"], "TOT_EMP": [100.0, 300.0], "H_MEAN": [40.0, 20.0]}),
    prog=pd.DataFrame({"capability": [NLU], "level": [2], "year_earliest": [2028], "year_latest": [2045]}),
    sols=pd.DataFrame({"solution": ["s1", "s2", "s3"], "years_to_launch": [2, 4, 3], "capability_1": [NLU, NLU, SEN],
                       "capability_2": [None] * 3, "capability_3": [None] * 3}),
    wages=pd.DataFrame({"country": ["United States", "Country A"], "wage_level_vs_us": [1.0, 1.5], "wage_cagr_2016_2030": [0.0, 0.0]}),
    update=pd.DataFrame({"capability": [NLU], "level": [2], "year_earliest": [2022], "year_latest": [2030]}),
)
toy["sols_genai"] = toy["sols"].assign(years_to_launch=[1, 3, 3])
toy_cat = pd.DataFrame({"OCC_CODE": ["11-1011", "13-2011"], "category": ["C", "C"]})
ST = copy.deepcopy(S0)
ST["hardware_capabilities"] = [SEN]
ST["genai_capabilities"] = [NLU, SEN]


def F_hand(t, t50, t90):
    """Bass curve with p, q found by solving F(t50)=0.5, F(t90)=0.9 directly (not the code's route)."""
    F = lambda t, p, q: (1 - math.exp(-(p + q) * t)) / (1 + q / p * math.exp(-(p + q) * t))
    p, q = fsolve(lambda v: [F(t50, *v) - 0.5, F(t90, *v) - 0.9], [0.01, 0.3], xtol=1e-12)
    return F(t, p, q) if t >= 0 else 0.0


# By hand, base year 2022. Development times: NLU solutions {2, 4} -> 2.5 / 3.5 (25th / 75th); with generative AI {1, 3} ->
# 1.5 / 2.5; sensory {3} -> 3 in both. a1 needs NLU level 2 (software); a2 needs sensory level 1, met today (hardware).
# Without: a1 T = 2028 (early) / 2045 (late): S = 2030.5 / 2048.5, nothing by 2030. a2: T = 2022, S = 2025 in both.
#   Early: a2 cost 0.2 x 40 x 1.5 = 12, below both wages: E = 2025, F = F_e(5) = 0.5. Share = 0.5 x 0.5 = 0.25.
#   Late: a2 cost 0.7 x 60 = 42, above both wages, falls 16 percent a year: E = 2025 + ln(w/42)/ln(0.84).
# With: a1 T = 2022 (early) / 2030 (late): S = 2023.5 / 2032.5. Early software cost 0: E = 2023.5, F = F_e(6.5). a2 unchanged.
# Each activity has 1,040 hours (two equal frequencies). Total hours 400 x 2,080.
Fe = lambda t: F_hand(t, 5, 8)
Fl = lambda t: F_hand(t, 16, 28)
E1 = 2025 + math.log(40 / 42) / math.log(0.84)
E2 = 2025 + math.log(20 / 42) / math.log(0.84)
late = (100 * 1040 * Fl(2030 - E1) + 300 * 1040 * Fl(2030 - E2)) / (400 * 2080)
hand = {"without": {"earliest": 0.25, "latest": late}, "with": {"earliest": 0.25 + 0.5 * Fe(6.5), "latest": late}}
for v in hand:
    hand[v]["midpoint"] = (hand[v]["earliest"] + hand[v]["latest"]) / 2
hand_gap = {k: hand["with"][k] - hand["without"][k] for k in ["earliest", "latest", "midpoint"]}


def toy_run(mod, s=ST, **kw):
    t = {**toy, **kw}
    return mod.run(t["oa"], t["ratings"], t["tech"], t["emp"], t["prog"], t["sols"], t["wages"], t["update"], t["sols_genai"], s, toy_cat)


def toy_matches(mod):
    res, gap, cats = toy_run(mod)
    ok = all(abs(res[v][k]["share"] - hand[v][k]) < 1e-9 for v in hand for k in hand[v])
    ok &= all(abs(gap[k] - hand_gap[k]) < 1e-9 for k in gap)
    ok &= all(abs(cats[v].loc["C", "midpoint"] - hand[v]["midpoint"]) < 1e-9 for v in hand)
    return ok, res, gap


mod = load_module()
ok, res, gap = toy_matches(mod)
check("T1 toy case by hand", ok,
      "; ".join(f"{v} {k} {res[v][k]['share']:.6f} vs {hand[v][k]:.6f}" for v in hand for k in hand[v])
      + f"; gap midpoint {gap['midpoint']:.6f} vs {hand_gap['midpoint']:.6f}; category C midpoint equals the total")

# ---------- T1b and T1c (added at the second check) ----------
# T1b: the toy with wage growth, US 3 and Country A 5 percent a year from the base year 2022. Activity a2 (hardware, S = 2025):
#   initial cost = share x 40 (highest US wage of a2) x 1.5 x 1.05^3 (Country A, the highest at 2025), falling 16 percent a year
#   from 2025; wage of occupation j = w_j x 1.03^(t - 2022). E_j = 2025 if cost <= wage at 2025, else the year where they cross,
#   found here by bisection on cost minus wage (not the code's closed form). a1 as in T1 (software, early cost 0).
# T1c: the toy of T1 with the update's late year for a1 at 2024 instead of 2030: with generative AI, late a1 T = 2024,
#   S = 2024 + 2.5 (75th percentile of {1, 3}) = 2026.5; cost 0.2 x 40 x 1.5 = 12, below both wages: E = 2026.5, F_l(3.5).
from scipy.optimize import brentq  # noqa: E402
G_US, G_A = 0.03, 0.05
wages_g = toy["wages"].assign(wage_cagr_2016_2030=[G_US, G_A])


def E_hand(share, w):
    cost = lambda t: share * 40 * 1.5 * (1 + G_A) ** 3 * 0.84 ** (t - 2025)
    wage = lambda t: w * (1 + G_US) ** (t - 2022)
    return 2025.0 if cost(2025) <= wage(2025) else brentq(lambda t: cost(t) - wage(t), 2025, 2200, xtol=1e-12)


def a2_share(share, F):
    return (100 * 1040 * F(2030 - E_hand(share, 40)) + 300 * 1040 * F(2030 - E_hand(share, 20))) / (400 * 2080)


hand_b = {"without": {"earliest": a2_share(0.2, Fe), "latest": a2_share(0.7, Fl)}}
hand_b["with"] = {"earliest": hand_b["without"]["earliest"] + 0.5 * Fe(6.5), "latest": hand_b["without"]["latest"]}
hand_c = {"without": dict(hand["without"]), "with": {"earliest": hand["with"]["earliest"], "latest": late + 0.5 * Fl(3.5)}}
for h in (hand_b, hand_c):
    for v in h:
        h[v]["midpoint"] = (h[v]["earliest"] + h[v]["latest"]) / 2


def toy_bc_match(mod):
    rb, _, _ = toy_run(mod, wages=wages_g)
    rc, _, _ = toy_run(mod, update=toy["update"].assign(year_latest=[2024]))
    ok_b = all(abs(rb[v][k]["share"] - hand_b[v][k]) < 1e-9 for v in hand_b for k in hand_b[v])
    ok_c = all(abs(rc[v][k]["share"] - hand_c[v][k]) < 1e-9 for v in hand_c for k in hand_c[v])
    return ok_b, ok_c, rb, rc


ok_b, ok_c, rb, rc = toy_bc_match(mod)
check("T1b toy with wage growth (US 3, Country A 5 percent a year), by hand", ok_b,
      "; ".join(f"{v} {k} {rb[v][k]['share']:.6f} vs {hand_b[v][k]:.6f}" for v in hand_b for k in hand_b[v]))
check("T1c toy whose update reaches 2030 in the late scenario, by hand", ok_c,
      "; ".join(f"{v} {k} {rc[v][k]['share']:.6f} vs {hand_c[v][k]:.6f}" for v in hand_c for k in hand_c[v]))

# ---------- T2: the midpoint step on values the paper prints (test only, never in code/) ----------
m_with = mod.midpoint(3.7, 55.3, ST["midpoint_rule"])
m_without = mod.midpoint(3.7 - 1, 55.3 - 15, ST["midpoint_rule"])
check("T2 midpoint on printed range 3.7 to 55.3", round(m_with, 1) == 29.5, f"{m_with:.2f} vs printed 29.5")
check("T2 midpoint without, printed range less the labels 15 and 1", round(m_without, 1) == 21.5, f"{m_without:.2f} vs printed 21.5")

# ---------- T3: guards ----------
def stops(**kw):
    try:
        toy_run(mod, **kw)
        return False
    except mod.InputError:
        return True


check("T3 update names a capability outside the survey's list", stops(update=toy["update"].assign(capability="mobility")), "stops")
check("T3 update row with no 2017 row", stops(update=toy["update"].assign(level=3)), "stops")
check("T3 update row with a blank year", stops(update=toy["update"].assign(year_latest=float("nan"))), "stops")
check("T3 update repeats a row", stops(update=pd.concat([toy["update"]] * 2)), "stops")
check("T3 the toy's progression is unchanged after a run", toy["prog"].loc[0, "year_earliest"] == 2028, "2028 kept")

# ---------- T4: planted errors must fail ----------
plants = {
    "(a) update written into the wrong scenario column":
        ('out.update(update.set_index(KEY)[YEARS])', 'out.update(update.set_index(KEY)[YEARS[::-1]].set_axis(YEARS, axis=1))'),
    "(b) overlay leaks into the variant without generative AI":
        ('{"without": (prog, sols)', '{"without": (overlay(prog, update, s["genai_capabilities"]), sols)'),
    "(c) updated solution times used without generative AI":
        ('{"without": (prog, sols)', '{"without": (prog, sg)'),
    "(d) categories weighted by occupation count, not employment":
        ('w=detail["emp"] * detail["hours"]', 'w=detail["hours"]'),
    "(e) update written into the early column only (added at the second check)":
        ("    return out.reset_index()", '    out["year_latest"] = prog.set_index(KEY)["year_latest"]\n    return out.reset_index()'),
    "(f) US wage path counted from 2016, the base of the reused code (added at the second check)":
        ("adoption.py", 'wage_S = w0 * (1 + g_us) ** (d["S"].to_numpy() - base)', 'wage_S = w0 * (1 + g_us) ** (d["S"].to_numpy() - 2016)'),
    "(g) US wage growth left out (added at the second check)":
        ("adoption.py", 'g_us = float(us["wage_cagr_2016_2030"].iloc[0])', "g_us = 0.0"),
}
for name, pl in plants.items():
    m = load_module(pl)
    try:
        caught = not (toy_matches(m)[0] and all(toy_bc_match(m)[:2]))
    except Exception as e:  # a stop also counts as caught
        caught = True
    check(f"T4 planted {name}", caught, "caught" if caught else "NOT caught")

# ---------- T5 to T7: full-size made-up files ----------
if len(sys.argv) > 1:
    inp = os.path.abspath(sys.argv[1])
    sys.path.insert(0, code)
    import run_all  # noqa: E402
    tabs, cat = run_all.load(inp)
    oa, ratings, tech, emp, prog, sols, wages, update, sols_genai = tabs
    mod = load_module()
    res, gap, cats = mod.run(*tabs, S0, cat)
    noop = prog[prog["capability"].isin(S0["genai_capabilities"])]
    r0, g0, _ = mod.run(oa, ratings, tech, emp, prog, sols, wages, noop, sols, S0, None)
    check("T5 no-op update gives a gap of exactly 0", all(g0[k] == 0 for k in g0), str({k: g0[k] for k in g0}))
    moves_earlier = (update.set_index(["capability", "level"])[["year_earliest", "year_latest"]]
                     <= prog.set_index(["capability", "level"]).loc[update.set_index(["capability", "level"]).index,
                                                                   ["year_earliest", "year_latest"]]).all().all()
    shorter = (sols_genai["years_to_launch"] <= sols["years_to_launch"]).all()
    ge = all(res["with"][k]["share"] >= res["without"][k]["share"] - 1e-12 for k in ["earliest", "latest", "midpoint"])
    check("T6 with >= without in every scenario (made-up update only moves years earlier)", moves_earlier and shorter and ge,
          "; ".join(f"{k} {res['without'][k]['share']:.6f} -> {res['with'][k]['share']:.6f}" for k in ["earliest", "latest", "midpoint"]))
    w = emp.merge(cat, on="OCC_CODE").groupby("category")["TOT_EMP"].sum()
    for v in ["without", "with"]:
        mean = (cats[v]["midpoint"] * w).sum() / w.sum()
        check(f"T6 employment-weighted mean of category shares = all sectors ({v})", abs(mean - res[v]["midpoint"]["share"]) < 1e-12,
              f"{mean:.9f} vs {res[v]['midpoint']['share']:.9f}")
    # T7: a clean copy in mktemp -d gives identical outputs
    d = subprocess.run(["mktemp", "-d"], capture_output=True, text=True).stdout.strip()
    shutil.copytree(code, os.path.join(d, "code"), ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(os.path.join(here), os.path.join(d, "test"), ignore=shutil.ignore_patterns("__pycache__"))
    subprocess.run([sys.executable, "test/make_fake.py", "inputs/made-up"], cwd=d, check=True, capture_output=True)
    subprocess.run([sys.executable, "code/run_all.py", "inputs/made-up", "out"], cwd=d, check=True, capture_output=True)
    same_in = all(filecmp.cmp(os.path.join(inp, f), os.path.join(d, "inputs/made-up", f), shallow=False) for f in os.listdir(inp))
    same_out = all(filecmp.cmp(os.path.join(root, "out", f), os.path.join(d, "out", f), shallow=False)
                   for f in ["result.txt", "by_category.csv", "choices.tsv"])
    check("T7 clean copy: same made-up files and same outputs", same_in and same_out, f"inputs {same_in}, outputs {same_out}")
    shutil.rmtree(d)

with open(os.path.join(root, "out", "checks.txt"), "w") as f:
    f.write("\n".join(lines) + "\n")
print("\n".join(lines))
print(f"{len(lines) - len(failed)} of {len(lines)} passed")
sys.exit(1 if failed else 0)
