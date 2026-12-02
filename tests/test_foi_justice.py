import pandas as pd
from shapely.geometry import box

from datadash.sources import foi_justice as fj
from datadash.sources.foi_geo import council_layers as cl


def lad(code, name, x):
    return {"code": code, "name": name, "geometry": box(x, 0, x + 1, 1)}


def test_youth_justice_areas_are_upper_tier_councils_with_joint_services_merged():
    lads = [lad("E07000001", "District A", 0), lad("E07000002", "District B", 1), lad("E06000001", "Bury", 2),
            lad("E06000002", "Rochdale", 3), lad("E06000003", "Hartlepool", 4), lad("S12000001", "Glasgow", 5)]
    county = {"E07000001": ("E10000001", "Shire"), "E07000002": ("E10000001", "Shire")}
    areas = {a["name"]: a for a in cl.yjs_areas(lads, county)}
    assert set(areas) == {"Shire", "Bury and Rochdale", "Hartlepool"}  # Scotland has none
    assert areas["Shire"]["code"] == "E10000001" and areas["Shire"]["geometry"].area == 2
    assert areas["Bury and Rochdale"]["code"] == "YJS-bury-and-rochdale" and "Bury" in areas["Bury and Rochdale"]["aliases"]
    assert cl.norm("Leicester City YOS") == cl.norm("Leicester")


def test_reoffending_adds_former_councils_into_their_successor():
    t = pd.DataFrame([
        ["Jan 2024 to Dec 2024", "LTLA total", "Adult", "Allerdale", 100, 30, 90],
        ["Jan 2024 to Dec 2024", "LTLA total", "Adult", "Carlisle", 100, 20, 60],
        ["Jan 2024 to Dec 2024", "LTLA total", "Adult", "Hartlepool", 50, 25, 75],
        ["Jan 2024 to Dec 2024", "LTLA total", "Child", "Hartlepool", 5, 1, 1],
        ["Jan 2024 to Dec 2024", "LTLA total", "Adult", "Glasgow City", 5, 1, 1],
    ], columns=["Cohort", "Category", "Adult / Child", "Geography", "offenders", "reoffenders", "reoffences"])
    index = {cl.norm("Cumberland"): "E06000063", cl.norm("Hartlepool"): "E06000001"}
    got = fj.reoffending_totals(t, "LTLA total", "Adult", index, fj.FORMER_COUNCILS)
    assert got == {("E06000063", "2024"): [200, 50, 150], ("E06000001", "2024"): [50, 25, 75]}


def test_youth_justice_board_totals_by_service_and_year():
    t = pd.DataFrame({"Financial_Year": ["2024-25", "2024-25", "2023-24", "2024-25"],
                      "YJS": ["Bury", "Rochdale", "Bury", "Western Bay"], "Number_Children": ["3", "4", "5", "9"]})
    index = {cl.norm("Bury"): "YJS-bury-and-rochdale", cl.norm("Rochdale"): "YJS-bury-and-rochdale"}
    assert fj.yjb_totals(t, "Number_Children", index) == {("YJS-bury-and-rochdale", "2024/25"): 7, ("YJS-bury-and-rochdale", "2023/24"): 5}


def test_crown_court_backlog_by_force_with_shared_areas():
    from datadash.sources.foi_police_stats import force_index  # noqa: F401 - imported by the loader
    areas = [{"code": "E23000001", "name": "Metropolitan Police", "aliases": [], "population": 9_000_000},
             {"code": "E23000034", "name": "London, City of", "aliases": [], "population": 10_000},
             {"code": "E23000036", "name": "Avon and Somerset", "aliases": [], "population": 1_000_000}]
    areas += [{"code": f"X{i}", "name": f"Shire {chr(65 + i)}", "aliases": [], "population": 1_000_000} for i in range(30)]
    rows = []
    for y, q in [(2024, "Q4"), (2025, "Q4"), (2026, "Q2")]:
        for lcjb, n in [("Central London LCJB", 100), ("North London LCJB", 800), ("Avon and Somerset LCJB", 50)] + \
                       [(f"Shire {chr(65 + i)} LCJB", 10) for i in range(30)]:
            rows.append([y, q, "x", "r", lcjb, "c", "3. Open", "00: All offences", n])
            rows.append([y, q, "x", "r", lcjb, "c", "3. Open", "02: Sexual offences - Adult Rape", 1])
            rows.append([y, q, "x", "r", lcjb, "c", "1. Receipts", "00: All offences", 5])
    df = pd.DataFrame(rows, columns=["year", "quarter", "receipt_type", "region", "lcjb_area", "crown_court", "rdos", "offence_group", "value"])
    d = fj.crown_court_dataset(df, {"layers": {"police": {"areas": areas}}}, "2026-12-02", "https://www.gov.uk/x")
    assert d["source_url"] == "https://www.gov.uk/x"
    v = {r["code"]: r["values"] for r in d["rows"]}
    assert v["E23000001"]["open_2025"] == 900 and v["E23000001"]["open_20262"] == 900  # London's areas added up
    assert "open_2025" not in v["E23000034"] and v["E23000034"]["per_1k_2025"] == round(900 * 1000 / 9_010_000, 2)
    assert v["E23000036"]["open_rape_2025"] == 1 and v["E23000036"]["receipts_2025"] == 5
    assert [c["period"] for c in d["columns"] if c["series"] == "Open Crown Court cases"] == ["2024", "2025", "2026 Q2"]
