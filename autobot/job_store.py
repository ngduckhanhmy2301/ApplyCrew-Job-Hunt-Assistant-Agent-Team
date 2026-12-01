"""The local Excel tracker (data/jobs.xlsx).

Rows are only ever added by the scraper. Columns you edit by hand (Apply status,
Response status, Notes) are never overwritten by a later scrape.
"""

import hashlib
import re
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

from openpyxl import Workbook, load_workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from . import config

SHEET = "Jobs"
COLUMNS = [
    ("Job ID", 12),
    ("Job title", 38),
    ("Company", 26),
    ("Location", 22),
    ("Deadline", 13),
    ("Field", 22),
    ("Level", 14),
    ("Finnish required", 16),
    ("Finnish evidence", 40),
    ("Apply status", 15),
    ("Response status", 16),
    ("Source", 11),
    ("Link", 45),
    ("Apply link", 45),
    ("How to apply", 24),
    ("Email date", 12),
    ("Added on", 12),
    ("Tailored files", 40),
    ("Notes", 30),
]
HEADERS = [c for c, _ in COLUMNS]

FINNISH_VALUES = ["Yes", "Nice to have", "No", "Unknown"]
APPLY_VALUES = ["Not applied", "To apply", "Applied", "Skipped"]
RESPONSE_VALUES = ["No response", "Interview", "Offer", "Rejected", "Ghosted"]


class TrackerLocked(RuntimeError):
    pass


def make_job_id(link: str, title: str, company: str) -> str:
    """Stable id so the same job from two alert emails is stored once."""
    key = ""
    m = re.search(r"linkedin\.com/(?:comm/)?jobs/view/(\d+)", link or "")
    if m:
        key = "li:" + m.group(1)
    elif link:
        u = urlparse(link)
        key = (u.netloc + u.path).rstrip("/").lower()
    if not key:
        key = f"{title}|{company}".lower()
    return hashlib.sha1(key.encode()).hexdigest()[:10]


def _new_workbook(path: Path) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = SHEET
    ws.append(HEADERS)
    header_fill = PatternFill("solid", fgColor="1F4E78")
    for i, (_, width) in enumerate(COLUMNS, start=1):
        cell = ws.cell(row=1, column=i)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = header_fill
        cell.alignment = Alignment(vertical="center", wrap_text=True)
        ws.column_dimensions[get_column_letter(i)].width = width
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(COLUMNS))}1"

    def col(name: str) -> str:
        return get_column_letter(HEADERS.index(name) + 1)

    # Dropdowns
    for name, values in (
        ("Finnish required", FINNISH_VALUES),
        ("Apply status", APPLY_VALUES),
        ("Response status", RESPONSE_VALUES),
    ):
        dv = DataValidation(type="list", formula1='"' + ",".join(values) + '"', allow_blank=True)
        ws.add_data_validation(dv)
        dv.add(f"{col(name)}2:{col(name)}5000")

    # Colour the Finnish column: red = required, amber = nice to have, green = not needed
    fc = col("Finnish required")
    rng = f"{fc}2:{fc}5000"
    for value, colour in (("Yes", "F8CBAD"), ("Nice to have", "FFE699"), ("No", "C6EFCE")):
        ws.conditional_formatting.add(
            rng, FormulaRule(formula=[f'${fc}2="{value}"'], fill=PatternFill("solid", fgColor=colour))
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)


def _migrate(path: Path) -> None:
    """Rebuild an older tracker with the current columns, keeping every value by header name."""
    old = load_workbook(path)[SHEET]
    header = [c.value for c in old[1]]
    tmp = path.with_name(path.stem + ".migrating.xlsx")
    _new_workbook(tmp)
    wb = load_workbook(tmp)
    ws = wb[SHEET]
    for row in old.iter_rows(min_row=2):
        values = {header[i]: c for i, c in enumerate(row) if i < len(header) and header[i]}
        if not values.get("Job ID") or values["Job ID"].value in (None, ""):
            continue
        ws.append([values[h].value if h in values else None for h in HEADERS])
        for h in ("Link", "Apply link"):
            if h in values and values[h].value:
                cell = ws.cell(row=ws.max_row, column=HEADERS.index(h) + 1)
                cell.hyperlink = str(values[h].value)
                cell.style = "Hyperlink"
    _save(wb, path)
    tmp.unlink(missing_ok=True)


def _open(path: Path = None):
    path = path or config.JOBS_XLSX
    if not path.exists():
        _new_workbook(path)
    wb = load_workbook(path)
    header = [c.value for c in wb[SHEET][1]]
    if any(h not in header for h in HEADERS):
        _migrate(path)
        wb = load_workbook(path)
    return wb, wb[SHEET], path


def _save(wb, path: Path) -> None:
    try:
        wb.save(path)
    except PermissionError as e:
        raise TrackerLocked(
            f"Could not save {path}. Close it in Excel and run again."
        ) from e


def _rows(ws):
    header = [c.value for c in ws[1]]
    for row in ws.iter_rows(min_row=2):
        values = {header[i]: (c.value if c.value is not None else "") for i, c in enumerate(row) if i < len(header)}
        if values.get("Job ID"):
            yield row, values


def load_jobs(path: Path = None) -> list[dict]:
    _, ws, _ = _open(path)
    return [v for _, v in _rows(ws)]


def known_ids(path: Path = None) -> set[str]:
    return {j["Job ID"] for j in load_jobs(path)}


def get_job(job_id: str, path: Path = None) -> dict | None:
    for j in load_jobs(path):
        if j["Job ID"] == job_id:
            return j
    return None


def add_jobs(jobs: list[dict], path: Path = None) -> list[dict]:
    """Append jobs whose Job ID is not in the sheet yet. Returns the rows added."""
    wb, ws, path = _open(path)
    existing = {v["Job ID"] for _, v in _rows(ws)}
    added = []
    for job in jobs:
        if job["Job ID"] in existing:
            continue
        row = {h: "" for h in HEADERS}
        row.update({k: v for k, v in job.items() if k in row})
        row.setdefault("Apply status", "Not applied")
        row["Apply status"] = row["Apply status"] or "Not applied"
        row["Response status"] = row["Response status"] or "No response"
        row["Added on"] = date.today().isoformat()
        ws.append([row[h] for h in HEADERS])
        for h in ("Link", "Apply link"):
            if row[h]:
                cell = ws.cell(row=ws.max_row, column=HEADERS.index(h) + 1)
                cell.hyperlink = row[h]
                cell.style = "Hyperlink"
        existing.add(job["Job ID"])
        added.append(row)
    if added:
        _save(wb, path)
    return added


def update_job(job_id: str, path: Path = None, **fields) -> dict:
    """Change cells on one row, e.g. update_job(id, **{"Apply status": "Applied"})."""
    wb, ws, path = _open(path)
    header = [c.value for c in ws[1]]
    for row, values in _rows(ws):
        if values["Job ID"] == job_id:
            for name, value in fields.items():
                if name not in header:
                    raise KeyError(f"Unknown column: {name}")
                cell = row[header.index(name)]
                cell.value = value
                if name in ("Link", "Apply link") and str(value).startswith("http"):
                    cell.hyperlink = value
                    cell.style = "Hyperlink"
                values[name] = value
            _save(wb, path)
            return values
    raise KeyError(f"No job with id {job_id}")
