#!/usr/bin/env python3
"""
Rename the user-visible brand "SkillFit AI" -> "TalensIQ" in the backend
(and the one frontend fallback string that cannot be shipped as a whole file).

Why a script and not replacement files?
  Your backend may have changed since the copy I received. This script only
  touches the exact strings listed below, so newer code is never overwritten.

Usage (from the project root, the folder that contains backend/ and frontend/):
    python scripts/apply_talensiq_branding.py --dry-run   # preview
    python scripts/apply_talensiq_branding.py             # apply

Safe to run twice (it skips anything already changed).
Internal docstrings/comments are intentionally left alone.
"""
import argparse
import re
import sys
from pathlib import Path

# (file, [(old, new), ...])  -- longest phrases first
EDITS = [
    ("backend/app/services/result_delivery_service.py",
     [("SkillFit AI Recruitment Team", "TalensIQ Recruitment Team"),
      ("SkillFit AI", "TalensIQ")]),               # email subject + body
    ("backend/app/core/config.py",
     [("SkillFit AI Recruitment Team", "TalensIQ Recruitment Team"),
      ("SkillFit AI", "TalensIQ")]),               # app_name, smtp_from_name defaults
    # AI personas: how the interviewer/evaluator introduces itself
    ("backend/app/ai/prompts/system.py",     [("SkillFit AI", "TalensIQ")]),
    ("backend/app/ai/prompts/interviewer.py",[("SkillFit AI", "TalensIQ")]),
    ("backend/app/ai/prompts/evaluator.py",  [("SkillFit AI", "TalensIQ")]),
    ("backend/app/ai/prompts/report.py",     [("SkillFit AI", "TalensIQ")]),
    ("backend/app/ai/prompts/researcher.py", [("SkillFit AI", "TalensIQ")]),
    # interview history fallback title
    ("frontend/src/components/candidate/InterviewHistory.jsx",
     [("SkillFit AI Interview", "TalensIQ Interview")]),
]

# .env values override config.py defaults, so they must change too.
ENV_FILE = "backend/.env"
ENV_VALUES = {
    "APP_NAME": "TalensIQ",
    "SMTP_FROM_NAME": "TalensIQ Recruitment Team",
}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=".", help="project root")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    root = Path(args.root).resolve()
    changed = 0

    for rel, pairs in EDITS:
        path = root / rel
        if not path.exists():
            print(f"skip   (not found)  {rel}")
            continue
        raw = path.read_bytes()
        text = raw.decode("utf-8")
        new = text
        for old, repl in pairs:
            new = new.replace(old, repl)
        if new == text:
            print(f"ok     (already done) {rel}")
            continue
        print(f"{'would change' if args.dry_run else 'changed'}  {rel}")
        if not args.dry_run:
            path.write_bytes(new.encode("utf-8"))  # keeps the file's own line endings
        changed += 1

    env_path = root / ENV_FILE
    if env_path.exists():
        lines = env_path.read_bytes().decode("utf-8").splitlines(keepends=True)
        out, touched = [], []
        for line in lines:
            m = re.match(r"^([A-Z_]+)=(.*?)(\r?\n)?$", line)
            if m and m.group(1) in ENV_VALUES:
                wanted = f"{m.group(1)}={ENV_VALUES[m.group(1)]}{m.group(3) or ''}"
                if wanted != line:
                    touched.append(m.group(1))
                    line = wanted
            out.append(line)
        if touched:
            print(f"{'would change' if args.dry_run else 'changed'}  {ENV_FILE}  ({', '.join(touched)}; no secrets printed)")
            if not args.dry_run:
                env_path.write_bytes("".join(out).encode("utf-8"))
            changed += 1
        else:
            print(f"ok     (already done) {ENV_FILE}")
    else:
        print(f"skip   (not found)  {ENV_FILE}  -> set APP_NAME=TalensIQ and "
              f"SMTP_FROM_NAME=\"TalensIQ Recruitment Team\" on your server")

    print(f"\n{'Dry run: ' if args.dry_run else ''}{changed} file(s) "
          f"{'would be ' if args.dry_run else ''}updated.")
    return 0


if __name__ == "__main__":
    sys.exit(main())