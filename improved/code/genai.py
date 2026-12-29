"""Share of US work hours automated by 2030 with and without generative AI, early, late and midpoint scenarios, as described
in "Generative AI and the future of work in America" (McKinsey Global Institute, July 2023) and the technical appendix of
"The economic potential of generative AI" (McKinsey & Company, June 2023). Our code, never run on the authors' data.
Steps G0 to G5 are those of log/frozen.txt. The adoption model itself is the reused code of row 1860 (adoption.py)."""
import pandas as pd

from adoption import chain, midpoint, InputError

KEY = ["capability", "level"]
YEARS = ["year_earliest", "year_latest"]


# G0: the timelines of the variant with generative AI
def overlay(prog, update, genai_caps):
    """The 2023 years replace the 2017 years of the same capability and level. Returns a new table; prog is not changed."""
    for c in KEY + YEARS:
        if c not in update.columns:
            raise InputError(f"genai_capability_update.csv lacks column {c}")
    if update[YEARS].isna().any().any():
        raise InputError("genai_capability_update.csv has a blank year")
    if update.duplicated(KEY).any():
        raise InputError("genai_capability_update.csv repeats a capability and level")
    bad = sorted(set(update["capability"]) - set(genai_caps))
    if bad:
        raise InputError(f"update names capabilities outside the 11 of the survey: {bad[:3]}")
    m = update[KEY].merge(prog[KEY], on=KEY, how="left", indicator=True)
    orphan = m.loc[m["_merge"] == "left_only", KEY]
    if len(orphan):
        raise InputError(f"update rows with no 2017 row: {orphan.values.tolist()[:3]}")
    out = prog.set_index(KEY).copy()
    out.update(update.set_index(KEY)[YEARS])
    return out.reset_index()


def variants(prog, sols, update, sols_genai, s):
    if s["genai_solution_times"] == "file":
        sg = sols_genai
    elif s["genai_solution_times"] == "unchanged":
        sg = sols
    else:
        raise InputError(f"genai_solution_times: unknown option {s['genai_solution_times']}")
    return {"without": (prog, sols), "with": (overlay(prog, update, s["genai_capabilities"]), sg)}


# G5: shares by category, weighted by employment
def by_category(detail, cat):
    """detail: the pairs table of one scenario (O*NET code, emp, hours, adopted). cat: OCC_CODE, category."""
    d = detail.assign(soc=detail["O*NET-SOC Code"].str[:7], w=detail["emp"] * detail["hours"])
    d = d.assign(auto=d["w"] * d["adopted"]).merge(cat.rename(columns={"OCC_CODE": "soc"}), on="soc", how="left")
    if d["category"].isna().any():
        raise InputError(f"{d.loc[d['category'].isna(), 'soc'].nunique()} occupations have no category")
    g = d.groupby("category")[["w", "auto"]].sum()
    return g["auto"] / g["w"]


def run(oa, ratings, tech, emp, prog, sols, wages, update, sols_genai, s, cat=None):
    for c in s["genai_capabilities"]:
        if c not in tech["capability"].values:
            raise InputError(f"generative AI capability {c} is not among the capabilities")
    res, cats = {}, {}
    for v, (p, so) in variants(prog, sols, update, sols_genai, s).items():
        r, detail = chain(oa, ratings, tech, emp, p, so, wages, s)
        res[v] = r
        if cat is not None:
            e, l = by_category(detail["earliest"], cat), by_category(detail["latest"], cat)
            cats[v] = pd.DataFrame({"earliest": e, "latest": l, "midpoint": midpoint(e, l, s["midpoint_rule"])})
    gap = {k: res["with"][k]["share"] - res["without"][k]["share"] for k in ["earliest", "latest", "midpoint"]}
    return res, gap, cats
