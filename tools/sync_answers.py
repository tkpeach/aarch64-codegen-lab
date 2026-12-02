#!/usr/bin/env python3
"""Sync answers from learning checkpoint HTML files to their corresponding Markdown files.

Usage:
  python3 tools/sync_answers.py [--unit UNIT] [--dry-run]
Examples:
  python3 tools/sync_answers.py
  python3 tools/sync_answers.py --unit Unit-1
  python3 tools/sync_answers.py --unit Unit-4 --dry-run
"""
import argparse
from html import unescape
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent.parent
CHECKPOINTS_DIR = ROOT / "learning/checkpoints"


def extract_answers_from_html(html_path: Path):
    """Extract question labels and textarea contents from checkpoint HTML."""
    content = html_path.read_text(encoding="utf-8")
    
    # Match pairs of label and textarea
    # Pattern looks for: <label for="(\w+)">(.*?)</label> ... <textarea id="\1" name="\1"[^>]*>(.*?)</textarea>
    questions = []
    
    # Find all textareas with name
    field_pattern = re.compile(
        r'<label\b[^>]*\bfor="(?P<name>[A-Za-z0-9_-]+)"[^>]*>(?P<label>.*?)</label>'
        r'(?:\s*<p>(?P<hint>.*?)</p>)?'
        r'.*?<textarea\b[^>]*\bname="(?P=name)"[^>]*>(?P<answer>.*?)</textarea>',
        re.DOTALL | re.IGNORECASE
    )

    for m in field_pattern.finditer(content):
        name = m.group("name")
        label = re.sub(r'<[^>]+>', '', m.group("label")).strip()
        raw_answer = unescape(m.group("answer"))
        # Strip leading/trailing empty lines
        answer = raw_answer.strip()
        questions.append({
            "name": name,
            "label": label,
            "answer": answer,
            "has_content": bool(answer),
        })

    return questions


def sync_checkpoint(html_path: Path, md_path: Path, dry_run: bool = False):
    """Extract answers from HTML and update the Markdown checkpoint file."""
    if not html_path.exists() or not md_path.exists():
        print(f"Skipping {html_path.name}: file or markdown counterpart does not exist", file=sys.stderr)
        return False

    questions = extract_answers_from_html(html_path)
    if not questions:
        print(f"No answer fields found in {html_path.name}")
        return False

    answered_count = sum(1 for q in questions if q["has_content"])
    total_count = len(questions)

    md_content = md_path.read_text(encoding="utf-8")

    # Format learner answers markdown block
    if answered_count == 0:
        answers_md = "待答。"
    else:
        sections = []
        for q in questions:
            label = q["label"]
            ans = q["answer"] if q["has_content"] else "未作答。"
            sections.append(f"### {label}\n\n```text\n{ans}\n```")
        answers_md = "\n\n".join(sections)

    # Locate "## 学习者回答" and replace until the next "## " section
    pattern = r"(## 学习者回答\s*\n\n)(.*?)(?=\n## |\Z)"
    if not re.search(pattern, md_content, re.DOTALL):
        print(f"Could not locate '## 学习者回答' section in {md_path.name}", file=sys.stderr)
        return False

    new_md = re.sub(pattern, rf"\g<1>{answers_md}\n", md_content, flags=re.DOTALL)

    # If answered_count > 0, update Status from 'pending' to 'needs_review' if it's pending
    if answered_count > 0:
        new_md = re.sub(r"(- Status `)pending(`)", r"\g<1>needs_review\g<2>", new_md)

    if new_md == md_content:
        print(f"[{html_path.stem}] No changes needed ({answered_count}/{total_count} answered).")
        return False

    if dry_run:
        print(f"[{html_path.stem}] DRY-RUN: Would update {md_path.name} with {answered_count}/{total_count} answers.")
    else:
        md_path.write_text(new_md, encoding="utf-8")
        print(f"[{html_path.stem}] Updated {md_path.name} ({answered_count}/{total_count} answered).")

    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--unit", type=str, help="Specific unit or checkpoint name (e.g. Unit-1, Unit-4, P1-C1)")
    parser.add_argument("--dry-run", action="store_true", help="Print preview without writing files")
    args = parser.parse_args()

    if args.unit:
        stem = args.unit.removesuffix(".html").removesuffix(".md")
        html_file = CHECKPOINTS_DIR / f"{stem}.html"
        md_file = CHECKPOINTS_DIR / f"{stem}.md"
        sync_checkpoint(html_file, md_file, dry_run=args.dry_run)
    else:
        # Sync all units and checkpoints
        html_files = sorted(CHECKPOINTS_DIR.glob("*.html"))
        updated = 0
        for html_file in html_files:
            md_file = CHECKPOINTS_DIR / f"{html_file.stem}.md"
            if md_file.exists():
                if sync_checkpoint(html_file, md_file, dry_run=args.dry_run):
                    updated += 1
        print(f"\nDone. Processed {len(html_files)} checkpoints, {updated} updated.")


if __name__ == "__main__":
    main()
