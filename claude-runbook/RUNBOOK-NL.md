# Runbook NL: English-speaking internships in the Netherlands

A version of `RUNBOOK.md` for a non-EU student who speaks no Dutch and is looking for an
**internship in the Netherlands**. The university handles the residence permit and the internship
agreement, so employers never need to sponsor a visa. Same agents: **Steve** = lead (runs the plan,
reviews, reports), **An** = job crawler (steps 2-4), **Rosie** = CV / cover letter tailor (step 5).

Schedule a prompt like "Follow claude-runbook/RUNBOOK-NL.md" daily.

## Fill in first (personal values live in `cv/profile.md`, which is git-ignored)
If anything below is missing from `cv/profile.md`, ask the user in the chat and save the answer there.
- Gmail account with the job alerts.
- University, programme, which internship it is, start date, length, hours per week.
- Target fields / roles.
- Your files: `cv/profile.md`, `cv/cv_fixed_blocks.md`, `cv/personal_traits.md`,
  `cv/tailor_instructions.md`, source CVs / cover letters in `cv/source/`. On first setup build
  `cv_fixed_blocks.md` and `personal_traits.md` from the uploaded CVs and show them to the user.
- Tracker: `data/jobs_nl.xlsx` (managed by `claude-runbook/nl_tracker.py`).
- Application folders: `applications/`.
- State files next to this runbook: `state/last_run.txt`, `state/processed_emails.txt`,
  `state/removed_jobs.txt` (jobs the user deleted; never re-add them).

**Never commit personal files** (`cv/*` except the templates and tailor instructions, `data/`,
`applications/`, `claude-runbook/state/`): `.gitignore` already covers them.

## Storage between runs (cloud sessions start from an empty container)
Personal files live in a private Google Drive folder, **"ApplyCrew NL (private)"** (folder ID in
`cv/profile.md` and in the scheduled prompt), owned by the user and never shared.
- `ApplyCrew-NL-state-<YYYY-MM-DD>.zip`: everything a run needs (cv text files, `data/jobs_nl.xlsx`,
  state files, `applications/*/{cv.md,letter.txt,notes.md}`), no PDFs or .docx. Newest one wins.
- `ApplyCrew-NL-applications-<YYYY-MM-DD>.zip`: the Word files and notes for the user.
- `ApplyCrew-NL-full-backup-*.zip`: backup with the original PDFs; runs don't use it.
- If the user uploads a `jobs_nl*.xlsx` to the folder that is newer than the newest state zip, it
  replaces `data/jobs_nl.xlsx` (their hand edits win).

0. **Restore.** Google Drive `search_files` with `parentId = '<folder ID>'`; download the newest
   state zip with `download_file_content` (the binary is saved to a local file; the result names the
   path) and `unzip -o` it in the repository root. Apply a newer hand-edited tracker if there is one.
   Then re-render missing .docx files only if the user asks.
9. **Save** (end of every run, also when nothing new was found): zip the same set of files into
   `ApplyCrew-NL-state-<today>.zip` and upload it to the folder with `create_file`
   (`contentMimeType: application/zip`, `disableConversionToGoogleType: true`, base64Content as a
   file reference). If Rosie tailored anything, also upload `ApplyCrew-NL-applications-<today>.zip`
   with the new folders' .docx and notes.md. Keep the 5 newest state zips and trash older ones.
   Put the Drive folder link in the report.

## Steps

1. **Sync the tracker.** Use the latest copy of `jobs_nl.xlsx` (the one the user edited by hand wins;
   if they uploaded one, copy it to `data/jobs_nl.xlsx` first).

2. **An: scrape Gmail.** Search:
   `(from:jobalerts-noreply@linkedin.com OR from:jobs-noreply@linkedin.com OR from:indeed.com) after:<date in last_run.txt, YYYY/MM/DD>`
   - Only new mail since the last run; skip thread IDs in `processed_emails.txt`.
   - Ignore mails without jobs (Indeed "Je vacature-alert ... is nu actief", LinkedIn
     "looking for a new job?", tips and newsletters).
   - Extract each job: title, company, location, link. LinkedIn: job ID from `jobs/view/<ID>`.
     Indeed: the alert links go through `engage.indeed.com`; resolve the redirect
     (`curl -sIL`) to get `jk=<ID>`, and keep the title/company/location/snippet from the email.
   - **Skip jobs outside the Netherlands** (Belgium, Germany, "EMEA remote" without an NL office...).
   - Skip jobs already in the tracker or in `removed_jobs.txt`.
   - Append the thread IDs to `processed_emails.txt` and write the current UTC time to
     `last_run.txt` at the end of the run.

2b. **Backup search (every run).**
   `python claude-runbook/nl_search.py --days 2` (daily runs; use `--days 7` on a first run) searches
   LinkedIn's public job search (internship level) for the target fields, including NGO / non-profit
   keywords, across the Netherlands and writes
   `jobs_raw.tsv`. Treat these exactly like alert jobs. Say in the report how many came from here.

3. **Read each posting** (`python claude-runbook/fetch_postings.py` with `jobs_raw.tsv`: LinkedIn guest
   endpoint `https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/<ID>`). Indeed blocks automated
   reads: if `nl.indeed.com/viewjob?jk=<ID>` fails, look for the same posting on LinkedIn (title +
   company) or the company's careers page; otherwise use the email snippet and set Dutch = Unknown.

3a. **Level filter.** Keep only titles/levels with: intern, internship, trainee, graduate,
   working student; also stage, stagiair, afstudeerstage **if the posting is in English**.
   Drop everything else (junior, medior, senior, lead, manager, "x years of experience" jobs...).
   Count dropped jobs in the report; don't add them.

