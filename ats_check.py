"""
ATS keyword check: how many of a job's important keywords your resume contains.

Use:  python ats_check.py applications/acme-appsec-lead/keywords.txt applications/acme-appsec-lead/resume.md

keywords.txt has one keyword per line. You can list spellings that mean the same thing
on one line, separated by " | ", for example:
    threat modeling | threat modelling | threat model
    OWASP ASVS | ASVS
The keyword counts as covered if any of its spellings is in the resume.
Lines starting with # are ignored.
"""
import re
import sys
from pathlib import Path


def normalise(text: str) -> str:
    text = text.lower().replace("&", " and ")
    return re.sub(r"[^a-z0-9+#./]+", " ", text)


def found(term: str, resume: str) -> bool:
    term = normalise(term).strip()
    if not term:
        return False
    return re.search(r"(?<![a-z0-9])" + re.escape(term) + r"(?![a-z0-9])", resume) is not None


def check(keywords_file: Path, resume_file: Path) -> tuple[int, int, list[str], list[str]]:
    resume = " " + normalise(resume_file.read_text(encoding="utf-8")) + " "
    covered, missing = [], []
    for raw in keywords_file.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        spellings = [s.strip() for s in line.split("|")]
        (covered if any(found(s, resume) for s in spellings) else missing).append(spellings[0])
    return len(covered), len(covered) + len(missing), covered, missing


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("Use: python ats_check.py keywords.txt resume.md")
    hit, total, covered, missing = check(Path(sys.argv[1]), Path(sys.argv[2]))
    percent = round(100 * hit / total) if total else 0
    print(f"ATS keyword coverage: {hit} of {total} ({percent}%)")
    print("Covered: " + (", ".join(covered) or "none"))
    print("Missing: " + (", ".join(missing) or "none"))
