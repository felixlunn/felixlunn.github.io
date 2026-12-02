"""Justice statistics by police force area, council and youth justice service for the FOI Policing/Justice tab, as
ready-made datasets.

* Crown Court backlog by police force area (MoJ criminal court statistics, from 2016): open cases at the end of each
  year and in the latest quarter, by offence group, and cases received and completed each year.
* Adult proven reoffending by council (Ministry of Justice proven reoffending geographical data, yearly cohorts from
  2014): the share of adult offenders who reoffend within a year, and reoffences per reoffender. The MoJ publishes
  it on the council boundaries of 2019, so councils since merged (e.g. Aylesbury Vale, Allerdale) are added into the
  council that replaced them.
* Youth justice by youth justice service (Youth Justice Board local level open data, from 2014/15, and the MoJ's
  child proven reoffending by service): children cautioned or sentenced, proven offences by children, custodial
  sentences, and the share of children who reoffend within a year.
"""

from __future__ import annotations

import io
import logging
import re
import zipfile
from collections import defaultdict

import pandas as pd
import requests

from .. import govuk
from ..ods import read_ods
from .foi_geo.council_layers import norm
from .foi_police_stats import series_dataset

log = logging.getLogger(__name__)

SOURCE_URL = "https://www.gov.uk/government/collections/criminal-court-statistics"
REOFFENDING = "/government/collections/proven-reoffending-statistics"
YOUTH_JUSTICE = "/government/collections/youth-justice-statistics"

# Councils merged since 2019 -> the council that replaced them (proven reoffending uses the 2019 boundaries).
FORMER_COUNCILS = {
    **dict.fromkeys(["Allerdale", "Carlisle", "Copeland"], "Cumberland"),
    **dict.fromkeys(["Barrow-in-Furness", "Eden", "South Lakeland"], "Westmorland and Furness"),
    **dict.fromkeys(["Aylesbury Vale", "Chiltern", "South Bucks", "Wycombe"], "Buckinghamshire"),
    **dict.fromkeys(["Bournemouth", "Christchurch", "Poole"], "Bournemouth, Christchurch and Poole"),
    **dict.fromkeys(["East Dorset", "North Dorset", "Purbeck", "West Dorset", "Weymouth and Portland"], "Dorset"),
    **dict.fromkeys(["Corby", "East Northamptonshire", "Kettering", "Wellingborough"], "North Northamptonshire"),
    **dict.fromkeys(["Daventry", "Northampton", "South Northamptonshire"], "West Northamptonshire"),
    **dict.fromkeys(["Craven", "Hambleton", "Harrogate", "Richmondshire", "Ryedale", "Scarborough", "Selby"], "North Yorkshire"),
    **dict.fromkeys(["Mendip", "Sedgemoor", "South Somerset", "Taunton Deane", "West Somerset", "Somerset West and Taunton"], "Somerset"),
    **dict.fromkeys(["Forest Heath", "St Edmundsbury"], "West Suffolk"),
    **dict.fromkeys(["Suffolk Coastal", "Waveney"], "East Suffolk"),
    "Shepway": "Folkestone and Hythe",
}


def area_index(ref: dict, layer: str) -> dict[str, str]:
    """Normalised name (and alias) -> area code, for a reference layer."""
    out = {}
    for a in ref["layers"].get(layer, {}).get("areas", []):
        for n in [a["name"], *a.get("aliases", [])]:
            out.setdefault(norm(n), a["code"])
    return out


def names(ref: dict, layer: str) -> dict[str, str]:
    return {a["code"]: a["name"] for a in ref["layers"].get(layer, {}).get("areas", [])}


def latest_attachment(s: requests.Session, collection: str, title: re.Pattern, prefer: str | None = None) -> dict:
    """The newest release in a collection with an attachment whose title matches (releases whose title contains
    ``prefer`` first)."""
    docs = sorted(govuk.documents(s, collection), key=lambda d: (prefer is not None and prefer in d.get("title", ""),
                                                                 d.get("public_updated_at", "")), reverse=True)
    for d in docs[:8]:
        for a in govuk.attachments(s, d["base_path"]):
            if title.search(a.get("title", "")) and a.get("url", "").startswith("http"):
                return {**a, "page": govuk.SITE + d["base_path"]}
    raise LookupError(f"No attachment matching {title.pattern} in {collection}")

