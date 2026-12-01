# ApplyCrew: a job-hunt assistant agent

A small multi-agent job-hunt assistant built on the Claude API. It reads your **Duunitori** and
**LinkedIn** job-alert emails from Gmail, writes every job into an Excel tracker, flags **whether the
job requires Finnish**, and tailors an ATS-friendly CV and cover letter for each job you can apply to.

🇻🇳 Hướng dẫn tiếng Việt: [HUONG-DAN.md](HUONG-DAN.md)

Two ways to run it:
- **Python app** (this folder): `python main.py run` on your own computer, described below.
- **Inside Claude, no code**: give Claude the Gmail connector and follow
  [`claude-runbook/RUNBOOK.md`](claude-runbook/RUNBOOK.md) on a schedule.

## Agents

One main agent runs your job search plan and directs two sub-agents:

```
Steve, main agent (orchestrator.py)  ── owns the master plan, decides what to do next
 ├── An, scraper (scraper_agent.py)   ── Gmail alerts (Duunitori, LinkedIn) → data/jobs.xlsx
 │                                       + checks whether each job requires Finnish
 └── Rosie, tailor (tailor_agent.py)  ── your CV library + your rules + the job posting
                                         → one folder per job, e.g. Auto-Apply/Jobs/2026 Acme Data Analyst 15.12.2026/
                                              Your Name - Data Analyst - CV.docx
                                              Your Name - Data Analyst - Cover letter.docx
                                              notes.md
```

## What ends up in the Excel file (`data/jobs.xlsx`)

| Column | Filled by | Notes |
|---|---|---|
| Job ID | bot | Short id you use in commands |
| Job title, Company, Location, Deadline, Field | bot | From the alert email, improved from the job page when it can be read |
| **Finnish required** | bot | `Yes` (red), `Nice to have` (amber), `No` (green), `Unknown` |
| Finnish evidence | bot | The sentence or reason behind the decision |
| Apply status | you / bot | Dropdown: Not applied, To apply, Applied, Skipped |
| Response status | you | Dropdown: No response, Interview, Offer, Rejected, Ghosted |
| Source, Link, Email date, Added on | bot | |
| Tailored files | bot | Folder with the tailored CV and letter |
| Notes | you | |

A later scrape only adds new rows. It never overwrites the status columns or notes you typed.
Close the file in Excel while the bot runs, or it cannot save.

## The master plan (what `python main.py run` does)

1. Scrape new alert emails into the tracker.
2. List open jobs.
3. Rank them: Finnish `No` first, then `Nice to have`, `Unknown`, and `Yes` last; sooner deadlines first; expired jobs skipped.
4. Tailor a CV and cover letter for every job that doesn't need Finnish and has no files yet.
5. Print a short report with Job IDs.

You can change the plan in plain words: `python main.py run "only scrape, don't tailor anything"`, or edit `MASTER_PLAN` in `autobot/orchestrator.py`.

## Setup (about 15 minutes, once)

You need Python 3.10 or newer.

**1. Install**

