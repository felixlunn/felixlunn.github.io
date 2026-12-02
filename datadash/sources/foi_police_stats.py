"""Official statistics by police force for the FOI Policing tab, as ready-made datasets beside the police.uk crime data.

Five datasets, each with a column per year so the FOI pages show trends and % change (England and Wales forces,
matched by ONS police force area code, or by name where a table has none):

* Police workforce (Home Office open data, 31 March each year from 2007): officers, PCSOs, police staff and
  designated officers, full-time equivalent.
* Charge rates (Home Office crime outcomes open data, from 2015/16): the share of crimes recorded in the year that
  were charged or summonsed, for all crime and the main offence groups, and the share closed with no suspect.
* Police council tax precept (MHCLG council tax levels, England): the police share of a Band D bill. Welsh precepts
  are set separately and aren't included; the Met's is the police part of the GLA precept.
* Domestic abuse (ONS domestic abuse data tool, from year ending March 2019): domestic abuse-related crimes and
  incidents per 1,000 people, and the share of domestic abuse crimes charged.
* Police misconduct (Home Office police misconduct statistics, from year ending March 2021): officers and staff
  referred to misconduct proceedings, per 1,000 officers, and complaints.
"""

from __future__ import annotations

import io
import logging
import re
import tempfile
import time
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd
import requests

from .. import govuk
from ..ods import read_ods
from .foi_police import _dataset

log = logging.getLogger(__name__)

SOURCE_URL = "https://www.gov.uk/government/collections/policing-statistics"
WORKFORCE = "/government/statistics/police-workforce-open-data-tables"
OUTCOMES = "/government/statistical-data-sets/police-recorded-crime-and-outcomes-open-data-tables"
MISCONDUCT = "/government/collections/police-misconduct-statistics"
PRECEPT = "/government/statistics/council-tax-levels-set-by-local-authorities-in-england-{y}-to-{y1}"
DOMESTIC_ABUSE = "https://www.ons.gov.uk/peoplepopulationandcommunity/crimeandjustice/datasets/domesticabuseinenglandandwalesdatatool"
OUTCOME_YEARS = 10
PRECEPT_YEARS = 10

# --- Forces --------------------------------------------------------------------------------------------------------

_DROP = r"\b(of which|police|constabulary|service|and crime commissioner|pcc|ca|combined authority|mayoral|functions|the|force|area|authority)\b"
SPECIAL = {"yorkandnorthyorkshire": "northyorkshire", "metropolitan": "metropolitan", "metropolitanpolice": "metropolitan",
           "cityoflondon": "londoncityof", "hampshireandisleofwight": "hampshire", "devonandcornwall": "devonandcornwall"}


def norm(name: str) -> str:
    n = str(name).lower().replace("&", " and ")
    n = re.sub(r"([a-z])police\b", r"\1 police", n)  # "BedfordshirePolice" (2021-22 tables)
    n = re.sub(_DROP, " ", n)
    n = re.sub(r"[^a-z]", "", n)
    return SPECIAL.get(n, n)


def force_index(ref: dict) -> dict[str, str]:
    """Normalised force name (and alias) -> ONS police force area code."""
    out = {}
    for a in ref["layers"]["police"]["areas"]:
        for n in [a["name"], *a.get("aliases", [])]:
            out.setdefault(norm(n), a["code"])
    return out


def ys(start: int) -> str:
    """2024 -> "2024/25"."""
    return f"{start}/{str(start + 1)[2:]}"


