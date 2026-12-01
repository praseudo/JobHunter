# JobHunter: free AI job search automation with Claude Code

Find fresh jobs on company career pages every morning, tailor your resume for each one with an ATS keyword check, and let Claude fill the application form. You review and click Submit yourself.

No paid job tools. No scraping credits. It runs on your own Mac.

[![Watch the full setup video on YouTube](docs/thumbnail.jpg)]([https://www.youtube.com/watch?v=94B8MHY-En4])

▶️ **[Watch the full setup video on YouTube]([YOUR_VIDEO_LINK](https://www.youtube.com/watch?v=94B8MHY-En4))**. It covers the setup, the first run, `/tailor` and `/apply` step by step.

---

## What it does

| Step | Command | What happens |
|---|---|---|
| 1. Find | `bash run.sh` | Checks the official job systems of your chosen companies (Greenhouse, Lever, Ashby, SmartRecruiters, Workday), plus optional Naukri, Indeed and LinkedIn searches. Keeps only your titles, cities and date range, scores every job out of 10 and adds the new ones to `jobs_tracker.xlsx`. |
| 2. Tailor | `/tailor` | Claude picks the best matches, pulls the ATS keywords from each job description, rewrites your resume using **only true facts**, shows the ATS score before and after, writes a short cover note and a gaps file, and saves a Word resume. |
| 3. Apply | `/apply <company>` | Claude opens the form in Chrome and fills it from your saved answers, then **stops before Submit** so you check everything and submit yourself. |
| Daily | `bash schedule.sh` | Runs the finder every morning at 8:30 AM and shows a Mac notification. |

## Why it is different

- **Free.** The company job systems publish their openings as public data, so checking them costs nothing.
- **Fresh.** Every job comes from the company's own careers board, so it is live right now, not a stale repost.
- **Honest by design.** Claude may only use your `resume.md` and `my_facts.md`. Anything you have not done goes into `gaps.md`, never into your resume.
- **You stay in control.** Claude never clicks Submit and never types passwords, OTPs or payment details.

## What you need

- A Mac (macOS) with Python 3.10 or newer
- [Claude Code](https://docs.claude.com/en/docs/claude-code/overview) on a Claude plan
- Google Chrome with the Claude extension, for `/apply`

## Setup (about 10 minutes)

```bash
git clone https://github.com/praseudo/JobHunter.git ~/JobHunter
cd ~/JobHunter
bash setup.sh
```

`setup.sh` creates a private Python environment, installs the free libraries, and copies the example files from `examples/` into your own private files.

Then fill in these three files with your details:

| File | What goes in it |
|---|---|
| `resume.md` | Your base resume in simple Markdown |
| `my_facts.md` | Extra true facts Claude may use, and a list of things you have **not** done |
| `applicant_details.yaml` | Answers for application forms (name, email, notice period and so on) |

Then change `settings.yaml` (job titles, cities, keywords) and `companies.yaml` (companies to check) to fit your search. The included values are an example for product security roles in Hyderabad and Bengaluru.

## First run

```bash
bash run.sh --days 30
```

Then open Claude Code in the folder:

```bash
claude --chrome
```

and type:

```
/find-jobs          summarise the new jobs
/tailor             tailor your resume for the top 3 jobs
/apply <company>    fill that company's form, stop before Submit
/add-company <name> add a new company to the daily check
```

## Run it every morning

```bash
bash schedule.sh       # turn on (8:30 AM daily)
bash schedule.sh off   # turn off
```

Keep the folder in your home folder (`~/JobHunter`), because macOS blocks background tasks inside Documents, Desktop and Downloads.

## Your data stays private

Your resume, facts, form answers, tracker, job descriptions and tailored applications are all listed in `.gitignore`, so they never get committed. Do not remove those lines if you fork this repo.

## Files

```
job_hunter.py        the free job finder
ats_check.py         ATS keyword coverage score
make_docx.py         turns the tailored Markdown resume into a Word file
settings.yaml        titles, cities, keywords, job boards
companies.yaml       companies to check every run
CLAUDE.md            the rules Claude follows in this folder
.claude/skills/      the /find-jobs, /tailor, /apply and /add-company commands
examples/            templates for your private files
```

## Good to know

- The job board search uses the open source [JobSpy](https://github.com/speedyapply/JobSpy) library. Boards change often, so a board search can fail now and then. The script skips it and carries on. Set `use_job_boards: false` in `settings.yaml` to turn them off.
- Respect each site's terms of use. This tool is for your own job search, at a gentle pace, not for bulk scraping.
- Always read the tailored resume before you send it. You are responsible for what you submit.

## Credits

Built by Prasanth Reddy Namilikonda for the **DeDefence** YouTube channel.
If it helped you land interviews, star the repo and share the video with a friend who is job hunting.

[![Watch on YouTube](https://img.shields.io/badge/Watch%20the%20setup%20video-YouTube-red?logo=youtube)]([YOUR_VIDEO_LINK](https://www.youtube.com/watch?v=94B8MHY-En4))

## License

MIT. See [LICENSE](LICENSE).
