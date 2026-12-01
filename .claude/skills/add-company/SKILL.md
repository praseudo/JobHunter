---
name: add-company
description: Find which job system a company uses and add it to companies.yaml so the free job finder checks it every day.
argument-hint: "[company name]"
disable-model-invocation: true
---

Add this company to the daily check: $ARGUMENTS

1. Find the company's official careers page (WebSearch "<company> careers India", prefer the company's own domain).
2. Open it with WebFetch and look for links to these job systems, then pick the id:
   - `job-boards.greenhouse.io/<id>` or `boards.greenhouse.io/<id>` or `boards-api.greenhouse.io/v1/boards/<id>` -> type greenhouse
   - `jobs.lever.co/<id>` -> type lever
   - `jobs.ashbyhq.com/<id>` -> type ashby
   - `jobs.smartrecruiters.com/<id>` or `careers.smartrecruiters.com/<id>` -> type smartrecruiters (the id is case-sensitive)
   - `<tenant>.wd<N>.myworkdayjobs.com/<site>` -> type workday, store the url `https://<tenant>.wd<N>.myworkdayjobs.com/<site>` (drop any `en-US/` part)
   If the careers page does not show one, open one of its job links, or search `site:myworkdayjobs.com <company>` and `site:job-boards.greenhouse.io <company>`.
3. If the company uses none of these (its own custom site, such as Google, Amazon, Microsoft, Apple), do not add it. Tell the user to check that site by hand once a week, or rely on the Naukri and LinkedIn search.
4. Add one line to `companies.yaml` in the right group, in the same style as the others.
5. Test it: `python job_hunter.py --only "<name>" --days 30`. If it prints "not found", fix the id and test again.
6. Tell the user in one line what you added and how many matching jobs the test found.