def series_dataset(ds_id: str, title: str, authority: str, notes: str, series: list[dict], data: dict, names: dict, as_of: str,
                   builtin: str, source_url: str | None = None) -> dict | None:
    """A dataset from {series key: {(code, period): value}}: a column per series per period (periods sorted).
    ``series``: [{"key", "label", "unit", "direction"}], the first being the headline."""
    cols, rows = [], defaultdict(dict)
    for s in series:
        vals = data.get(s["key"], {})
        for p in sorted({p for (_, p) in vals}):
            key = f"{s['key']}_{re.sub(r'[^0-9]', '', p)}"
            cols.append({"key": key, "label": f"{s['label']} {p}", "unit": s["unit"], "direction": s["direction"], "period": p, "series": s["label"]})
            for (code, pp), v in vals.items():
                if pp == p and v is not None and pd.notna(v):
                    rows[code][key] = round(float(v), 2)
    if len(rows) < 30:
        return None
    periods = sorted({c["period"] for c in cols})
    d = _dataset(ds_id, title, f"{periods[0]} to {periods[-1]}", notes, cols,
                 [{"code": c, "source_name": names.get(c, c), "values": v} for c, v in sorted(rows.items())], as_of)
    d.update({"id": f"police-{ds_id}", "builtin": builtin, "authority": authority, "created_by_email": builtin,
              "source_url": source_url or SOURCE_URL})
    return d

# --- Workforce -----------------------------------------------------------------------------------------------------

WORKER_SERIES = [("Police Officer", "officers", "Police officers (FTE)", "higher_better"),
                 ("Police Community Support Officer", "pcsos", "PCSOs (FTE)", "higher_better"),
                 ("Police Staff", "staff", "Police staff (FTE)", "neutral"),
                 ("Designated Officer", "designated", "Designated officers (FTE)", "neutral")]


def workforce(table: pd.DataFrame, codes: set[str]) -> dict:
    """{series: {(force code, "2026"): FTE}} from the open data table (one row per force, year, sex, rank, worker type)."""
    head = next(i for i in range(10) if str(table.iloc[i, 0]).strip().startswith("As at"))
    t = table.iloc[head + 1:].copy()
    t.columns = [str(c).strip() for c in table.iloc[head]]
    fte = next(c for c in t.columns if "FTE" in c)
    t[fte] = pd.to_numeric(t[fte], errors="coerce")
    t = t[t["Geocode"].isin(codes)]
    out = {}
    for worker, key, _, _ in WORKER_SERIES:
        g = t[t["Worker type"].str.strip() == worker].groupby(["Geocode", t.columns[0]])[fte].sum()
        out[key] = {(c, str(int(float(y)))): v for (c, y), v in g.items()}
    return out


def load_workforce(s: requests.Session, ref: dict, as_of: str) -> dict | None:
    a = next(a for a in govuk.attachments(s, WORKFORCE) if "workforce open data" in a["title"].lower())
    table = read_ods(s.get(a["url"], timeout=300).content, only={"Data"})["Data"]
    codes = {x["code"] for x in ref["layers"]["police"]["areas"]}
    data = workforce(table, codes)
    notes = ("Home Office police workforce open data: full-time equivalent (FTE) officers, police community support officers, "
             "police staff and designated officers, as at 31 March each year. Use 'per 100,000 residents' to compare forces "
             "of different sizes (residents now, not in each year).")
    series = [{"key": k, "label": lab, "unit": "count", "direction": d} for _, k, lab, d in WORKER_SERIES]
    return series_dataset("workforce", "Police workforce (Home Office)", "Home Office", notes, series, data, names(ref), as_of, "Home Office",
                          govuk.SITE + WORKFORCE)

# --- Charge rates (crime outcomes) ---------------------------------------------------------------------------------

def outcome_bucket(group: str, subgroup: str, offence: str) -> list[str]:
    """The series a crime counts towards: all crime and its offence group."""
    g, sg = (group or "").strip(), (subgroup or "").strip()
    if g.startswith("Fraud"):
        return []  # fraud is recorded by Action Fraud, not forces
    out = ["all"]
    if g == "Violence against the person":
        out.append("violence")
    elif g == "Sexual offences":
        out += ["sexual", "rape"] if sg.startswith("Rape") else ["sexual"]
    elif g == "Robbery":
        out.append("robbery")
    elif g == "Theft offences":
        out.append("burglary" if "burglary" in sg.lower() else "shoplifting" if sg == "Shoplifting" else "vehicle" if sg == "Vehicle offences" else "theft")
    elif g == "Criminal damage and arson":
        out.append("damage")
    elif g == "Drug offences":
        out.append("drugs")
    elif g == "Possession of weapons offences":
        out.append("weapons")
    elif g == "Public order offences":
        out.append("public_order")
    return out


