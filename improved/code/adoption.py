# Copied unchanged from the improvement of "Jobs lost, jobs gained" (census row 1860),
# https://github.com/fhoces/improve-1860-jobs-lost-jobs-gained-automation-code, improved/code/adoption.py.
"""Share of US work hours automated by 2030 in the earliest, latest and midpoint adoption scenarios, as described in
"Jobs lost, jobs gained" (McKinsey Global Institute, December 2017) and the technical appendix of "A future that works"
(January 2017). Our code, never run on the authors' data. Steps A1 to A7 are those of log/frozen.txt."""
import math
import numpy as np
import pandas as pd
from scipy.optimize import brentq

from potential_438 import hours_per_activity, employment_by_onet, InputError, OCC, ACT


# A5: Bass diffusion
def bass(t, p, q):
    t = np.asarray(t, dtype=float)
    e = np.exp(-(p + q) * np.clip(t, 0, None))
    return np.where(t >= 0, (1 - e) / (1 + (q / p) * e), 0.0)


def bass_fit(t50, t90):
    """p and q such that F(t50) = 0.5 and F(t90) = 0.9. With r = q/p and s = p + q:
    exp(-s t50) = 1/(2 + r) and exp(-s t90) = 0.1/(1 + 0.9 r)."""
    if not 0 < t50 < t90:
        raise InputError("Bass anchors must satisfy 0 < t50 < t90")
    g = lambda r: t90 * math.log(2 + r) - t50 * math.log(10 * (1 + 0.9 * r))
    r = brentq(g, 1e-9, 1e12)
    s = math.log(2 + r) / t50
    return s / (1 + r), s * r / (1 + r)


# A2: technical feasibility year of each activity
def tech_year(ratings, tech, prog, col, base):
    caps = list(tech["capability"])
    today = tech.set_index("capability")["level_today"]
    prog = prog.set_index(["capability", "level"])[col]
    out = {}
    for _, row in ratings.iterrows():
        y = float(base)
        for c in caps:
            r = row[c]
            if r > today[c]:
                if (c, r) not in prog.index or pd.isna(prog[(c, r)]):
                    raise InputError(f"no timeline for capability {c} at level {r}")
                y = max(y, float(prog[(c, r)]))
        out[row[ACT]] = y
    return pd.Series(out)


# A3: solution development time of each activity
def dev_time(ratings, caps, sols, pct, method):
    cols = [c for c in sols.columns if c.startswith("capability_")]
    long = sols.melt(id_vars=["solution", "years_to_launch"], value_vars=cols, value_name="capability").dropna(subset=["capability"])
    by_cap = long.groupby("capability")["years_to_launch"].apply(lambda v: float(np.percentile(v, pct, method=method)))
    unknown = sorted(set(long["capability"]) - set(caps))
    if unknown:
        raise InputError(f"solutions name capabilities not in the ratings: {unknown[:3]}")
    out = {}
    for _, row in ratings.iterrows():
        need = [c for c in caps if row[c] > 0]
        miss = [c for c in need if c not in by_cap.index]
        if miss:
            raise InputError(f"activity {row[ACT]} needs capabilities with no solution on record: {miss[:3]}")
        out[row[ACT]] = max((by_cap[c] for c in need), default=0.0)
    return pd.Series(out), by_cap


# A7: midpoint of the earliest and latest scenarios
def midpoint(earliest, latest, rule):
    if rule != "average_of_shares":
        raise InputError(f"midpoint_rule: unknown option {rule}")
    return (earliest + latest) / 2


