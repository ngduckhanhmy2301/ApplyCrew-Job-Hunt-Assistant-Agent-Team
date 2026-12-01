"""Job-hunt bot command line.

  python main.py run                 # main agent runs the whole master plan
  python main.py chat                # talk to the main agent
  python main.py scrape --days 14    # only the Gmail scraper sub-agent
  python main.py list --no-finnish   # show jobs that don't need Finnish
  python main.py tailor <JOB_ID>     # only the CV/cover-letter sub-agent
  python main.py status <JOB_ID> --apply Applied --response Interview
"""

import argparse
import sys

from autobot import job_store


def cmd_list(args):
    jobs = job_store.load_jobs()
    if args.no_finnish:
        jobs = [j for j in jobs if j["Finnish required"] in ("No", "Nice to have")]
    if args.open:
        jobs = [j for j in jobs if j["Apply status"] in ("Not applied", "To apply", "")]
    if not jobs:
        print("No jobs match.")
    for j in jobs:
        print(f"{j['Job ID']}  [{j['Finnish required'] or '?':<12}] {j['Job title']} - {j['Company']} "
              f"({j['Location']})  deadline {j['Deadline'] or '-'}  | {j['Apply status']}")


def main(argv=None):
    p = argparse.ArgumentParser(description="Job-hunt bot: Gmail alerts -> Excel -> tailored CVs")
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="Main agent runs the master plan")
    r.add_argument("instruction", nargs="*", help="Optional instruction instead of the default plan")
    sub.add_parser("chat", help="Chat with the main agent")
    s = sub.add_parser("scrape", help="Run only the Gmail scraper")
    s.add_argument("--days", type=int, default=None)
    l = sub.add_parser("list", help="List jobs in the tracker")
    l.add_argument("--no-finnish", action="store_true", help="Only jobs where Finnish is not required")
    l.add_argument("--open", action="store_true", help="Only jobs not applied yet")
    t = sub.add_parser("tailor", help="Tailor CV + cover letter for one job")
    t.add_argument("job_id")
    t.add_argument("--extra", default="", help="Extra wishes, e.g. 'stress my Python projects'")
    st = sub.add_parser("status", help="Update apply/response status")
    st.add_argument("job_id")
    st.add_argument("--apply", choices=job_store.APPLY_VALUES)
    st.add_argument("--response", choices=job_store.RESPONSE_VALUES)
    st.add_argument("--notes")
    args = p.parse_args(argv)

    if args.cmd == "run":
        from autobot import orchestrator
        text = " ".join(args.instruction) or "Run the daily master plan."
        print("\n" + orchestrator.run_plan(text))
    elif args.cmd == "chat":
        from autobot import orchestrator
        orchestrator.interactive()
    elif args.cmd == "scrape":
        from autobot import scraper_agent
        scraper_agent.run(days=args.days)
    elif args.cmd == "list":
        cmd_list(args)
    elif args.cmd == "tailor":
        from autobot import tailor_agent
        tailor_agent.run(args.job_id, args.extra)
    elif args.cmd == "status":
        fields = {}
        if args.apply:
            fields["Apply status"] = args.apply
        if args.response:
            fields["Response status"] = args.response
        if args.notes:
            fields["Notes"] = args.notes
        job_store.update_job(args.job_id, **fields)
        print(f"Updated {args.job_id}: {fields}")


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, KeyError, PermissionError, job_store.TrackerLocked) as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