def parse_outcomes(path: str) -> tuple[str, dict]:
    """(financial year, {(force name, bucket): [charged, all outcomes, no suspect]}) from one year's open data file.
    Counts are outcomes for offences recorded in that year (including those not yet assigned an outcome)."""
    import openpyxl
    wb = openpyxl.load_workbook(path, read_only=True)
    for ws in wb.worksheets:  # the data sheet: "Outcomes open data 2024_25", "Outcomes_open_data_2016-17"...
        rows = ws.iter_rows(values_only=True)
        head = [str(h or "").strip() for h in next(rows, ())]
        if "Force Name" in head:
            break
    else:
        raise ValueError(f"No outcomes table in {path}")
    ix = {h: i for i, h in enumerate(head)}
    count = next(i for h, i in ix.items() if h.lower().startswith("outcomes for offences") and "recorded" in h.lower())
    out: dict = defaultdict(lambda: [0.0, 0.0, 0.0])
    year = None
    for r in rows:
        n = r[count]
        if not isinstance(n, (int, float)) or not n:
            continue
        year = year or str(r[ix["Financial Year"]])
        typ = r[ix["Outcome Type"]]
        for b in outcome_bucket(r[ix["Offence Group"]], r[ix["Offence Subgroup"]], r[ix["Offence Description"]]):
            v = out[(r[ix["Force Name"]], b)]
            v[1] += n
            if typ == 1:
                v[0] += n
            elif typ == 18:
                v[2] += n
    wb.close()
    return year, dict(out)


OUTCOME_SERIES = [("all", "All crime"), ("violence", "Violence against the person"), ("sexual", "Sexual offences"), ("rape", "Rape"),
                  ("robbery", "Robbery"), ("burglary", "Burglary"), ("shoplifting", "Shoplifting"), ("vehicle", "Vehicle crime"),
                  ("theft", "Other theft"), ("damage", "Criminal damage and arson"), ("drugs", "Drug offences"),
                  ("weapons", "Possession of weapons"), ("public_order", "Public order offences")]


def outcome_files(s: requests.Session, n: int = OUTCOME_YEARS) -> list[str]:
    """The newest ``n`` yearly outcomes files (year ending March 2015 onwards: the current outcomes framework)."""
    files = []
    for a in govuk.attachments(s, OUTCOMES):
        m = re.match(r"Outcomes open data,? year ending March (\d{4})$", a["title"].strip())
        if m and int(m.group(1)) >= 2016:
            files.append((int(m.group(1)), a["url"]))
    return [u for _, u in sorted(files)[-n:]]


def load_outcomes(s: requests.Session, ref: dict, as_of: str) -> dict | None:
    idx = force_index(ref)
    data: dict = defaultdict(dict)
    with tempfile.TemporaryDirectory() as tmp:
        paths = []
        for i, url in enumerate(outcome_files(s)):
            p = Path(tmp) / f"outcomes{i}.xlsx"
            with s.get(url, timeout=600, stream=True) as r:
                r.raise_for_status()
                with open(p, "wb") as f:
                    for chunk in r.iter_content(1 << 20):
                        f.write(chunk)
            paths.append(str(p))
        with ProcessPoolExecutor(max_workers=4) as ex:  # ~30 s each to read
            results = list(ex.map(parse_outcomes, paths))
    for year, counts in results:
        for (force, b), (charged, total, nosus) in counts.items():
            code = idx.get(norm(force))
            if not code or not total:
                continue
            data[b][(code, year)] = charged * 100 / total
            if b == "all":
                data["no_suspect"][(code, year)] = nosus * 100 / total
    series = [{"key": k, "label": f"Charged or summonsed: {lab} (%)", "unit": "percent", "direction": "higher_better"} for k, lab in OUTCOME_SERIES]
    series.insert(1, {"key": "no_suspect", "label": "Closed with no suspect identified: all crime (%)", "unit": "percent", "direction": "higher_worse"})
    notes = ("Home Office crime outcomes open data: of the crimes each force recorded in the year, the share charged or "
             "summonsed (and, for all crime, the share closed with no suspect identified), as at the time the data were "
             "extracted; crimes still under investigation count as not charged. Fraud is excluded (recorded by Action Fraud).")
    return series_dataset("charge-rates", "Charge rates by force (Home Office)", "Home Office", notes, series, data, names(ref), as_of, "Home Office",
                          govuk.SITE + OUTCOMES)