# --- Proven reoffending --------------------------------------------------------------------------------------------

def reoffending_totals(t: pd.DataFrame, category: str, who: str, index: dict[str, str], former: dict[str, str] | None = None) -> dict:
    """{(area code, year): [offenders, reoffenders, reoffences]} from the geographical data, for one level ("LTLA total",
    "YOT total") and Adult or Child; areas named in ``former`` are added into their successor."""
    former = {norm(k): norm(v) for k, v in (former or {}).items()}
    t = t[(t["Category"] == category) & (t["Adult / Child"] == who)]
    out: dict = defaultdict(lambda: [0.0, 0.0, 0.0])
    unmatched = set()
    for row in t.itertuples(index=False):
        name = norm(row[3])
        code = index.get(former.get(name, name))
        m = re.search(r"(\d{4})\D*$", str(row[0]))
        if not code or not m:
            unmatched.add(row[3])
            continue
        v = out[(code, m.group(1))]
        for i, col in enumerate(("offenders", "reoffenders", "reoffences")):
            x = pd.to_numeric(getattr(row, col), errors="coerce")
            v[i] += 0 if pd.isna(x) else float(x)
    if unmatched:
        log.info("Proven reoffending %s %s: not matched: %s", category, who, sorted(map(str, unmatched))[:20])
    return dict(out)


def load_reoffending_table(s: requests.Session) -> pd.DataFrame:
    # The October to December release has calendar-year cohorts (January to December).
    a = latest_attachment(s, REOFFENDING, re.compile(r"CSV format of (the )?data tool", re.I), prefer="October to December")
    z = zipfile.ZipFile(io.BytesIO(s.get(a["url"], timeout=300).content))
    name = next(n for n in z.namelist() if n.lower().endswith(".csv"))
    t = pd.read_csv(z.open(name), low_memory=False)[["Cohort", "Category", "Adult / Child", "Geography", "offenders", "reoffenders", "reoffences"]]
    t.attrs["source_url"] = a["page"]
    return t


def adult_reoffending(t: pd.DataFrame, ref: dict, as_of: str) -> dict | None:
    page = t.attrs.get("source_url", govuk.SITE + REOFFENDING)
    totals = reoffending_totals(t, "LTLA total", "Adult", area_index(ref, "council"), FORMER_COUNCILS)
    data: dict = defaultdict(dict)
    for key, (off, reoff, reoffences) in totals.items():
        if off:
            data["rate"][key] = reoff * 100 / off
            data["offenders"][key] = off
        if reoff:
            data["per_reoffender"][key] = reoffences / reoff
    series = [{"key": "rate", "label": "Adults reoffending within a year (%)", "unit": "percent", "direction": "higher_worse"},
              {"key": "offenders", "label": "Adult offenders in the year", "unit": "count", "direction": "neutral"},
              {"key": "per_reoffender", "label": "Reoffences per adult reoffender", "unit": "rate", "direction": "higher_worse"}]
    notes = ("Ministry of Justice proven reoffending statistics: adults cautioned, convicted or released from custody in each "
             "calendar year, by the council they live in, and the share who committed a proven reoffence within a year. "
             "Published on 2019 council boundaries; councils merged since are added into their successor. Small councils "
             "have few offenders, so their rates move more from year to year.")
    d = series_dataset("reoffending", "Adult reoffending by council (MoJ)", "Ministry of Justice", notes, series, data,
                       names(ref, "council"), as_of, "MoJ", page)
    if d:
        d.update({"id": "justice-reoffending", "geography": "council"})
    return d

# --- Youth justice -------------------------------------------------------------------------------------------------