```bash
git clone https://github.com/steveho996/ApplyCrew-Job-Hunt-Assistant-Agent-Team.git
cd ApplyCrew-Job-Hunt-Assistant-Agent-Team
python -m venv .venv
# Windows: .venv\Scripts\activate      macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

**2. Claude API key**

Create a key at https://platform.claude.com/ (Settings → API keys). Copy `.env.example` to `.env` and paste the key after `ANTHROPIC_API_KEY=`.

**3. Gmail access (read-only)**

1. Go to https://console.cloud.google.com/, create a project (any name).
2. *APIs & Services → Library*: enable **Gmail API**.
3. *APIs & Services → OAuth consent screen*: choose **External**, fill in the app name and your email, and add **your Gmail address** under **Test users** (without this, Google blocks the sign-in).
4. *APIs & Services → Credentials → Create credentials → OAuth client ID*, type **Desktop app**. Download the JSON and save it as `credentials.json` in this folder.
5. Make sure `.env` has `AUTOBOT_GMAIL_ACCOUNT=your.name@gmail.com`. The first `scrape` or `run` opens your browser: pick that account and allow read-only access. Google may warn that the app isn't verified; click *Continue*, since it's your own app. A `token.json` is saved so you don't have to sign in again.
6. If you sign in with a different account by mistake, the bot says so, deletes the token, and asks you to run again. To switch accounts later, delete `token.json`.

The bot only asks for `gmail.readonly`: it cannot send, delete or change mail.

**4. Your CVs and tailoring rules**

The tailor agent learns about you from the CVs and cover letters you already have. In `.env`:

- `AUTOBOT_CV_LIBRARY` points at your CV folder. It expects category subfolders (e.g. Data, Marketing, Other) and picks the one that matches each job's title and field. From that folder it reads your most recent files whose names contain "CV" or "cover letter" (.docx, .pdf). Folders named in `AUTOBOT_CV_LIBRARY_SKIP` are ignored.
- `AUTOBOT_APPLICATIONS_DIR` is where every new job's folder goes, named like `2026 Acme Data Analyst 15.12.2026` (the date is the deadline, or today if none).
- `AUTOBOT_CANDIDATE_NAME` sets the file names (`Your Name - Data Analyst - CV.docx`) and the letter header; `AUTOBOT_CONTACT_LINES` sets the contact block in the letter.
- In `cv/`, copy `cv_fixed_blocks.example.md` → `cv_fixed_blocks.md` and `personal_traits.example.md` → `personal_traits.md`, and fill in your own details. Edit `cv/tailor_instructions.md` to your taste.
- Optional: a master CV at `cv/base_cv.docx` is always read first.

Everything personal (`.env`, `credentials.json`, `token.json`, `cv/*` except the examples, `data/`, `output/`, `.xlsx`, `.docx`, `.pdf`) is in `.gitignore`, so it stays on your computer if you fork this repo.

The agent only reorders and rewords what is in your documents, never invents experience, and lists gaps and the source files it used in `notes.md`.

**5. Check it works (no API calls)**

```bash
python -m pytest -q tests
```

## Daily use

```bash
python main.py run                      # main agent runs the whole plan
python main.py chat                     # talk to it: "show jobs without Finnish", "tailor 3fa9c01b2e"
python main.py scrape --days 14         # only the scraper sub-agent
python main.py list --no-finnish --open # jobs you can apply to without Finnish
python main.py tailor 3fa9c01b2e --extra "stress my warehouse experience"
python main.py status 3fa9c01b2e --apply Applied
python main.py status 3fa9c01b2e --response Interview
```

### Run it automatically every morning

- **Windows**: Task Scheduler → Create Basic Task → Daily → Action "Start a program":
  Program `C:\path\to\ApplyCrew-Job-Hunt-Assistant-Agent-Team\.venv\Scripts\python.exe`, arguments `main.py run`, "Start in" `C:\path\to\ApplyCrew-Job-Hunt-Assistant-Agent-Team`.
- **macOS / Linux**: `crontab -e` and add
  `0 8 * * * cd /path/to/ApplyCrew-Job-Hunt-Assistant-Agent-Team && .venv/bin/python main.py run >> data/run.log 2>&1`

## How the Finnish check works

1. The scraper reads each alert email and lists the jobs in it.
2. For each new job it downloads the public job page (Duunitori pages and LinkedIn's public job view) and asks Claude to decide, using rules such as "sujuva suomen kielen taito" → `Yes`, "katsotaan eduksi" → `Nice to have`, English posting with no Finnish requirement → `No`.
3. If the page can't be downloaded (LinkedIn sometimes blocks it), the decision is based on the email alone and is often `Unknown`. Check those by hand.

Set `AUTOBOT_FETCH_JOB_PAGES=false` in `.env` to skip page downloads.

## Cost and privacy

- Uses Claude Opus 5.5 (`claude-opus-5-5`) for all three agents. A typical daily run (a few alert emails, 10 to 30 new jobs, 3 tailored applications) costs roughly $0.50 to $2 in API usage, mostly from reading job pages. You can set a cheaper model for the scraper with `AUTOBOT_SCRAPER_MODEL=claude-haiku-5-5` in `.env`.
- Email text and your CV are sent to the Claude API to be processed; nothing else leaves your computer. Your Excel file, CV and outputs stay local.
- If Claude declines a request on safety grounds, the request is retried automatically on a fallback model (server-side fallbacks are switched on in `autobot/llm.py`).

## Files

```
main.py                    command line
autobot/config.py          settings (.env)
autobot/orchestrator.py    main agent + master plan
autobot/scraper_agent.py   sub-agent 1: Gmail → Excel + Finnish check
autobot/tailor_agent.py    sub-agent 2: CV + cover letter, one folder per job
autobot/gmail_client.py    Gmail API (read-only OAuth)
autobot/job_store.py       Excel tracker
autobot/llm.py             Claude client
autobot/ats_docx.py        one-page ATS-friendly CV / letter .docx renderer
cv/tailor_instructions.md  tailoring rules (generic; edit them)
cv/*.example.md            templates for your fixed CV blocks and personal traits
claude-runbook/            run the same plan inside Claude with the Gmail connector
tests/test_offline.py      tests with Gmail and Claude faked
```

## License

MIT, see [LICENSE](LICENSE).
