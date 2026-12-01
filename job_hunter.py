"""
JobHunter: finds new security jobs for free and adds them to jobs_tracker.xlsx.

How it works, in plain words:
  1. For every company in companies.yaml it asks that company's own job system
     (Greenhouse, Lever, Ashby, SmartRecruiters or Workday) for its open jobs.
     These systems publish their job lists as free public data, so this costs
     nothing and every job it finds is live on the company's own site right now.
  2. Optionally it also searches Naukri, Indeed and LinkedIn with the free JobSpy library.
  3. It keeps only jobs that match your titles, cities and date range (settings.yaml).
  4. It gives each job a rough match score, saves the full job description into
     the jds folder, and adds new jobs to jobs_tracker.xlsx. Jobs already in the
     tracker are skipped, and anything you typed in the tracker is kept.

Run it:   python job_hunter.py            (uses days_back from settings.yaml)
          python job_hunter.py --days 30  (first run, look back 30 days)
          python job_hunter.py --no-boards (skip Naukri/Indeed/LinkedIn)
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlparse

import requests
import yaml
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

HERE = Path(__file__).resolve().parent
TRACKER = HERE / "jobs_tracker.xlsx"
JD_DIR = HERE / "jds"
TIMEOUT = 25
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) JobHunter/1.0 (personal job search)",
    "Accept": "application/json",
}
OTHER_INDIAN_CITIES = [
    "pune", "mumbai", "chennai", "gurgaon", "gurugram", "noida", "delhi",
    "kolkata", "ahmedabad", "kochi", "jaipur", "chandigarh", "mohali", "vadodara",
]

COLUMNS = [
    "Found on", "Role", "Company", "Location", "Date posted", "Match /10",
    "Apply link", "Source", "Live check", "Status", "Date applied",
    "Referral contact", "Next follow-up", "Notes", "JD file", "Key",
]
STATUS_OPTIONS = ["Not applied", "Tailored", "Applied", "Referral asked",
                  "Interview", "Offer", "Rejected", "Skipped"]


# ---------------------------------------------------------------- helpers

def load_yaml(name: str) -> dict:
    path = HERE / name
    if not path.exists():
        sys.exit(f"Missing {name}. Put it in the same folder as job_hunter.py.")
    with path.open(encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def html_to_text(raw: str | None) -> str:
    if not raw:
        return ""
    text = html.unescape(raw)
    text = re.sub(r"(?i)<br\s*/?>|</p>|</li>|</h\d>|</div>", "\n", text)
    text = re.sub(r"(?i)<li[^>]*>", "- ", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text)
    text = re.sub(r"[ \t\xa0]+", " ", text)
    text = re.sub(r"\n\s*\n\s*\n+", "\n\n", text)
    return text.strip()


def parse_date(value) -> date | None:
    """Turns the many date styles job systems use into a date."""
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, (int, float)):
        if value != value:  # NaN from pandas
            return None
        seconds = value / 1000 if value > 10_000_000_000 else value
        return datetime.fromtimestamp(seconds, tz=timezone.utc).date()
    text = str(value).strip()
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).date()
    except ValueError:
        pass
    match = re.match(r"(\d{4}-\d{2}-\d{2})", text)
    if match:
        return date.fromisoformat(match.group(1))
    return None


def workday_posted_on(text: str | None) -> date | None:
    """Workday lists say 'Posted Today', 'Posted Yesterday', 'Posted 5 Days Ago', 'Posted 30+ Days Ago'."""
    if not text:
        return None
    low = text.lower()
    today = date.today()
    if "today" in low:
        return today
    if "yesterday" in low:
        return today - timedelta(days=1)
    match = re.search(r"(\d+)\+?\s*day", low)
    if match:
        days = int(match.group(1))
        if "+" in low:
            days += 1  # "30+ days" means older than 30
        return today - timedelta(days=days)
    return None


def norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).strip()


def job_key(company: str, title: str) -> str:
    return f"{norm(company)}|{norm(title)}"


def slugify(text: str, limit: int = 60) -> str:
    return re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")[:limit] or "job"


def get_json(url: str, **kwargs):
    response = requests.get(url, headers=HEADERS, timeout=TIMEOUT, **kwargs)
    response.raise_for_status()
    return response.json()


def post_json(url: str, payload: dict):
    response = requests.post(url, json=payload, timeout=TIMEOUT,
                             headers={**HEADERS, "Content-Type": "application/json"})
    response.raise_for_status()
    return response.json()


def make_job(company, title, location, posted, url, source, description, live_check):
    return {
        "company": company or "",
        "title": (title or "").strip(),
        "location": (location or "").strip(),
        "posted": posted,
        "url": url or "",
        "source": source,
        "description": description or "",
        "live_check": live_check,
    }


# ---------------------------------------------------------------- company job systems

def fetch_greenhouse(entry: dict) -> list[dict]:
    data = get_json(f"https://boards-api.greenhouse.io/v1/boards/{entry['id']}/jobs",
                    params={"content": "true"})
    jobs = []
    for item in data.get("jobs", []):
        posted = parse_date(item.get("first_published") or item.get("updated_at"))
        jobs.append(make_job(entry["name"], item.get("title"),
                             (item.get("location") or {}).get("name", ""), posted,
                             item.get("absolute_url"), "Greenhouse",
                             html_to_text(item.get("content")),
                             "Live on company job board (Greenhouse)"))
    return jobs


def fetch_lever(entry: dict) -> list[dict]:
    items = []
    for host in ("api.lever.co", "api.eu.lever.co"):
        try:
            items = get_json(f"https://{host}/v0/postings/{entry['id']}", params={"mode": "json"})
            break
        except requests.HTTPError:
            continue
    jobs = []
    for item in items or []:
        cats = item.get("categories") or {}
        location = ", ".join(cats.get("allLocations") or []) or cats.get("location", "")
        parts = [item.get("descriptionPlain", "")]
        for block in item.get("lists") or []:
            parts.append(block.get("text", ""))
            parts.append(html_to_text(block.get("content")))
        parts.append(item.get("additionalPlain", ""))
        jobs.append(make_job(entry["name"], item.get("text"), location,
                             parse_date(item.get("createdAt")), item.get("hostedUrl"),
                             "Lever", "\n".join(p for p in parts if p),
                             "Live on company job board (Lever)"))
    return jobs


def fetch_ashby(entry: dict) -> list[dict]:
    data = get_json(f"https://api.ashbyhq.com/posting-api/job-board/{entry['id']}")
    jobs = []
    for item in data.get("jobs", []):
        if item.get("isListed") is False:
            continue
        locations = [item.get("location") or ""]
        for extra in item.get("secondaryLocations") or []:
            locations.append(extra.get("location", ""))
        location = ", ".join(l for l in locations if l)
        if item.get("isRemote") and "remote" not in location.lower():
            location += " (Remote)"
        jobs.append(make_job(entry["name"], item.get("title"), location,
                             parse_date(item.get("publishedAt")), item.get("jobUrl"),
                             "Ashby", item.get("descriptionPlain") or html_to_text(item.get("descriptionHtml")),
                             "Live on company job board (Ashby)"))
    return jobs


def fetch_smartrecruiters(entry: dict) -> list[dict]:
    company_id = entry["id"]
    base = f"https://api.smartrecruiters.com/v1/companies/{company_id}/postings"
    items, offset = [], 0
    while True:
        data = get_json(base, params={"q": "security", "limit": 100, "offset": offset})
        content = data.get("content", [])
        items.extend(content)
        offset += len(content)
        if not content or offset >= data.get("totalFound", 0) or offset >= 500:
            break
    jobs = []
    for item in items:
        loc = item.get("location") or {}
        location = loc.get("fullLocation") or ", ".join(
            x for x in [loc.get("city"), loc.get("region"), loc.get("country")] if x)
        if loc.get("remote"):
            location += " (Remote)"
        job = make_job(entry["name"], item.get("name"), location,
                       parse_date(item.get("releasedDate")),
                       f"https://jobs.smartrecruiters.com/{company_id}/{item.get('id')}",
                       "SmartRecruiters", "", "Live on company job board (SmartRecruiters)")
        job["_detail"] = f"{base}/{item.get('id')}"
        jobs.append(job)
    return jobs


def smartrecruiters_description(job: dict) -> None:
    try:
        detail = get_json(job["_detail"])
        sections = (detail.get("jobAd") or {}).get("sections") or {}
        text = "\n\n".join(html_to_text((sections.get(k) or {}).get("text"))
                           for k in ("jobDescription", "qualifications", "additionalInformation"))
        job["description"] = text.strip()
        job["url"] = detail.get("postingUrl") or job["url"]
    except requests.RequestException:
        pass


def parse_workday_url(url: str) -> tuple[str, str, str]:
    """https://acme.wd5.myworkdayjobs.com/en-US/careers -> (base, tenant, site)"""
    parsed = urlparse(url)
    tenant = parsed.netloc.split(".")[0]
    parts = [p for p in parsed.path.split("/") if p]
    if parts and re.fullmatch(r"[a-z]{2}-[A-Z]{2}", parts[0]):
        parts = parts[1:]
    if not parts:
        raise ValueError(f"Could not read the site name from {url}")
    return f"{parsed.scheme}://{parsed.netloc}", tenant, parts[0]


