"""Tracker for RUNBOOK-NL.md: English-speaking internships in the Netherlands (data/jobs_nl.xlsx).

Rows are only added, never overwritten. Columns the user edits by hand (Apply status, Response status,
Notes, Tailored files) are kept. Every save re-sorts the sheet and refills "Rank":
EU-only last, then international environment, Dutch No > Nice to have > Unknown, enrolment required,
city tier, earliest deadline.

Usage from Python:
    import sys; sys.path.insert(0, "claude-runbook"); import nl_tracker
    nl_tracker.add_jobs([{...}])           # keys = column names below
    nl_tracker.set_fields(job_id, {"Tailored files": "...", "Apply status": "To apply"})
"""

import hashlib
import re
from datetime import date
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from openpyxl import Workbook, load_workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parent.parent
XLSX = ROOT / "data" / "jobs_nl.xlsx"
SHEET = "Jobs"
COLUMNS = [
    ("Rank", 6), ("Job ID", 12), ("Job title", 38), ("Company", 24), ("Location", 20),
    ("City tier", 8), ("Deadline", 12), ("Field", 18), ("Level", 12),
    ("Dutch required", 12), ("Dutch evidence", 40), ("International env", 12),
    ("International evidence", 40), ("Enrolment", 12), ("Work permit", 14),
    ("Work permit evidence", 36), ("Allowance / start / length / hours", 44),
    ("Apply status", 14), ("Response status", 14), ("Source", 12), ("Link", 40),
    ("Apply link", 40), ("How to apply", 22), ("Email date", 12), ("Added on", 12),
    ("Tailored files", 36), ("Notes", 40),
]
HEADERS = [c for c, _ in COLUMNS]
USER_COLUMNS = {"Apply status", "Response status", "Notes", "Tailored files"}

DUTCH_VALUES = ["Yes", "Nice to have", "No", "Unknown"]
INTL_VALUES = ["Yes", "Not stated"]
ENROL_VALUES = ["Required", "Not stated"]
PERMIT_VALUES = ["OK", "No sponsorship", "EU-only?"]
APPLY_VALUES = ["Not applied", "To apply", "Applied", "Skipped"]
RESPONSE_VALUES = ["No response", "Interview", "Offer", "Rejected", "Ghosted"]

TIER1 = ["amsterdam", "rotterdam", "den haag", "the hague", "'s-gravenhage", "utrecht", "eindhoven",
         "amstelveen", "schiphol", "hoofddorp", "diemen", "rijswijk", "delft", "leidschendam",
         "voorburg", "schiedam", "capelle", "nieuwegein", "houten", "zeist", "veldhoven", "best"]


def city_tier(location: str) -> int:
    loc = (location or "").lower()
    return 1 if any(re.search(rf"\b{re.escape(c)}\b", loc) for c in TIER1) else 2


def make_job_id(link: str, title: str = "", company: str = "") -> str:
    """Stable id: LinkedIn job ID, Indeed jk, else host+path, else title|company."""
    link = link or ""
    m = re.search(r"linkedin\.com/(?:comm/)?jobs/view/(?:[^/?]*-)?(\d+)", link)
    if m:
        key = "li:" + m.group(1)
    elif "indeed." in link and parse_qs(urlparse(link).query).get("jk"):
        key = "in:" + parse_qs(urlparse(link).query)["jk"][0]
    elif link:
        u = urlparse(link)
        key = (u.netloc + u.path).rstrip("/").lower()
    else:
        key = f"{title}|{company}".lower()
    return hashlib.sha1(key.encode()).hexdigest()[:10]


def rank_key(r: dict):
    deadline = str(r.get("Deadline") or "9999-12-31")
    return (
        r.get("Work permit") == "EU-only?",
        r.get("International env") != "Yes",
        {"No": 0, "Nice to have": 1, "Unknown": 2}.get(r.get("Dutch required"), 3),
        r.get("Enrolment") != "Required",
        int(r.get("City tier") or city_tier(r.get("Location", ""))),
        deadline,
    )