# --- Police precept ------------------------------------------------------------------------------------------------

def precept_rows(sheets: dict[str, pd.DataFrame], idx: dict[str, str]) -> dict[str, float]:
    """{force code: Band D police precept} from one year's council tax tables, taking the first £ amount after each
    police body: rows with a force's ONS code, rows naming a police body anywhere ("... Police", "... CA - Police
    Functions", the Met's "(Of which) metropolitan police authority" in the London table), and, in the police
    commissioners' own table, rows naming just the area ("Merseyside")."""
    out = {}
    codes = set(idx.values())
    for name, sh in sheets.items():
        title = " ".join(str(x) for x in sh.iloc[:3, 0].tolist()) if len(sh) else ""
        police_sheet = bool(re.search(r"police", name, re.I) or re.search(r"police and crime commissioners", title, re.I))
        for row in sh.itertuples(index=False):
            cells = [str(c).strip() for c in row]
            code, at = None, None
            for i, t in enumerate(cells):
                if t in codes:
                    code, at = t, i
                    break
            if code is None:
                for i, t in enumerate(cells):
                    if not re.search(r"[a-z]", t, re.I) or re.search(r"fire|total|average|commissioners\b|\bnote\b", t, re.I):
                        continue
                    if police_sheet or re.search(r"police", t, re.I):
                        code = idx.get(norm(t))
                        if code:
                            at = i
                            break
            if code is None:
                continue
            vals = [pd.to_numeric(x, errors="coerce") for x in row[at + 1:at + 9]]
            v = next((x for x in vals if pd.notna(x) and 20 < x < 1500), None)
            if v is not None:
                out.setdefault(code, float(v))
    return out


def load_precept(s: requests.Session, ref: dict, as_of: str, this_year: int) -> dict | None:
    idx = force_index(ref)
    data: dict = {"precept": {}}
    found, page = 0, None
    for y in range(this_year, this_year - 15, -1):
        if found >= PRECEPT_YEARS:
            break
        try:
            at = govuk.attachments(s, PRECEPT.format(y=y, y1=y + 1))
        except requests.RequestException:
            continue
        a = next((a for a in at if re.search(r"individual local authorities|Tables 1 to 9", a["title"])), None)
        if not a or not a.get("url", "").startswith("http"):
            continue
        b = s.get(a["url"], timeout=120).content
        sheets = read_ods(b) if a["url"].endswith(".ods") else pd.read_excel(io.BytesIO(b), sheet_name=None, header=None)
        if "Tables 1 to 9" in a["title"]:
            sheets = {k: v for k, v in sheets.items() if k.lower().startswith("table_8")}
        got = precept_rows(sheets, idx)
        if len(got) < 30:
            log.warning("Police precept %s: only %d forces found", y, len(got))
            continue
        found += 1
        page = page or govuk.SITE + PRECEPT.format(y=y, y1=y + 1)  # the newest year read
        for code, v in got.items():
            data["precept"][(code, ys(y))] = v
    notes = ("MHCLG council tax levels: the police part of an average Band D council tax bill, in pounds, each year. England "
             "only (Welsh precepts are set separately). The Met's is the police part of the Greater London Authority precept; "
             "Greater Manchester, West Yorkshire, South Yorkshire and York and North Yorkshire's are set by their mayors.")
    series = [{"key": "precept", "label": "Band D police precept (£)", "unit": "money", "direction": "higher_worse"}]
    return series_dataset("precept", "Police council tax precept (MHCLG)", "MHCLG", notes, series, data, names(ref), as_of, "MHCLG",
                          page)

