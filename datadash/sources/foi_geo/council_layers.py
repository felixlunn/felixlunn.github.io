"""Council areas and youth justice service areas for the FOI section's Policing and justice tab.

* Council areas: local authority districts (ONS boundaries), England and Wales, as the Ministry of Justice publishes
  proven reoffending by them.
* Youth justice services: each county or unitary council runs one, so their areas are built from councils (a
  two-tier district joins its county). Some councils run one together; those are listed in ``YJS_JOINT``.
"""

from __future__ import annotations

import re

import requests
from shapely.ops import unary_union

from ... import arcgis
from ..councils import COUNTY_PATTERN

# Youth justice services run by several councils (Youth Justice Board names) -> the councils, by current name.
YJS_JOINT: dict[str, list[str]] = {
    "Bedfordshire": ["Bedford", "Central Bedfordshire"],
    "Blaenau Gwent and Caerphilly": ["Blaenau Gwent", "Caerphilly"],
    "Bury and Rochdale": ["Bury", "Rochdale"],
    "Cheshire East, Cheshire West, Halton and Warrington": ["Cheshire East", "Cheshire West and Chester", "Halton", "Warrington"],
    "Conwy and Denbighshire": ["Conwy", "Denbighshire"],
    "Cumbria": ["Cumberland", "Westmorland and Furness"],
    "Cwm Taf": ["Merthyr Tydfil", "Rhondda Cynon Taf"],
    "Dorset Combined YOS": ["Dorset", "Bournemouth, Christchurch and Poole"],
    "Gwynedd Mon": ["Gwynedd", "Isle of Anglesey"],
    "Kingston and Richmond": ["Kingston upon Thames", "Richmond upon Thames"],
    "Monmouthshire and Torfaen": ["Monmouthshire", "Torfaen"],
    "Northamptonshire": ["North Northamptonshire", "West Northamptonshire"],
    "South Tees": ["Middlesbrough", "Redcar and Cleveland"],
    "Tower Hamlets and City of London": ["Tower Hamlets", "City of London"],
    "West Mercia": ["Herefordshire, County of", "Shropshire", "Telford and Wrekin", "Worcestershire"],
}

# Former names of joint services, still in older data.
YJS_FORMER = {"Cheshire East, Cheshire West, Halton and Warrington": ["Cheshire West and Halton and Warrington"]}


def norm(name: str) -> str:
    """A council or youth justice service name, comparable across publishers ("Leicester City YOS" -> "leicester")."""
    n = str(name).lower().replace("&", " and ")
    n = re.sub(r"\b(youth justice service|youth offending (service|team)|yjs|yos|yot|council|county|borough|city|the|of|and)\b", " ", n)
    return re.sub(r"[^a-z]", "", n)


def county_lookup(s: requests.Session) -> dict[str, tuple[str, str]]:
    """District code -> (county code, county name), from the latest ONS lookup (unitary councils aren't in it)."""
    names = arcgis.matching(s, COUNTY_PATTERN)
    if not names:
        raise LookupError("No district to county lookup found on the ONS portal")
    latest = max(names, key=lambda n: (int(COUNTY_PATTERN.match(n).group(1)), n))
    return {arcgis.field(r, r"LAD\d{2}CD"): (arcgis.field(r, r"CTY\d{2}CD"), arcgis.field(r, r"CTY\d{2}NM"))
            for r in arcgis.rows(s, arcgis.layer(latest))}


def council_areas(lads: list[dict]) -> list[dict]:
    """England and Wales councils (lower tier)."""
    return [{"code": a["code"], "name": a["name"], "geometry": a["geometry"]} for a in lads if a["code"][:1] in ("E", "W")]


def yjs_areas(lads: list[dict], county: dict[str, tuple[str, str]], joint: dict[str, list[str]] = YJS_JOINT) -> list[dict]:
    """One area per youth justice service: each upper-tier council (a county with its districts, or a unitary council,
    London borough or metropolitan district), with the services councils run together merged."""
    upper: dict[str, dict] = {}
    for a in lads:
        if a["code"][:1] not in ("E", "W"):
            continue
        c = county.get(a["code"])
        code, name = c if c and c[0].startswith("E10") else (a["code"], a["name"])
        u = upper.setdefault(code, {"code": code, "name": name, "parts": []})
        u["parts"].append(a["geometry"])
    by_name = {norm(u["name"]): code for code, u in upper.items()}
    out, used = [], set()
    for service, councils in joint.items():
        codes = [by_name.get(norm(c)) for c in councils]
        if not all(codes):
            continue  # a council renamed since: those councils keep their own areas
        used.update(codes)
        parts = [p for c in codes for p in upper[c]["parts"]]
        out.append({"code": "YJS-" + re.sub(r"[^a-z]+", "-", service.lower()).strip("-"), "name": service,
                    "aliases": [service, *YJS_FORMER.get(service, []), *(upper[c]["name"] for c in codes)],
                    "geometry": unary_union(parts).buffer(0)})
    for code, u in upper.items():
        if code not in used:
            out.append({"code": code, "name": u["name"], "aliases": [u["name"]], "geometry": unary_union(u["parts"]).buffer(0)})
    return sorted(out, key=lambda a: a["name"])