def yjb_totals(table: pd.DataFrame, value: str, index: dict[str, str], where=None) -> dict:
    """{(service code, "2024/25"): total} from a Youth Justice Board open data table."""
    t = table if where is None else table[where(table)]
    out: dict = defaultdict(float)
    for fy, yjs, v in zip(t["Financial_Year"], t["YJS"], pd.to_numeric(t[value], errors="coerce")):
        code = index.get(norm(yjs))
        m = re.match(r"(\d{4})-(\d{2})", str(fy))
        if code and m and pd.notna(v):
            out[(code, f"{m.group(1)}/{m.group(2)}")] += float(v)
    return dict(out)


def yjb_tables(s: requests.Session) -> dict[str, pd.DataFrame]:
    a = latest_attachment(s, YOUTH_JUSTICE, re.compile(r"Local level open data", re.I))
    z = zipfile.ZipFile(io.BytesIO(s.get(a["url"], timeout=300).content))
    out = {}
    for n in z.namelist():
        if not n.lower().endswith(".ods"):
            continue
        raw = read_ods(z.read(n), only={"Data"}).get("Data")
        if raw is None or raw.empty:
            continue
        t = raw.iloc[1:].copy()
        t.columns = [str(c).strip() for c in raw.iloc[0]]
        t.attrs["source_url"] = a["page"]
        out[n.split("_")[0].lower()] = t  # children, offence, outcome
    return out


def youth_justice(tables: dict[str, pd.DataFrame], reoffending: pd.DataFrame | None, ref: dict, as_of: str) -> dict | None:
    page = next((t.attrs["source_url"] for t in tables.values() if "source_url" in t.attrs), govuk.SITE + YOUTH_JUSTICE)
    index = area_index(ref, "youth_justice")
    data: dict = {}
    if reoffending is not None:
        totals = reoffending_totals(reoffending, "YOT total", "Child", index)
        data["reoffending"] = {k: r * 100 / o for k, (o, r, _) in totals.items() if o}
    if "children" in tables:
        data["children"] = yjb_totals(tables["children"], "Number_Children", index)
    if "offence" in tables:
        data["offences"] = yjb_totals(tables["offence"], "Number_Offences", index)
    if "outcome" in tables:
        t = tables["outcome"]
        value = next(c for c in t.columns if c.startswith("Number_"))
        data["custody"] = yjb_totals(t, value, index, where=lambda x: x["Caution_or_sentence_tier"].astype(str).str.strip() == "Custody")
    series = [{"key": "reoffending", "label": "Children reoffending within a year (%)", "unit": "percent", "direction": "higher_worse"},
              {"key": "children", "label": "Children cautioned or sentenced", "unit": "count", "direction": "higher_worse"},
              {"key": "offences", "label": "Proven offences by children", "unit": "count", "direction": "higher_worse"},
              {"key": "custody", "label": "Custodial sentences given to children", "unit": "count", "direction": "higher_worse"}]
    notes = ("Youth Justice Board local level open data (children cautioned or sentenced, proven offences and sentences, by "
             "the youth justice service supervising them, each financial year) and Ministry of Justice proven reoffending "
             "(children cautioned, convicted or released from custody each calendar year who reoffended within a year). "
             "Counts are small in many areas, so year-to-year changes can be large.")
    d = series_dataset("youth-justice", "Youth justice by service (YJB, MoJ)", "Youth Justice Board", notes, series, data,
                       names(ref, "youth_justice"), as_of, "YJB", page)
    if d:
        d.update({"id": "justice-youth", "geography": "yjs"})
    return d

# --- Crown Court backlog -------------------------------------------------------------------------------------------

# The court data's areas -> police force areas. London's areas add up to the Met and City of London; the South Wales
# area covers South Wales, Gwent and Dyfed-Powys. Counts go on the first force; the rate per 1,000 (over the
# combined residents) on all of them.
SHARED_AREAS = {"london": ["E23000001", "E23000034"], "south wales": ["W15000003", "W15000002", "W15000004"]}
CC_OFFENCES = [("violence", "01: Violence against the person", "violence"), ("sexual", "02: Sexual offences", "sexual offence"),
               ("rape", "02: Sexual offences - Adult Rape|02: Sexual offences - Child Rape", "rape (adult and child)")]