def chain(oa, ratings, tech, emp, prog, sols, wages, s):
    base, target = s["base_year"], s["target_year"]
    p438 = s["potential_438"]
    caps = list(tech["capability"])
    for c in caps:
        if c not in ratings.columns:
            raise InputError(f"capability {c} has no rating column")
    if ratings[caps].isna().any().any():
        raise InputError("an activity has a blank capability rating")
    hw = [c for c in s["hardware_capabilities"] if c in caps]
    if len(hw) != len(s["hardware_capabilities"]):
        raise InputError(f"hardware capabilities not among the capability columns: {set(s['hardware_capabilities']) - set(hw)}")

    # A1: hours per activity and employment (row 438's code)
    oa, blank = hours_per_activity(oa, p438["time_exponent"], p438["hours_per_year"], p438["missing_frequency"])
    unrated = sorted(set(oa[ACT]) - set(ratings[ACT]))
    if unrated:
        raise InputError(f"{len(unrated)} activities have no ratings (first: {unrated[:3]})")
    e, counts = employment_by_onet(oa[OCC].unique(), emp, p438["split_employment"], p438["allow_unmatched"])
    pairs = oa.merge(e, on=OCC, how="inner")

    us = wages.loc[wages["country"] == s["us_country"]]
    if len(us) != 1:
        raise InputError(f"country_wages.csv needs exactly one row for {s['us_country']}")
    g_us = float(us["wage_cagr_2016_2030"].iloc[0])
    lev, gro = wages["wage_level_vs_us"].to_numpy(float), wages["wage_cagr_2016_2030"].to_numpy(float)
    country_max = lambda t: np.max(lev[None, :] * (1 + gro[None, :]) ** (np.asarray(t, float)[:, None] - base), axis=1)

    is_hw = ratings.set_index(ACT)[hw].gt(0).any(axis=1)
    feasible_today = ratings.set_index(ACT)[caps].le(tech.set_index("capability")["level_today"].reindex(caps).values, axis=1).all(axis=1)
    if s["activity_wage_within_us"] == "max":
        act_wage = pairs.groupby(ACT)["H_MEAN"].max()
    elif s["activity_wage_within_us"] == "employment_mean":
        act_wage = pairs.assign(x=pairs["H_MEAN"] * pairs["emp"]).groupby(ACT)["x"].sum() / pairs.groupby(ACT)["emp"].sum()
    else:
        raise InputError(f"activity_wage_within_us: unknown option {s['activity_wage_within_us']}")

    res, detail = {}, {}
    for name, sc in s["scenarios"].items():
        T = tech_year(ratings, tech, prog, sc["timeline_column"], base)
        D, by_cap = dev_time(ratings, caps, sols, sc["dev_percentile"], s["percentile_method"])
        if s["earliest_dev_zero_if_feasible_today"] and name == "earliest":
            D = D.where(~feasible_today.reindex(D.index), 0.0)
        S = T + D
        # A4: economic feasibility
        if s["cost_share_rule"] == "scenario_ends":
            sh_hw, sh_sw = sc["hardware_cost_share"], sc["software_cost_share"]
        elif s["cost_share_rule"] == "range_middle":
            v = list(s["scenarios"].values())
            sh_hw = sum(x["hardware_cost_share"] for x in v) / len(v)
            sh_sw = sum(x["software_cost_share"] for x in v) / len(v)
        else:
            raise InputError(f"cost_share_rule: unknown option {s['cost_share_rule']}")
        d = pairs[[OCC, ACT, "hours", "emp", "H_MEAN"]].copy()
        d["S"] = d[ACT].map(S)
        d["hw"] = d[ACT].map(is_hw)
        share = np.where(d["hw"], sh_hw, sh_sw)
        dec = np.where(d["hw"], s["cost_decline_hardware"], s["cost_decline_software"])
        if s["cost_decline_start"] == "solution_year":
            t0 = d["S"].to_numpy()
        elif s["cost_decline_start"] == "base_year":
            t0 = np.full(len(d), float(base))
        else:
            raise InputError(f"cost_decline_start: unknown option {s['cost_decline_start']}")
        c0 = share * d[ACT].map(act_wage).to_numpy() * country_max(t0)
        cost_S = c0 * (1 - dec) ** (d["S"].to_numpy() - t0)
        w0 = d["H_MEAN"].to_numpy(float)
        wage_S = w0 * (1 + g_us) ** (d["S"].to_numpy() - base)
        denom = np.log(1 + g_us) - np.log(1 - dec)
        with np.errstate(divide="ignore", invalid="ignore"):
            cross = (np.log(c0) - np.log(w0) - t0 * np.log(1 - dec) + base * np.log(1 + g_us)) / denom
        E = np.where(cost_S <= wage_S, d["S"].to_numpy(), np.where(denom > 0, np.maximum(cross, d["S"].to_numpy()), np.inf))
        d["E"] = E
        # A5: adoption by the target year
        if s["adoption_curve"] == "bass":
            p, q = bass_fit(sc["bass_t50"], sc["bass_t90"])
            F = np.where(np.isfinite(E), bass(target - np.where(np.isfinite(E), E, 0), p, q), 0.0)
        elif s["adoption_curve"] == "instant":
            p, q = float("nan"), float("nan")
            F = np.where(E <= target, 1.0, 0.0)
        else:
            raise InputError(f"adoption_curve: unknown option {s['adoption_curve']}")
        d["adopted"] = s["adoption_ceiling"] * F
        # A6: employee-weighted share of hours
        tot = (d.groupby(OCC)["hours"].sum() * e.set_index(OCC)["emp"]).sum()
        share_auto = (d["emp"] * d["hours"] * d["adopted"]).sum() / tot
        res[name] = {"share": share_auto, "p": p, "q": q,
                     "activities_solution_by_target": int((S <= target).sum()),
                     "pairs_feasible_by_target": int((E <= target).sum()), "pairs": len(d)}
        detail[name] = d
    res["midpoint"] = {"share": midpoint(res["earliest"]["share"], res["latest"]["share"], s["midpoint_rule"])}
    res["_counts"] = {"occupations": e[OCC].nunique(), "activities": oa[ACT].nunique(), "blank_frequency_rows": blank,
                      "hardware_activities": int(is_hw.sum()), "feasible_today_activities": int(feasible_today.sum()), **counts}
    return res, detail
