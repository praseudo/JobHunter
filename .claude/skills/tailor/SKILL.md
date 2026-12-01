---
name: tailor
description: Tailor the user's resume for chosen jobs with an ATS keyword check, and write a cover note, using only true facts.
argument-hint: "[company names, or empty for the top 3 untailored jobs]"
disable-model-invocation: true
---

Tailor applications for: $ARGUMENTS

## Pick the jobs
- If company names were given above, use the matching rows in `jobs_tracker.xlsx`.
- If nothing was given, pick the 3 rows with the highest "Match /10" whose Status is "Not applied" and score is 7 or more.
- Read the tracker with Python (openpyxl). Show the chosen jobs in one line each before you start.

## For each job

### 1. Read
- Its job description file (column "JD file"). If the description is empty, fetch the apply link with WebFetch and use that text.
- `resume.md` and `my_facts.md`. These are the ONLY allowed facts. The "Things I have NOT done" list must never appear as a claim.
- Create the folder `applications/<company>-<short-role>/` (lowercase, hyphens).

### 2. Pick the ATS keywords
Write `keywords.txt` in that folder: the 15 to 20 terms a recruiter for THIS job would search for, most important first.
- Take them from the job description: the exact job title, required skills, tools, frameworks, standards, certifications, domains (for example "PSIRT", "threat modeling", "OWASP ASVS", "AWS", "CVSS", "vulnerability management", "people management").
- Use the job description's own spelling. Put other spellings of the same thing on the same line, separated by " | ", for example `threat modeling | threat modelling | threat model`.
- Skip soft words like "team player" or "passionate".

### 3. Check the base resume
Run `python ats_check.py applications/<folder>/keywords.txt resume.md` and note the starting coverage.

### 4. Write the tailored resume
Write `applications/<folder>/resume.md`, the full resume, with these changes:
- **Headline:** use the job's exact title words where they are true for the user (for example "Product Security Engineering Manager" when they manage a security team). If the exact title would overstate their level, use the closest true wording.
- **Profile:** 4 to 5 sentences aimed at this job, containing the top 5 keywords they truly have.
- **Core Skills:** reordered so the job's keywords come first, written with the job description's spelling.
- **Two latest roles:** bullets reworded and reordered so each top keyword they have appears in a real achievement, not just in the skills list.
- **Missing keywords:** add a keyword only if `resume.md` or `my_facts.md` clearly backs it up (for example the job says "vulnerability management" and their resume says "risk-based remediation" of vulnerabilities). Never add a keyword they cannot back up. Those go to `gaps.md`.
- **ATS-safe format:** keep the standard headings (Profile, Core Skills, Experience, Certifications, Bug Bounty and Community, Education), plain bullets, dates written as "Mon YYYY to Mon YYYY", no tables, no columns, no icons. Spell out an abbreviation once if the job uses the long form (for example "Software Composition Analysis (SCA)").
- Certifications reordered so the ones the job mentions come first. Everything else kept.

### 5. Check again
Run `python ats_check.py applications/<folder>/keywords.txt applications/<folder>/resume.md`.
- Aim for 80% or more. If it is lower, look again only at missing keywords they truly have, and work them into real bullets.
- Never push the score up with keywords they cannot back up. A lower honest score is fine.

### 6. Write the cover note and gaps
- `cover_note.md`: about 130 words, first person, plain, specific to this job. Use the job's exact title and 2 or 3 of its top keywords naturally. End with "Thanks, <full_name from applicant_details.yaml>".
- `gaps.md`: the final ATS score line, the missing keywords, and for each one an honest line on how to talk about it in an interview.

### 7. Make the Word file
Run `python make_docx.py applications/<folder>/resume.md <Full_Name>_<Company>.docx`
(take the name from `full_name` in applicant_details.yaml, underscores, no spaces, for example `Jane_Doe_Acme.docx`).
Keep the whole file name at 45 characters or less, including `.docx`. Job portals reject long file names.
If the company name makes it too long, shorten the company (for example `ThermoFisher`, `SP_Global`). Do not add the role.

### 8. Update the tracker
Set that row's Status to "Tailored" and write "ATS <hit>/<total> (<percent>%)" at the start of its Notes cell, keeping the rest of the cell. Keep all other cells as they are. If the file is open in Excel and cannot be saved, tell the user to close it and run `/tailor` again.

## Finish
Show a short table: company, role, ATS before, ATS after, biggest gap, Word file name.
Remind the user to read each resume once before sending. No em dashes and no semicolons in anything you write.