# --- Domestic abuse ------------------------------------------------------------------------------------------------

DA_COLUMNS = [  # (series key, label, header pattern, unit, direction)
    ("all_rate", "Domestic abuse-related crimes and incidents per 1,000 people", r"^Domestic abuse-related crime and incident rate", "rate", "higher_worse"),
    ("crime_rate", "Domestic abuse-related crimes per 1,000 people", r"^Domestic abuse-related crime rate per 1,000", "rate", "higher_worse"),
    ("crimes", "Domestic abuse-related crimes", r"^Number of domestic abuse-related crimes", "count", "higher_worse"),
    ("share", "Share of all crime that is domestic abuse-related (%)", r"^Percentage of all crimes that were domestic abuse", "percent", "neutral"),
    ("charged", "Domestic abuse crimes charged or summonsed (%)", r"outcomes:\s*Charged", "percent", "higher_better"),
    ("victim_no_support", "Domestic abuse crimes closed: victim doesn't support action (%)", r"outcomes:\s*Evidential difficulties.*victim does not support", "percent", "higher_worse"),
]


# Editions up to 2023 have a sheet per measure, by force name: (series key, sheet title pattern, column pattern).
DA_OLD = [
    ("all_rate", r"^Number and rate of police recorded domestic abuse-related incidents and crimes", r"^PFA Rate per 1,000"),
    ("crime_rate", r"^Number and rate of police recorded domestic abuse-related crimes", r"^PFA Rate per 1,000"),
    ("crimes", r"^Number and rate of police recorded domestic abuse-related crimes", r"^PFA Number of domestic abuse"),
    ("share", r"^Percentage of total police recorded crimes classified as domestic abuse", r"^PFA Domestic abuse-related"),
    ("charged", r"resulted in a charge or summons", r"^PFA Percentage"),
    ("victim_no_support", r"evidential difficulties", r"^PFA Suspect identified; victim does not support"),
]


def domestic_abuse_year(book: pd.ExcelFile, codes: set[str], idx: dict[str, str]) -> dict[str, dict[str, float]]:
    """{series key: {force code: value}} from one year's data tool, in either layout."""
    out: dict = defaultdict(dict)
    for sh in book.sheet_names:
        raw = pd.read_excel(book, sheet_name=sh, header=None)
        if raw.empty:
            continue
        # Current layout: one table with an "Area code" column and a column per measure.
        head = next((i for i in range(min(20, len(raw))) if str(raw.iloc[i, 0]).strip().lower() == "area code"), None)
        if head is not None:
            cols = [re.sub(r"\s+", " ", str(c)).strip() for c in raw.iloc[head]]
            if not any(re.search(DA_COLUMNS[0][2], c) for c in cols):
                continue
            t = raw.iloc[head + 1:]
            area = t.iloc[:, 0].astype(str).str.strip()
            for key, _, pat, _, _ in DA_COLUMNS:
                j = next((k for k, c in enumerate(cols) if re.search(pat, c, re.I)), None)
                if j is None:
                    continue
                for code, v in zip(area, pd.to_numeric(t.iloc[:, j], errors="coerce")):
                    if code in codes and pd.notna(v):
                        out[key][code] = float(v)
            continue
        # Older layout: the title in the first cell, the header below it, forces by name.
        title = str(raw.iloc[0, 0])
        if len(raw) < 3 or str(raw.iloc[1, 0]).strip() != "PFA":
            continue
        cols = [re.sub(r"\s+", " ", str(c)).strip() for c in raw.iloc[1]]
        for key, tpat, cpat in DA_OLD:
            if not re.search(tpat, title, re.I):
                continue
            j = next((k for k, c in enumerate(cols) if re.search(cpat, c, re.I)), None)
            if j is None:
                continue
            for name, v in zip(raw.iloc[2:, 0], pd.to_numeric(raw.iloc[2:, j], errors="coerce")):
                code = idx.get(norm(name))
                if code and pd.notna(v):
                    out[key].setdefault(code, float(v))
    return out


