import pandas as pd

from datadash.sources import foi_police_stats as ps

REF = {"layers": {"police": {"areas": [
    {"code": "E23000036", "name": "Avon and Somerset", "aliases": ["Avon and Somerset Constabulary"]},
    {"code": "E23000001", "name": "Metropolitan Police", "aliases": []},
    {"code": "E23000034", "name": "London, City of", "aliases": []},
    {"code": "E23000009", "name": "North Yorkshire", "aliases": []},
    {"code": "E23000035", "name": "Devon & Cornwall", "aliases": []},
    {"code": "E23000030", "name": "Hampshire", "aliases": []},
]}}}


def test_force_names_from_every_table_match():
    idx = ps.force_index(REF)
    for name, code in [("Avon & SomersetPolice", "E23000036"), ("Avon and Somerset Police and Crime Commissioner", "E23000036"),
                       ("Metropolitan Police", "E23000001"), ("Metropolitan police authority", "E23000001"),
                       ("City of London", "E23000034"), ("York and North Yorkshire CA - Police Functions", "E23000009"),
                       ("Devon and Cornwall", "E23000035"), ("Hampshire and Isle of Wight Constabulary", "E23000030")]:
        assert idx.get(ps.norm(name)) == code, name


def test_offences_count_towards_all_crime_and_their_group():
    assert ps.outcome_bucket("Sexual offences", "Rape offences", "Rape of a female aged 16 and over") == ["all", "sexual", "rape"]
    assert ps.outcome_bucket("Theft offences", "Residential burglary", "") == ["all", "burglary"]
    assert ps.outcome_bucket("Theft offences", "Domestic burglary", "") == ["all", "burglary"]
    assert ps.outcome_bucket("Theft offences", "Shoplifting", "") == ["all", "shoplifting"]
    assert ps.outcome_bucket("Fraud offences to 2012/13", "", "") == []


def test_workforce_sums_ranks_and_sexes_by_worker_type():
    rows = [["As at 31 March", "Geocode", "Force name", "Region", "Sex", "Rank", "Worker type", "Total (headcount)", "Total (FTE)"],
            ["2025", "E23000036", "Avon", "SW", "Female", "Constable", "Police Officer", "10", "9.5"],
            ["2025", "E23000036", "Avon", "SW", "Male", "Sergeant", "Police Officer", "5", "5"],
            ["2025", "E23000036", "Avon", "SW", "Male", "Community Support Officer", "Police Community Support Officer", "3", "2.5"],
            ["2025", "K04000001", "England and Wales", "", "Male", "Constable", "Police Officer", "1", "1"]]
    out = ps.workforce(pd.DataFrame(rows), {"E23000036"})
    assert out["officers"] == {("E23000036", "2025"): 14.5}
    assert out["pcsos"] == {("E23000036", "2025"): 2.5}


def test_precept_rows_take_the_band_d_figure_after_the_police_body():
    sheet = pd.DataFrame([["E-code", "Authority", "Band D", "% change"],
                          ["E7050", "Avon & Somerset Police", "181.81", "1.99"],
                          ["E6101", "Avon Fire Authority", "69.28", "1.9"],
                          [None, "Metropolitan police authority", "0", "206.13"],
                          ["E6360a", "York and North Yorkshire CA - Police Functions", "335.86", "15"]])
    got = ps.precept_rows({"Police": sheet}, ps.force_index(REF))
    assert got == {"E23000036": 181.81, "E23000001": 206.13, "E23000009": 335.86}


def test_misconduct_tables_by_force_code():
    mp1 = pd.DataFrame([["Table MP1"] + [None] * 8,
                        ["PFA code", "Police force", "Meeting", "Hearing", "Accelerated Hearing", "Total", "Meeting", "Hearing", "Total"],
                        ["E23000036", "Avon", "4", "11", "3", "18", "0", "6", "6"],
                        ["K04000001", "England and Wales", "1", "1", "1", "3", "1", "1", "2"]])
    pc = pd.DataFrame([["Table PC1a"] + [None] * 4,
                       ["PFA code", "Police force", "Number of cases", "Number of identifiable individuals", "Number of allegations"],
                       ["E23000036", "Avon", "1611", "839", "3034"]])
    got = ps.misconduct_tables({"MP1": mp1, "PC1": pc}, {"E23000036"})
    assert got["officers_referred"] == {"E23000036": 18} and got["staff_referred"] == {"E23000036": 6}
    assert got["officer_hearings"] == {"E23000036": 11} and got["complaint_allegations"] == {"E23000036": 3034}


def test_series_become_year_columns_with_the_first_as_headline():
    data = {"a": {(f"F{i}", y): i + 1.0 for i in range(31) for y in ("2023/24", "2024/25")}}
    d = ps.series_dataset("x", "X", "Home Office", "", [{"key": "a", "label": "A (%)", "unit": "percent", "direction": "higher_worse"}],
                          data, {}, "2026-11-29", "Home Office")
    assert [c["period"] for c in d["columns"]] == ["2023/24", "2024/25"] and d["columns"][0]["series"] == "A (%)"
    assert d["id"] == "police-x" and d["builtin"] == "Home Office" and d["period"] == "2023/24 to 2024/25"
    assert d["rows"][0]["values"] == {"a_202324": 1.0, "a_202425": 1.0}
    assert d["source_url"] == ps.SOURCE_URL  # every ready-made dataset links to where it came from
    d2 = ps.series_dataset("x", "X", "", "", [{"key": "a", "label": "A", "unit": "count", "direction": "neutral"}], data, {}, "2026-11-29",
                           "Home Office", "https://www.gov.uk/government/statistics/police-workforce-open-data-tables")
    assert d2["source_url"].endswith("/police-workforce-open-data-tables")
    assert ps.series_dataset("x", "X", "", "", [{"key": "a", "label": "A", "unit": "count", "direction": "neutral"}],
                             {"a": {("F1", "2025"): 1}}, {}, "2026-11-29", "Home Office") is None  # too few forces