3b. **Field filter.** Keep internships in the target fields in `cv/profile.md`, at companies, agencies
   and NGOs / non-profits / international organisations alike (if the profile allows NGOs; put "NGO"
   in the Field column, e.g. "NGO: communications"). Unpaid internships: keep, write "Allowance:
   unpaid" in Notes. Drop internships that are clearly in another field (software engineering, finance/accounting, mechanical, legal...)
   and count them in the report.

3c. **Dutch check.** Decide and quote the deciding sentence in "Dutch evidence":
   - **Yes**: Dutch required: "vloeiend Nederlands", "je spreekt en schrijft Nederlands",
     "fluent/native Dutch", "Dutch and English required", or the posting is written only in Dutch.
   - **Nice to have**: "Nederlands is een pré", "Dutch is a plus", "knowledge of Dutch is an advantage".
   - **No**: English posting with no Dutch requirement.
   - **Unknown**: the posting could not be read.
   The user speaks no Dutch: **never add "Yes" jobs**, only count them in the report.

3d. **Fit signals** (fill the tracker columns, quote the posting):
   - **International env**: "Yes" plus the quote when the posting shows an English-speaking
     international workplace: "English is our working language", "international team",
     "N nationalities", multinational or company HQ, startup/scale-up with an international team.
   - **Enrolment**: "Required" when the internship requires current enrolment at a university or an
     internship agreement / stageovereenkomst with the school (a good fit: the university provides it).
   - **Work permit**: "No sponsorship" is fine (keep it, note it). If the posting says EU/EEA citizens
     only, EU passport required, or unrestricted / existing right to work in the EU/NL, set
     **"EU-only?"** and quote the sentence so the user can check it.
   - **City tier**: 1 = Amsterdam, Rotterdam, The Hague (Den Haag), Utrecht, Eindhoven
     (and their direct suburbs, e.g. Amstelveen, Schiphol, Hoofddorp, Rijswijk, Delft, Nieuwegein,
     Veldhoven); 2 = any other Dutch city; 2 for "Remote (NL)" or hybrid elsewhere.
   - **Notes**: quote what the posting says about internship allowance (stagevergoeding), start date,
     length and hours per week. Write "not stated" for anything missing. Flag a clash with the
     user's start date or length from `cv/profile.md` (e.g. "starts Sept 2026: too early").
   - Also fill Deadline (YYYY-MM-DD, or empty if rolling), Field, Apply link and How to apply
     (prefer the company's own page: careers site, Greenhouse, Workday, Teamtailor, Recruitee...;
     otherwise the LinkedIn/Indeed link).

4. **Add rows** with `nl_tracker.add_jobs` (never overwrites Apply status, Response status, Notes or
   Tailored files). It sorts the sheet and fills "Rank" by:
   1. "EU-only?" jobs always last;
   2. international English-speaking environment first;
   3. Dutch "No" above "Nice to have" (above "Unknown");
   4. enrolment / internship agreement required above not stated;
   5. city tier 1 above tier 2;
   6. earliest deadline first.

5. **Rosie: tailor.** For every new job with Dutch = No or Nice to have, not EU-only, "Tailored files"
   empty, deadline not passed and start date compatible (top 5 by rank per run unless the user asks
   for more):
   - Source material: `cv/cv_fixed_blocks.md`, `cv/personal_traits.md`, `cv/profile.md` and the
     newest CVs / cover letters in `cv/source/`. Never invent facts; only reorder, reword and emphasise.
   - **English only, direct and concrete.** Follow `cv/tailor_instructions.md`.
   - The cover letter must mention: the university and programme, that the internship is part of the
     study programme with an internship agreement from the university, that **no visa sponsorship is
     needed** (the university handles the residence permit), and availability (start date, length,
     hours). Keep it to one page.
   - Format: one-page, ATS-friendly CV (one column, no tables/images/text boxes, standard headings).
     Write the CV as markdown using `cv/cv_fixed_blocks.md`, render with
     `autobot.ats_docx.cv_markdown_to_docx(md, path)` and
     `letter_to_docx(text, path, role=<job title>, name=<name>, contact=<contact lines from profile>)`.
     Check one page with `soffice --headless --convert-to pdf` + `pdfinfo`.
   - Write `<Name> - <Role> - CV.docx`, `<Name> - <Role> - Cover letter.docx` and `notes.md` (fit
     score, gaps, top-15 keywords, change log, ATS audit, items to verify, 3 interview Q&As) into
     `applications/<year> <Company> <Role> <deadline dd.mm.yyyy or "rolling">`.
   - Set "Tailored files" to that folder and Apply status to "To apply".

5b. **Steve: review every CV and letter** like an HR screener (6-second scan): title line and first
   summary sentence name the internship and the 2-3 strongest matches; availability and "no visa
   sponsorship needed" are easy to find; no filler words; JD keywords in the JD's own wording where
   true; strong action verbs with numbers; still one page. Log edits in notes.md.

6. **Save** the tracker and the tailored files.

7. **Steve: report** in the chat:
   - new jobs added (and from where: LinkedIn alerts / Indeed alerts / backup search);
   - counts dropped: outside NL, level, field, Dutch required (Yes);
   - top 10 by rank: company, title, city, Dutch, international quote, allowance/start/length;
   - EU-only? jobs to check (with the quote);
   - what Rosie tailored and where; deadlines in the next 7 days.
   Then send the tracker and new application folders as files, and upload them to Drive (step 9).

8. **Optional Telegram:** `python claude-runbook/telegram_notify.py "report text"` with
   `TELEGRAM_BOT_TOKEN` set.
