#!/usr/bin/env python3
"""Doc-UX Suite - Sync Answers from HTML to Markdown.

Extracts answers from interactive HTML form textareas and synchronizes
them into companion Markdown documents or status logs.

Usage:
  python3 sync_markdown.py [--html FILE] [--md FILE] [--dir DIR] [--dry-run]
"""
import argparse
from html import unescape
from pathlib import Path
import re
import sys


def extract_answers_from_html(html_path: Path):
    """Extract question labels and textarea contents from HTML."""
    content = html_path.read_text(encoding="utf-8")
    questions = []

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
        answer = raw_answer.strip()
        questions.append({
            "name": name,
            "label": label,
            "answer": answer,
            "has_content": bool(answer),
        })

    return questions


def sync_single_pair(html_file: Path, md_file: Path, dry_run: bool = False) -> bool:
    """Sync answers from an HTML file into its paired Markdown file."""
    if not html_file.is_file() or not md_file.is_file():
        return False

    questions = extract_answers_from_html(html_file)
    answered_count = sum(1 for q in questions if q["has_content"])
    if answered_count == 0:
        return False

    md_content = md_file.read_text(encoding="utf-8")
    modified = False

    for q in questions:
        if not q["has_content"]:
            continue
        field_name = q["name"]
        ans_text = q["answer"]

        # Strategy 1: Section with field anchor or header
        # e.g., ### 1. ... \n\n```...``` or blockquote
        pattern = re.compile(
            rf'(<!-- answer:{re.escape(field_name)} -->\n)(.*?)(<!-- /answer:{re.escape(field_name)} -->)',
            re.DOTALL
        )
        if pattern.search(md_content):
            md_content = pattern.sub(rf'\g<1>{ans_text}\n\g<3>', md_content)
            modified = True

    if modified:
        if dry_run:
            print(f"[{html_file.stem}] DRY-RUN: Would update {md_file.name} with {answered_count}/{len(questions)} answers.")
        else:
            md_file.write_text(md_content, encoding="utf-8")
            print(f"[{html_file.stem}] Synced {answered_count}/{len(questions)} answers to {md_file.name}.")
        return True

    return False


def main():
    parser = argparse.ArgumentParser(description="Doc-UX HTML to Markdown Sync")
    parser.add_argument("--html", type=str, help="Specific HTML file to extract from")
    parser.add_argument("--md", type=str, help="Specific Markdown file to sync into")
    parser.add_argument("--dir", type=str, default=".", help="Directory to scan for paired files")
    parser.add_argument("--dry-run", action="store_true", help="Preview sync actions without modifying files")
    args = parser.parse_args()

    if args.html and args.md:
        html_p = Path(args.html).resolve()
        md_p = Path(args.md).resolve()
        sync_single_pair(html_p, md_p, dry_run=args.dry_run)
        return

    # Auto-scan directory for paired .html and .md with same stem
    search_dir = Path(args.dir).resolve()
    html_files = sorted(search_dir.glob("**/*.html"))
    synced_total = 0

    for h in html_files:
        md_companion = h.with_suffix(".md")
        if md_companion.is_file():
            if sync_single_pair(h, md_companion, dry_run=args.dry_run):
                synced_total += 1

    print(f"Doc-UX Sync complete. {synced_total} file(s) updated.")


if __name__ == "__main__":
    main()