def ons_get(s: requests.Session, url: str) -> requests.Response:
    """ONS answers too many requests in quick succession with 429: space them out and retry."""
    for attempt in range(5):
        r = s.get(url, timeout=120)
        if r.status_code != 429:
            r.raise_for_status()
            time.sleep(2)
            return r
        time.sleep(15 * (attempt + 1))
    r.raise_for_status()
    return r


def load_domestic_abuse(s: requests.Session, ref: dict, as_of: str) -> dict | None:
    codes = {x["code"] for x in ref["layers"]["police"]["areas"]}
    idx = force_index(ref)
    html = ons_get(s, DOMESTIC_ABUSE).text
    links = sorted(set(re.findall(r'href="(/file\?uri=[^"]+yearendingmarch(\d{4})[^"]*\.xlsx)"', html)), key=lambda x: x[1])
    data: dict = defaultdict(dict)
    for path, year in links:
        try:
            got = domestic_abuse_year(pd.ExcelFile(io.BytesIO(ons_get(s, "https://www.ons.gov.uk" + path).content)), codes, idx)
        except Exception as exc:  # noqa: BLE001 - an older edition we can't read is skipped
            log.warning("Domestic abuse data tool %s: %s", year, exc)
            continue
        if not got:
            log.warning("Domestic abuse data tool %s: no police figures found", year)
        period = ys(int(year) - 1)
        for key, vals in got.items():
            for code, v in vals.items():
                data[key][(code, period)] = v
    notes = ("ONS domestic abuse data tool (police recorded crime from the Home Office data hub): domestic abuse-related "
             "crimes and incidents recorded by each force in the year ending March, per 1,000 people, and how those crimes "
             "were closed. Forces differ in how they flag domestic abuse.")
    series = [{"key": k, "label": lab, "unit": u, "direction": d} for k, lab, _, u, d in DA_COLUMNS]
    return series_dataset("domestic-abuse", "Domestic abuse by force (ONS)", "ONS", notes, series, data, names(ref), as_of, "ONS", DOMESTIC_ABUSE)

# --- Misconduct ----------------------------------------------------------------------------------------------------

def misconduct_tables(sheets: dict[str, pd.DataFrame], codes: set[str]) -> dict[str, dict[str, float]]:
    """{measure: {force code: number}} from one year's misconduct data tables (MP1 proceedings, PC1a complaints)."""
    out: dict = defaultdict(dict)

    def table(name):
        sh = sheets.get(name)
        if sh is None:
            return None, []
        head = next((i for i in range(15) if str(sh.iloc[i, 0]).strip().startswith("PFA code")), None)
        if head is None:
            return None, []
        return sh.iloc[head + 1:], [str(c).strip() for c in sh.iloc[head]]

    t, cols = table("MP1")
    if t is not None:
        totals = [i for i, c in enumerate(cols) if c == "Total"]
        hearings = [i for i, c in enumerate(cols) if c.startswith("Hearing")]
        for row in t.itertuples(index=False):
            code = str(row[0]).strip()
            if code in codes and totals:
                out["officers_referred"][code] = pd.to_numeric(row[totals[0]], errors="coerce")
                if len(totals) > 1:
                    out["staff_referred"][code] = pd.to_numeric(row[totals[1]], errors="coerce")
                if hearings:
                    out["officer_hearings"][code] = pd.to_numeric(row[hearings[0]], errors="coerce")
    t, cols = table("PC1a") if "PC1a" in sheets else table("PC1")
    if t is not None:
        cases = next((i for i, c in enumerate(cols) if c.startswith("Number of cases")), None)
        alleg = next((i for i, c in enumerate(cols) if c.startswith("Number of allegations")), None)
        for row in t.itertuples(index=False):
            code = str(row[0]).strip()
            if code in codes:
                if cases is not None:
                    out["complaint_cases"][code] = pd.to_numeric(row[cases], errors="coerce")
                if alleg is not None:
                    out["complaint_allegations"][code] = pd.to_numeric(row[alleg], errors="coerce")
    return out