def quarter_label(year, quarter) -> tuple[int, int]:
    q = int(re.sub(r"\D", "", str(quarter)) or 0)
    return int(float(year)), q


def crown_court_dataset(df: pd.DataFrame, ref: dict, as_of: str, source_url: str | None = None) -> dict | None:
    """Crown Court open cases, receipts and disposals by police force area: open cases at the end of each calendar
    year and in the latest quarter, receipts and disposals in each full year."""
    from .courts import area_key
    from .foi_police_stats import force_index, norm as force_norm
    idx = force_index(ref)
    pop = {a["code"]: a.get("population") or 0 for a in ref["layers"]["police"]["areas"]}
    d = df[df["lcjb_area"].astype(str).str.contains("LCJB")].copy()
    d["area"] = d["lcjb_area"].astype(str).map(area_key)
    yq = [quarter_label(y, q) for y, q in zip(d["year"], d["quarter"])]
    d["y"], d["q"] = [a for a, _ in yq], [b for _, b in yq]
    latest = max(zip(d["y"], d["q"]))
    full_years = sorted({y for y in d["y"].unique() if (d[d["y"] == y]["q"].max() == 4)})

    def codes(area: str) -> list[str]:
        shared = SHARED_AREAS.get(area)
        if shared:
            return shared
        code = idx.get(force_norm(area))
        return [code] if code else []

    data: dict = defaultdict(dict)

    def put(key: str, area: str, period: str, v: float, rate: bool = False):
        cs = codes(area)
        if not cs:
            return
        if rate:
            p = sum(pop.get(c, 0) for c in cs)
            for c in cs:
                if p:
                    data[key][(c, period)] = v * 1000 / p
        else:
            data[key][(cs[0], period)] = v

    rdos = d["rdos"].astype(str)
    offence = d["offence_group"].astype(str)
    allo = offence.str.startswith("00")
    snapshots = [(y, 4, str(y)) for y in full_years] + ([(latest[0], latest[1], f"{latest[0]} Q{latest[1]}")] if latest[1] != 4 else [])
    for y, q, label in snapshots:
        at = (d["y"] == y) & (d["q"] == q) & rdos.str.contains("Open")
        for area, v in d[at & allo].groupby("area")["value"].sum().items():
            put("open", area, label, v)
            put("per_1k", area, label, v, rate=True)
        for key, pat, _ in CC_OFFENCES:
            sel = offence.str.fullmatch(pat.replace("(", r"\(").replace(")", r"\)"))
            for area, v in d[at & sel].groupby("area")["value"].sum().items():
                put(f"open_{key}", area, label, v)
    for y in full_years:
        for key, word in (("receipts", "Receipts"), ("disposals", "Disposals")):
            sel = (d["y"] == y) & rdos.str.contains(word) & allo
            for area, v in d[sel].groupby("area")["value"].sum().items():
                put(key, area, str(y), v)
    series = [{"key": "per_1k", "label": "Open Crown Court cases per 1,000 residents", "unit": "rate", "direction": "higher_worse"},
              {"key": "open", "label": "Open Crown Court cases", "unit": "count", "direction": "higher_worse"},
              *({"key": f"open_{k}", "label": f"Open {lab} cases", "unit": "count", "direction": "higher_worse"} for k, _, lab in CC_OFFENCES),
              {"key": "receipts", "label": "New Crown Court cases in the year", "unit": "count", "direction": "neutral"},
              {"key": "disposals", "label": "Crown Court cases completed in the year", "unit": "count", "direction": "higher_better"}]
    notes = ("Ministry of Justice criminal court statistics: Crown Court cases waiting to be dealt with (open) at the end of "
             "each year and in the latest quarter, and cases received and completed each year, by the criminal justice "
             "area the court is in. Those areas follow police force areas, except that London's add up to the Met and City "
             "of London and one South Wales area covers South Wales, Gwent and Dyfed-Powys: their counts are shown on the "
             "Met and South Wales, and the rate per 1,000 residents on every force they cover.")
    ds = series_dataset("crown-court", "Crown Court backlog by area (MoJ)", "Ministry of Justice", notes, series, data,
                        {a["code"]: a["name"] for a in ref["layers"]["police"]["areas"]}, as_of, "MoJ",
                        source_url or "https://www.gov.uk/government/collections/criminal-court-statistics")
    if ds:
        ds["id"] = "justice-crown-court"
    return ds


