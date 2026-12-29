# Copied unchanged from the improvement of "A future that works" (census row 438),
# https://github.com/fhoces/improve-438-future-that-works-automation-code, code/automation_share.py.
"""Technical automation potential, employee weighted, as described in the technical appendix of
"A future that works" (McKinsey Global Institute, 2017). Our code, never run on the authors' data."""
import pandas as pd

OCC, ACT, FREQ = "O*NET-SOC Code", "DWA ID", "Frequency"


class InputError(Exception):
    pass


def hours_per_activity(oa, p, H, missing):
    """S1, S2: hours of each activity within its occupation, f^p scaled so an occupation sums to H."""
    oa = oa.copy()
    blank = int(oa[FREQ].isna().sum())
    if missing == "drop":
        oa = oa[oa[FREQ].notna()]
    elif missing == "floor":
        oa[FREQ] = oa[FREQ].fillna(1.0)
    else:
        raise InputError(f"missing_frequency: unknown option {missing}")
    if ((oa[FREQ] < 1) | (oa[FREQ] > 7)).any():
        raise InputError("Frequency outside 1 to 7")
    w = oa[FREQ] ** p
    oa["hours"] = H * w / w.groupby(oa[OCC]).transform("sum")
    return oa, blank


def automatable(ratings, tech, rule):
    """S3: 1 when every capability's required level is at or below today's level."""
    caps = list(tech["capability"])
    missing = [c for c in caps if c not in ratings.columns]
    if missing:
        raise InputError(f"capabilities with no rating column: {missing}")
    if ratings[caps].isna().any().any():
        raise InputError("an activity has a blank capability rating")
    ok = ratings[caps].le(tech.set_index("capability")["level_today"].reindex(caps).values, axis=1)
    if rule == "all":
        flag = ok.all(axis=1)
    else:
        raise InputError(f"automatable_rule: unknown option {rule}")
    return pd.Series(flag.astype(int).values, index=ratings[ACT], name="auto")


def employment_by_onet(oa_codes, emp, split, allow_unmatched):
    """S4: SOC employment and wage to O*NET-SOC codes by the first 7 characters."""
    codes = pd.DataFrame({OCC: sorted(set(oa_codes))})
    codes["soc"] = codes[OCC].str[:7]
    emp = emp.rename(columns={"OCC_CODE": "soc"})
    m = codes.merge(emp[["soc", "TOT_EMP", "H_MEAN"]], on="soc", how="outer", indicator=True)
    no_emp = m.loc[m["_merge"] == "left_only", OCC].tolist()
    no_act = m.loc[m["_merge"] == "right_only", "soc"].tolist()
    if (no_emp or no_act) and not allow_unmatched:
        raise InputError(f"unmatched codes: {len(no_emp)} O*NET codes without employment, "
                         f"{len(no_act)} SOC codes without activities (first: {(no_emp + no_act)[:3]})")
    m = m[m["_merge"] == "both"].drop(columns="_merge")
    n = m.groupby("soc")[OCC].transform("count")
    if split == "equal":
        m["emp"] = m["TOT_EMP"] / n
    elif split == "first":
        m["emp"] = m["TOT_EMP"].where(~m.duplicated("soc"), 0.0)
    else:
        raise InputError(f"split_employment: unknown option {split}")
    return m[[OCC, "soc", "emp", "H_MEAN"]], {"onet_without_employment": len(no_emp), "soc_without_activities": len(no_act)}


def potential(oa, ratings, tech, emp, s):
    oa, blank = hours_per_activity(oa, s["time_exponent"], s["hours_per_year"], s["missing_frequency"])
    auto = automatable(ratings, tech, s["automatable_rule"])
    unrated = sorted(set(oa[ACT]) - set(auto.index))
    if unrated:
        raise InputError(f"{len(unrated)} activities have no ratings (first: {unrated[:3]})")
    oa["auto"] = oa[ACT].map(auto)
    occ = oa.assign(auto_hours=oa["hours"] * oa["auto"]).groupby(OCC).agg(
        hours=("hours", "sum"), auto_hours=("auto_hours", "sum")).reset_index()
    e, counts = employment_by_onet(occ[OCC], emp, s["split_employment"], s["allow_unmatched"])
    occ = occ.merge(e, on=OCC, how="inner")
    share = (occ["emp"] * occ["auto_hours"]).sum() / (occ["emp"] * occ["hours"]).sum()
    wages = (occ["emp"] * occ["auto_hours"] * occ["H_MEAN"]).sum()
    occ["occ_share"] = occ["auto_hours"] / occ["hours"]
    return {"share": share, "wages": wages, "occupations": len(occ), "activities": oa[ACT].nunique(),
            "automatable_activities": int(auto.sum()), "blank_frequency_rows": blank, **counts}, occ