def load_misconduct(s: requests.Session, ref: dict, as_of: str, officers: dict | None) -> dict | None:
    codes = {x["code"] for x in ref["layers"]["police"]["areas"]}
    data: dict = defaultdict(dict)
    newest: tuple[int, str] = (0, govuk.SITE + MISCONDUCT)
    for doc in govuk.documents(s, MISCONDUCT):
        m = re.search(r"year ending 31 March (\d{4})", doc["title"])
        if not m:
            continue
        year = int(m.group(1))
        a = next((a for a in govuk.attachments(s, doc["base_path"]) if a.get("url", "").endswith(".ods") and "data tables" in a["title"].lower()), None)
        if not a:
            continue
        got = misconduct_tables(read_ods(s.get(a["url"], timeout=120).content, only={"MP1", "PC1a", "PC1"}), codes)
        newest = max(newest, (year, govuk.SITE + doc["base_path"]))
        period = ys(year - 1)
        for key, vals in got.items():
            for code, v in vals.items():
                if pd.notna(v):
                    data[key][(code, period)] = float(v)
        # Per 1,000 officers, from the workforce figures at the end of the same year.
        for code, v in got.get("officers_referred", {}).items():
            fte = (officers or {}).get((code, str(year)))
            if fte and pd.notna(v):
                data["per_1000"][(code, period)] = float(v) * 1000 / fte
    series = [
        {"key": "per_1000", "label": "Officers referred to misconduct proceedings per 1,000 officers", "unit": "rate", "direction": "higher_worse"},
        {"key": "officers_referred", "label": "Officers referred to misconduct proceedings", "unit": "count", "direction": "higher_worse"},
        {"key": "officer_hearings", "label": "Officers referred to misconduct hearings", "unit": "count", "direction": "higher_worse"},
        {"key": "staff_referred", "label": "Police staff referred to misconduct proceedings", "unit": "count", "direction": "higher_worse"},
        {"key": "complaint_cases", "label": "Complaint cases about officers", "unit": "count", "direction": "higher_worse"},
        {"key": "complaint_allegations", "label": "Complaint allegations about officers", "unit": "count", "direction": "higher_worse"},
    ]
    notes = ("Home Office police misconduct statistics: officers and staff referred to misconduct meetings or hearings in cases "
             "finalised in the year ending March, and complaint cases and allegations about officers finalised in the year. "
             "Per 1,000 officers uses full-time equivalent officers at the end of the year.")
    return series_dataset("misconduct", "Police misconduct and complaints (Home Office)", "Home Office", notes, series, data, names(ref), as_of, "Home Office",
                          newest[1])

# --- All -----------------------------------------------------------------------------------------------------------

def names(ref: dict) -> dict[str, str]:
    return {a["code"]: a["name"] for a in ref["layers"]["police"]["areas"]}


def load_police_stats(s: requests.Session, ref: dict, as_of: str) -> tuple[list[dict], list[str]]:
    """The datasets that loaded, and a problem line for each that didn't."""
    sets, problems = [], []
    this_year = int(as_of[:4]) if int(as_of[5:7]) >= 3 else int(as_of[:4]) - 1  # council tax is set each March
    officers = None
    jobs = [
        ("workforce", lambda: load_workforce(s, ref, as_of)),
        ("charge rates", lambda: load_outcomes(s, ref, as_of)),
        ("precept", lambda: load_precept(s, ref, as_of, this_year)),
        ("domestic abuse", lambda: load_domestic_abuse(s, ref, as_of)),
        ("misconduct", lambda: load_misconduct(s, ref, as_of, officers)),
    ]
    for name, job in jobs:
        try:
            d = job()
        except Exception as exc:  # noqa: BLE001 - one failing source mustn't lose the others
            log.exception("Police %s failed", name)
            problems.append(f"{name}: {str(exc)[:150]}")
            continue
        if d is None:
            problems.append(f"{name}: too few forces")
            continue
        sets.append(d)
        if name == "workforce":
            officers = {(r["code"], c["period"]): r["values"].get(c["key"]) for r in d["rows"] for c in d["columns"] if c["key"].startswith("officers_")}
    return sets, problems