def fetch_workday(entry: dict) -> list[dict]:
    base, tenant, site = parse_workday_url(entry["url"])
    api = f"{base}/wday/cxs/{tenant}/{site}"
    jobs, offset = [], 0
    while offset < 200:
        data = post_json(f"{api}/jobs", {"appliedFacets": {}, "limit": 20,
                                         "offset": offset, "searchText": "security"})
        postings = data.get("jobPostings") or []
        for item in postings:
            path = item.get("externalPath", "")
            job = make_job(entry["name"], item.get("title"), item.get("locationsText", ""),
                           workday_posted_on(item.get("postedOn")),
                           f"{base}/{site}{path}", "Workday", "",
                           "Live on company job board (Workday)")
            job["_detail"] = f"{api}{path}"
            jobs.append(job)
        offset += len(postings)
        if not postings or offset >= data.get("total", 0):
            break
        time.sleep(0.5)
    return jobs


def workday_description(job: dict) -> None:
    try:
        info = get_json(job["_detail"]).get("jobPostingInfo") or {}
        job["description"] = html_to_text(info.get("jobDescription"))
        locations = [info.get("location")] + list(info.get("additionalLocations") or [])
        job["location"] = ", ".join(l for l in locations if l) or job["location"]
        job["posted"] = parse_date(info.get("startDate")) or job["posted"]
        job["url"] = info.get("externalUrl") or job["url"]
    except requests.RequestException:
        pass


