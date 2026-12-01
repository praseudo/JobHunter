# JobHunter: rules for Claude in this folder

This folder is the user's personal job search. They may be new to the terminal, so explain
things in plain words and keep replies short.

## Files
- `job_hunter.py` finds jobs for free and fills `jobs_tracker.xlsx`. Run it with `python job_hunter.py`.
- `jobs_tracker.xlsx` is the tracker. Never delete rows or overwrite what the user typed.
- `jds/` holds one file per job description.
- `resume.md` is the base resume. `my_facts.md` holds extra facts and things they have NOT done.
- `applicant_details.yaml` holds form answers.
- `applications/<company>-<role>/` holds the tailored resume, keywords.txt, cover note and gap notes per job.
- `ats_check.py` scores keyword coverage. `make_docx.py` makes the Word file.

## Hard rules
1. Never invent experience, numbers, tools, certifications or employers. Use only `resume.md` and `my_facts.md`. If a job asks for something they lack, say so in `gaps.md`. Do not add it to the resume.
2. Never click Submit, Apply, Send or any final button on an application. Fill the form, then stop and tell the user to review and submit themselves.
3. Never type passwords, OTPs or payment details. If a site needs a login, ask the user to log in.
4. Never pay any fee to any job site or recruiter. Flag it as a likely scam.
5. Writing style for anything they will send: plain, specific, no em dashes, no semicolons, no "Certainly" or "Absolutely".
6. Keep the tracker in sync: set Status to "Tailored" after tailoring. Only set "Applied" after they confirm they submitted.
