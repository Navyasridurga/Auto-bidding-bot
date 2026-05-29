"""CLI entrypoint called by n8n.

Usage: 
        python python/run.py --platform x
"""
import argparse
import sys
from dotenv import load_dotenv # type: ignore

load_dotenv()
from db import init_db

from config import is_business_hours  # noqa: E402


def main():
    init_db()
    ap = argparse.ArgumentParser()
    ap.add_argument("--platform", choices=["linkedin", "x"], required=True)
    ap.add_argument("--force", action="store_true",
                    help="Ignore business-hours guard")
    args = ap.parse_args()

    if not args.force and not is_business_hours():
        print("Outside business hours; exiting.")
        sys.exit(0)

    if args.platform == "linkedin":
        from linkedin_bot import run
    else:
        from x_bot import run
    run()


if __name__ == "__main__":
    main()