FETCHERS = {
    "greenhouse": fetch_greenhouse,
    "lever": fetch_lever,
    "ashby": fetch_ashby,
    "smartrecruiters": fetch_smartrecruiters,
    "workday": fetch_workday,
}


# ---------------------------------------------------------------- job boards (JobSpy)

def fetch_job_boards(settings: dict, days: int) -> list[dict]:
    try:
        from jobspy import scrape_jobs
    except ImportError:
        print("  JobSpy is not installed, skipping job boards. Run: pip install python-jobspy")
        return []
    jobs = []
    for term in settings.get("job_board_searches", []):
        for city in settings.get("job_board_cities", []):
            try:
                frame = scrape_jobs(
                    site_name=settings.get("job_boards", ["naukri", "indeed", "linkedin"]),
                    search_term=term, location=city,
                    results_wanted=int(settings.get("results_per_search", 15)),
                    hours_old=days * 24, country_indeed="India", verbose=0,
                )
            except Exception as exc:  # job boards change often, never let them stop the run
                print(f"  Job boards: '{term}' in {city} failed ({str(exc)[:80]}). Skipping.")
                continue
            for row in frame.to_dict("records"):
                location = row.get("location")
                if isinstance(location, dict):
                    location = ", ".join(str(v) for v in location.values() if v)
                site = str(row.get("site") or "job board").title()
                url = row.get("job_url_direct") if isinstance(row.get("job_url_direct"), str) else None
                jobs.append(make_job(row.get("company") or "", row.get("title"),
                                     str(location or city), parse_date(row.get("date_posted")),
                                     url or row.get("job_url"), site,
                                     row.get("description") if isinstance(row.get("description"), str) else "",
                                     f"Listed on {site}. Check on company site before applying"))
            time.sleep(2)
    return jobs


# ---------------------------------------------------------------- filtering and scoring

def title_ok(title: str, settings: dict) -> bool:
    low = title.lower()
    if any(word in low for word in settings.get("title_must_not_include", [])):
        return False
    return any(word in low for word in settings.get("title_must_include", []))