def load_crown_court(s: requests.Session, ref: dict, as_of: str) -> dict | None:
    from .courts import find_tool_page, read_pivot_cache
    url, _, page = find_tool_page(s)
    r = s.get(url, timeout=300)
    r.raise_for_status()
    return crown_court_dataset(read_pivot_cache(r.content), ref, as_of, page)

# --- All -----------------------------------------------------------------------------------------------------------

def load_justice(s: requests.Session, ref: dict, as_of: str) -> tuple[list[dict], list[str]]:
    """The datasets that loaded, and a problem line for each that didn't."""
    sets, problems = [], []
    try:
        d = load_crown_court(s, ref, as_of)
        sets.append(d) if d else problems.append("Crown Court backlog: too few areas")
    except Exception as exc:  # noqa: BLE001
        log.exception("Crown Court backlog failed")
        problems.append(f"Crown Court backlog: {str(exc)[:150]}")
    if "council" not in ref["layers"] or "youth_justice" not in ref["layers"]:
        return sets, problems + ["no council or youth justice areas in the FOI reference"]
    reoff = None
    try:
        reoff = load_reoffending_table(s)
        d = adult_reoffending(reoff, ref, as_of)
        sets.append(d) if d else problems.append("adult reoffending: too few councils")
    except Exception as exc:  # noqa: BLE001
        log.exception("Proven reoffending failed")
        problems.append(f"adult reoffending: {str(exc)[:150]}")
    try:
        d = youth_justice(yjb_tables(s), reoff, ref, as_of)
        sets.append(d) if d else problems.append("youth justice: too few services")
    except Exception as exc:  # noqa: BLE001
        log.exception("Youth justice failed")
        problems.append(f"youth justice: {str(exc)[:150]}")
    return sets, problems


def demo_justice(ref: dict, rng) -> list[dict]:
    """SYNTHETIC reoffending and youth justice datasets for the demo build."""
    data_c: dict = defaultdict(dict)
    for a in ref["layers"]["council"]["areas"]:
        base = rng.uniform(18, 38)
        for y in range(2014, 2025):
            data_c["rate"][(a["code"], str(y))] = base + rng.normal(0, 2)
            data_c["offenders"][(a["code"], str(y))] = float(rng.integers(150, 3000))
    series = [{"key": "rate", "label": "Adults reoffending within a year (%)", "unit": "percent", "direction": "higher_worse"},
              {"key": "offenders", "label": "Adult offenders in the year", "unit": "count", "direction": "neutral"}]
    out = []
    d = series_dataset("reoffending", "Adult reoffending by council (MoJ)", "Ministry of Justice", "SYNTHETIC demo data.", series, data_c,
                       names(ref, "council"), "2026-11-01", "MoJ", govuk.SITE + REOFFENDING)
    if d:
        out.append({**d, "id": "justice-reoffending", "geography": "council"})
    data_y: dict = defaultdict(dict)
    for a in ref["layers"]["youth_justice"]["areas"]:
        for y in range(2014, 2025):
            data_y["reoffending"][(a["code"], str(y))] = rng.uniform(20, 50)
            data_y["children"][(a["code"], f"{y}/{str(y + 1)[2:]}")] = float(rng.integers(10, 400))
    series = [{"key": "reoffending", "label": "Children reoffending within a year (%)", "unit": "percent", "direction": "higher_worse"},
              {"key": "children", "label": "Children cautioned or sentenced", "unit": "count", "direction": "higher_worse"}]
    d = series_dataset("youth-justice", "Youth justice by service (YJB, MoJ)", "Youth Justice Board", "SYNTHETIC demo data.", series, data_y,
                       names(ref, "youth_justice"), "2026-11-01", "YJB", govuk.SITE + YOUTH_JUSTICE)
    if d:
        out.append({**d, "id": "justice-youth", "geography": "yjs"})
    return out