def _new_workbook():
    wb = Workbook()
    ws = wb.active
    ws.title = SHEET
    ws.append(HEADERS)
    fill = PatternFill("solid", fgColor="1F4E78")
    for i, (_, width) in enumerate(COLUMNS, start=1):
        c = ws.cell(row=1, column=i)
        c.font, c.fill = Font(bold=True, color="FFFFFF"), fill
        c.alignment = Alignment(vertical="center", wrap_text=True)
        ws.column_dimensions[get_column_letter(i)].width = width
    ws.freeze_panes = "D2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(COLUMNS))}1"

    def col(name):
        return get_column_letter(HEADERS.index(name) + 1)

    for name, values in (("Dutch required", DUTCH_VALUES), ("International env", INTL_VALUES),
                         ("Enrolment", ENROL_VALUES), ("Work permit", PERMIT_VALUES),
                         ("Apply status", APPLY_VALUES), ("Response status", RESPONSE_VALUES)):
        dv = DataValidation(type="list", formula1='"' + ",".join(values) + '"', allow_blank=True)
        ws.add_data_validation(dv)
        dv.add(f"{col(name)}2:{col(name)}5000")
    for name, value, colour in (("Dutch required", "Yes", "F8CBAD"), ("Dutch required", "Nice to have", "FFE699"),
                                ("Dutch required", "No", "C6EFCE"), ("International env", "Yes", "C6EFCE"),
                                ("Enrolment", "Required", "C6EFCE"), ("Work permit", "EU-only?", "F8CBAD")):
        c = col(name)
        ws.conditional_formatting.add(f"{c}2:{c}5000", FormulaRule(
            formula=[f'${c}2="{value}"'], fill=PatternFill("solid", fgColor=colour)))
    return wb, ws


def load_jobs(path: Path = XLSX) -> list[dict]:
    if not path.exists():
        return []
    ws = load_workbook(path)[SHEET]
    header = [c.value for c in ws[1]]
    out = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        r = {header[i]: (v if v is not None else "") for i, v in enumerate(row) if i < len(header) and header[i]}
        if r.get("Job ID"):
            out.append(r)
    return out


def _write(rows: list[dict], path: Path = XLSX) -> None:
    rows = sorted(rows, key=rank_key)
    wb, ws = _new_workbook()
    wrap = Alignment(vertical="top", wrap_text=True)
    for n, r in enumerate(rows, start=1):
        r["Rank"] = n
        ws.append([r.get(h, "") for h in HEADERS])
        for i in range(1, len(HEADERS) + 1):
            ws.cell(row=ws.max_row, column=i).alignment = wrap
        for h in ("Link", "Apply link"):
            if str(r.get(h, "")).startswith("http"):
                cell = ws.cell(row=ws.max_row, column=HEADERS.index(h) + 1)
                cell.hyperlink, cell.style = str(r[h]), "Hyperlink"
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        wb.save(path)
    except PermissionError as e:
        raise RuntimeError(f"Could not save {path}. Close it in Excel and run again.") from e


def add_jobs(jobs: list[dict], path: Path = XLSX) -> list[dict]:
    """Append jobs whose Job ID is new. Never adds Dutch = Yes. Returns the rows added."""
    rows = load_jobs(path)
    existing = {r["Job ID"] for r in rows}
    added = []
    for job in jobs:
        if job.get("Dutch required") == "Yes":
            continue
        job = dict(job)
        job.setdefault("Job ID", make_job_id(job.get("Link", ""), job.get("Job title", ""), job.get("Company", "")))
        if job["Job ID"] in existing:
            continue
        r = {h: job.get(h, "") for h in HEADERS}
        r["City tier"] = r["City tier"] or city_tier(r["Location"])
        r["Apply status"] = r["Apply status"] or "Not applied"
        r["Response status"] = r["Response status"] or "No response"
        r["Added on"] = r["Added on"] or date.today().isoformat()
        rows.append(r)
        existing.add(r["Job ID"])
        added.append(r)
    _write(rows, path)
    return added


def set_fields(job_id: str, values: dict, path: Path = XLSX) -> None:
    rows = load_jobs(path)
    for r in rows:
        if r["Job ID"] == job_id:
            r.update({k: v for k, v in values.items() if k in HEADERS})
    _write(rows, path)