def location_ok(location: str, settings: dict) -> bool:
    low = location.lower()
    if any(city in low for city in settings.get("locations", [])):
        return True
    if "india" in low or re.search(r"\bind\b", low):
        if settings.get("include_remote_india", True) and "remote" in low:
            return True
        # "India" with no city named at all
        return not any(city in low for city in OTHER_INDIAN_CITIES) and len(low) <= 20
    return False


def rough_score(job: dict, settings: dict) -> int:
    title = job["title"].lower()
    text = job["description"].lower()
    score = 3
    if any(w in title for w in ["product security", "application security", "appsec",
                                "security architect", "psirt"]):
        score += 2
    if any(w in title for w in ["manager", "lead", "principal", "staff", "head", "director",
                                "senior", "sr", "architect"]):
        score += 2
    hits = sum(1 for kw in settings.get("profile_keywords", []) if kw in text)
    score += min(3, hits // 3)
    years = [int(y) for y in re.findall(r"(\d{1,2})\s*\+?\s*(?:-\s*\d+\s*)?(?:years|yrs)", text)]
    years = [y for y in years if y <= 25]
    if years and max(years) < 5:
        score -= 2
    if not job["description"]:
        score -= 1
    return max(1, min(10, score))


def experience_hint(text: str) -> str:
    match = re.search(r"(\d{1,2}\s*\+?\s*(?:-|to)?\s*\d{0,2}\s*\+?\s*(?:years|yrs))", text, re.I)
    return match.group(1).strip() if match else ""


# ---------------------------------------------------------------- tracker

def load_tracker():
    if TRACKER.exists():
        book = load_workbook(TRACKER)
        sheet = book["Jobs"] if "Jobs" in book.sheetnames else book.active
        header = [c.value for c in sheet[1]]
        if "Key" in header:
            key_col = header.index("Key") + 1
            keys = {sheet.cell(row=r, column=key_col).value
                    for r in range(2, sheet.max_row + 1)}
            return book, sheet, {k for k in keys if k}
    book = Workbook()
    sheet = book.active
    sheet.title = "Jobs"
    sheet.append(COLUMNS)
    return book, sheet, set()


def style_tracker(sheet) -> None:
    widths = {"A": 12, "B": 46, "C": 22, "D": 30, "E": 12, "F": 10, "G": 12, "H": 16,
              "I": 34, "J": 15, "K": 13, "L": 22, "M": 14, "N": 30, "O": 34, "P": 10}
    for col, width in widths.items():
        sheet.column_dimensions[col].width = width
    for cell in sheet[1]:
        cell.font = Font(bold=True)
        cell.fill = PatternFill("solid", fgColor="EDEDED")
    sheet.freeze_panes = "C2"
    sheet.column_dimensions["P"].hidden = True
    sheet.data_validations.dataValidation = []
    rule = DataValidation(type="list", formula1='"' + ",".join(STATUS_OPTIONS) + '"',
                          allow_blank=True)
    sheet.add_data_validation(rule)
    rule.add("J2:J2000")
    sheet.auto_filter.ref = f"A1:O{max(sheet.max_row, 2)}"


def save_description(job: dict) -> str:
    JD_DIR.mkdir(exist_ok=True)
    name = f"{slugify(job['company'], 25)}--{slugify(job['title'], 60)}.md"
    path = JD_DIR / name
    posted = job["posted"].isoformat() if job["posted"] else "unknown"
    path.write_text(
        f"# {job['title']}\n\n"
        f"- Company: {job['company']}\n- Location: {job['location']}\n"
        f"- Posted: {posted}\n- Apply link: {job['url']}\n- Source: {job['source']}\n"
        f"- Live check: {job['live_check']}\n- Rough match score: {job['score']}/10\n\n"
        f"## Job description\n\n{job['description'] or '(No description was available. Open the apply link.)'}\n",
        encoding="utf-8",
    )
    return f"jds/{name}"


# ---------------------------------------------------------------- main

def main() -> None:
    parser = argparse.ArgumentParser(description="Find new security jobs for free.")
    parser.add_argument("--days", type=int, help="How many days back to look")
    parser.add_argument("--no-boards", action="store_true", help="Skip Naukri, Indeed and LinkedIn")
    parser.add_argument("--only", help="Check just one company by name, to test a new entry")
    args = parser.parse_args()

    settings = load_yaml("settings.yaml")
    companies = load_yaml("companies.yaml").get("companies", [])
    if args.only:
        companies = [c for c in companies if norm(c.get("name", "")) == norm(args.only)]
        if not companies:
            sys.exit(f"No company called '{args.only}' in companies.yaml")
        args.no_boards = True
    days = args.days or int(settings.get("days_back", 3))
    oldest = date.today() - timedelta(days=days)
    print(f"\nJobHunter: looking for jobs posted since {oldest:%d %b %Y} ({days} days)\n")

    found: list[dict] = []
    for entry in companies:
        kind = (entry.get("type") or "").lower()
        fetcher = FETCHERS.get(kind)
        if not fetcher:
            print(f"  {entry.get('name')}: unknown type '{kind}', skipped")
            continue
        try:
            jobs = fetcher(entry)
        except requests.HTTPError as exc:
            code = exc.response.status_code if exc.response is not None else "?"
            print(f"  {entry['name']}: not found (error {code}). Check its id in companies.yaml")
            continue
        except (requests.RequestException, ValueError) as exc:
            print(f"  {entry['name']}: could not connect ({str(exc)[:70]})")
            continue
        # Workday shows "3 Locations" in its list, so those are checked again after the details load
        kept = [j for j in jobs if title_ok(j["title"], settings) and (
            location_ok(j["location"], settings)
            or re.fullmatch(r"\d+ locations", j["location"].lower()))]
        print(f"  {entry['name']}: {len(jobs)} jobs checked, {len(kept)} match your titles and cities")
        found.extend(kept)

    if settings.get("use_job_boards") and not args.no_boards:
        print("\n  Searching Naukri, Indeed and LinkedIn (this takes a minute)...")
        board_jobs = [j for j in fetch_job_boards(settings, days)
                      if title_ok(j["title"], settings) and location_ok(j["location"], settings)]
        print(f"  Job boards: {len(board_jobs)} matching jobs")
        found.extend(board_jobs)

    book, sheet, known = load_tracker()
    new_jobs, seen_now = [], set()
    for job in found:
        key = job_key(job["company"], job["title"])
        if key in known or key in seen_now:
            continue
        # Workday and SmartRecruiters lists have no description, so fetch it now (still free)
        if job.get("_detail") and job["source"] == "Workday":
            workday_description(job)
            time.sleep(0.3)
        elif job.get("_detail"):
            smartrecruiters_description(job)
        if job["posted"] and job["posted"] < oldest:
            continue
        if not location_ok(job["location"], settings):
            continue
        seen_now.add(key)
        job["key"] = key
        job["score"] = rough_score(job, settings)
        new_jobs.append(job)

    new_jobs.sort(key=lambda j: (j["score"], j["posted"] or date.min), reverse=True)
    today_text = date.today().isoformat()
    for job in new_jobs:
        jd_file = save_description(job)
        exp = experience_hint(job["description"])
        sheet.append([
            today_text, job["title"], job["company"], job["location"],
            job["posted"].isoformat() if job["posted"] else "",
            job["score"], "Open", job["source"], job["live_check"], "Not applied",
            "", "", "", f"Experience: {exp}" if exp else "", jd_file, job["key"],
        ])
        link_cell = sheet.cell(row=sheet.max_row, column=7)
        link_cell.hyperlink = job["url"]
        link_cell.font = Font(color="0563C1", underline="single")
        for col in (2, 4, 9, 14):
            sheet.cell(row=sheet.max_row, column=col).alignment = Alignment(wrap_text=True, vertical="top")

    style_tracker(sheet)
    try:
        book.save(TRACKER)
        saved_to = TRACKER.name
    except PermissionError:
        backup = HERE / f"jobs_tracker_new_{today_text}.xlsx"
        book.save(backup)
        saved_to = f"{backup.name} (close jobs_tracker.xlsx next time, then copy these rows in)"

    print(f"\nDone. {len(new_jobs)} new jobs added to {saved_to}")
    for job in new_jobs[:5]:
        print(f"  {job['score']}/10  {job['company']}: {job['title']} ({job['location']})")
    if new_jobs:
        print("\nNext: open Claude Code in this folder and type  /tailor  to tailor your resume for the top jobs.")
    (HERE / "last_run.json").write_text(json.dumps(
        {"ran_at": datetime.now().isoformat(timespec="seconds"), "days": days,
         "new_jobs": [{"company": j["company"], "title": j["title"], "score": j["score"],
                       "url": j["url"]} for j in new_jobs]}, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
