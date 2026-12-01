---
name: apply
description: Open a job's application form in Chrome and fill it in, stopping before the final submit so you can review and submit yourself.
argument-hint: "[company name]"
disable-model-invocation: true
---

Fill the application for: $ARGUMENTS

This needs Chrome with the Claude extension connected. If browser tools are not available, tell the user to quit and restart with `claude --chrome`, then stop.

1. Find the row for this company in `jobs_tracker.xlsx` (Status should be "Tailored"). Get the apply link and the folder in `applications/` for this job. If there is no tailored folder, tell the user to run `/tailor $ARGUMENTS` first and stop.
2. Read `applicant_details.yaml` for the answers.
3. Open the apply link in a new Chrome tab. If the page needs a login or account, ask the user to log in themselves, then continue when they say done.
4. Fill each field from `applicant_details.yaml`. Paste the text of `cover_note.md` into any cover letter box.
5. Resume upload: try to attach the `.docx` file in `applications/<folder>/`. If the upload cannot be done from here, tell the user the exact file path and ask the user to attach it themselves.
6. Questions with no answer in `applicant_details.yaml` (salary, notice period, diversity, yes/no screening questions): leave them empty and list them for the user. Never guess.
7. STOP before any Submit, Apply, Send or Finish button. Never click it.
8. Tell the user: "The form is filled. Please review every field and click Submit yourself." Then list what you filled and what you left for them.
9. When the user says they submitted it, set Status to "Applied" and Date applied to today in the tracker, and Next follow-up to 7 days from today.
