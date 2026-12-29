"""One command: python3 code/run_all.py <inputs folder> [<out folder>] [<settings file>]"""
import json, os, sys
import pandas as pd

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
from genai import run, InputError  # noqa: E402

FILES = ["occupation_activity.csv", "activity_capability.csv", "capability_tech_level.csv", "occupation_employment.csv",
         "capability_progression.csv", "solutions.csv", "country_wages.csv", "genai_capability_update.csv", "solutions_genai.csv"]
OPTIONAL = "occupation_category.csv"
TYPES = {"O*NET-SOC Code": str, "DWA ID": str, "OCC_CODE": str}
GROWTH = ("wage_cagr_2022_2030", "wage_cagr_2016_2030")  # the reused code's column name; it uses base_year, not the name


def load(inp):
    missing = [f for f in FILES if not os.path.exists(os.path.join(inp, f))]
    if missing:
        sys.exit(f"STOP: input files missing in {inp}: {missing}")
    t = {f: pd.read_csv(os.path.join(inp, f), dtype=TYPES) for f in FILES}
    w = t["country_wages.csv"]
    if GROWTH[0] not in w.columns:
        sys.exit(f"STOP: country_wages.csv needs the column {GROWTH[0]}")
    t["country_wages.csv"] = w.rename(columns={GROWTH[0]: GROWTH[1]})
    c = os.path.join(inp, OPTIONAL)
    cat = pd.read_csv(c, dtype=TYPES) if os.path.exists(c) else None
    return [t[f] for f in FILES], cat


def main(inp, out, settings):
    s = json.load(open(settings))
    tabs, cat = load(inp)
    oa, ratings, tech, emp, prog, sols, wages, update, sols_genai = tabs
    try:
        res, gap, cats = run(oa, ratings, tech, emp, prog, sols, wages, update, sols_genai, s, cat)
    except InputError as e:
        sys.exit(f"STOP: {e}")
    os.makedirs(out, exist_ok=True)
    y = s["target_year"]
    with open(os.path.join(out, "result.txt"), "w") as f:
        f.write(f"share of US work hours automated by {y}, weighted by {s['base_year']} employment\n")
        f.write("scenario\twithout_genai\twith_genai\tgap_points\n")
        for k in ["earliest", "latest", "midpoint"]:
            f.write(f"{k}\t{res['without'][k]['share']:.6f}\t{res['with'][k]['share']:.6f}\t{100 * gap[k]:.4f}\n")
        for v in ["without", "with"]:
            for k in ["earliest", "latest"]:
                r = res[v][k]
                f.write(f"{v} genai, {k}: activities with a solution by {y}: {r['activities_solution_by_target']}; "
                        f"occupation-activity pairs economically feasible: {r['pairs_feasible_by_target']} of {r['pairs']}\n")
        for k, v in res["without"]["_counts"].items():
            f.write(f"{k}: {v}\n")
    if cats:
        t = pd.concat({v: cats[v] for v in ["without", "with"]}, axis=1)
        t.columns = [f"{a}_{b}" for a, b in t.columns]
        t["gap_midpoint_points"] = 100 * (t["with_midpoint"] - t["without_midpoint"])
        t.sort_values("gap_midpoint_points", ascending=False).to_csv(os.path.join(out, "by_category.csv"), float_format="%.6f")
    with open(os.path.join(out, "choices.tsv"), "w") as f:
        f.write("switch\tvalue\tplace\n")
        for k, v in s.items():
            if not k.startswith("_"):
                f.write(f"{k}\t{json.dumps(v)}\t{s['_places'][k]}\n")
        for k, (v, place) in s.get("_fixed", {}).items():
            f.write(f"{k}\t{v}\t{place}\n")
    print(open(os.path.join(out, "result.txt")).read(), end="")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("usage: python3 code/run_all.py <inputs folder> [<out folder>] [<settings file>]")
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else os.path.join(here, "..", "out"),
         sys.argv[3] if len(sys.argv) > 3 else os.path.join(here, "settings.json"))
