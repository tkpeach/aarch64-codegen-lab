#!/usr/bin/env python3
"""Doc-UX Suite - Documentation & Exercise Quality Linter.

Validates that HTML documentation meets Doc-UX standards:
1. Accessible form fields: matched <label for="..."> and <textarea id="..." name="...">
2. Cognitive support: mandatory <details class="hint"> with thinking cues
3. Visuals: SVGs must include viewBox, role="img", and aria-label
4. Anchors: internal #anchor references must resolve to valid ids
5. Runtime: inclusion of answers.js script and #save-status bar

Usage:
  python3 lint_doc_ux.py [file ...] [--strict]
"""
import argparse
from pathlib import Path
import re
import sys


class DocUXLinter:
    def __init__(self, strict: bool = False):
        self.strict = strict
        self.errors = []
        self.warnings = []

    def error(self, file: Path, msg: str, line: int = None):
        prefix = f"{file}:{line}" if line else str(file)
        self.errors.append(f"  ❌ [ERROR] {prefix}: {msg}")

    def warn(self, file: Path, msg: str, line: int = None):
        prefix = f"{file}:{line}" if line else str(file)
        self.warnings.append(f"  ⚠️  [WARN]  {prefix}: {msg}")

    def lint_file(self, file_path: Path):
        try:
            content = file_path.read_text(encoding="utf-8")
        except Exception as e:
            self.error(file_path, f"Failed to read file: {e}")
            return

        lines = content.splitlines()

        # Find line number helper
        def get_line_no(pattern: str) -> int:
            for idx, line in enumerate(lines, 1):
                if re.search(pattern, line):
                    return idx
            return 1

        # 1. Check basic meta tags
        if not re.search(r'<meta\b[^>]*charset=["\']?utf-8', content, re.IGNORECASE):
            self.warn(file_path, "Missing or non-utf-8 <meta charset>", 1)
        if not re.search(r'<meta\b[^>]*name=["\']?viewport', content, re.IGNORECASE):
            self.warn(file_path, "Missing <meta name=\"viewport\"> for mobile responsiveness", 1)

        # 2. Check all IDs in the page
        declared_ids = set(re.findall(r'\bid=["\']([A-Za-z0-9_-]+)["\']', content))

        # Check internal fragment links
        anchor_links = re.findall(r'<a\b[^>]*\bhref=["\']#([A-Za-z0-9_-]+)["\']', content)
        for anchor in anchor_links:
            if anchor not in declared_ids:
                line_no = get_line_no(rf'href=["\']#{anchor}["\']')
                self.error(file_path, f"Broken internal anchor link: #{anchor} not found in page", line_no)

        # 3. Form & Textarea checks
        textareas = list(re.finditer(r'<textarea\b(?P<attrs>[^>]*)>(?P<content>.*?)</textarea>', content, re.DOTALL | re.IGNORECASE))
        if textareas:
            # Check save status bar
            if 'id="save-status"' not in content:
                self.error(file_path, "Form present but missing <span id=\"save-status\"> status indicator")

            # Check answers.js script
            if not re.search(r'<script\b[^>]*\bsrc=["\'][^"\']*answers\.js["\']', content):
                self.warn(file_path, "Form present but missing <script src=\"...answers.js\">")

            # Check each textarea
            for ta in textareas:
                attrs = ta.group("attrs")
                name_m = re.search(r'\bname=["\']([A-Za-z0-9_-]+)["\']', attrs)
                id_m = re.search(r'\bid=["\']([A-Za-z0-9_-]+)["\']', attrs)

                if not name_m:
                    self.error(file_path, "<textarea> missing 'name' attribute")
                    continue

                field_name = name_m.group(1)
                line_no = get_line_no(rf'\bname=["\']{field_name}["\']')

                if not id_m or id_m.group(1) != field_name:
                    self.error(file_path, f"<textarea name=\"{field_name}\"> should have matching id=\"{field_name}\"", line_no)

                # Check matching label
                label_pattern = rf'<label\b[^>]*\bfor=["\']{field_name}["\']'
                if not re.search(label_pattern, content):
                    self.error(file_path, f"Missing <label for=\"{field_name}\"> for textarea", line_no)

                # Check hint block for this field
                # Look for <details class="hint"> between the label and textarea or near it
                hint_pattern = rf'<label\b[^>]*\bfor=["\']{field_name}["\'].*?<details\b[^>]*class=["\'][^"\']*hint[^"\']*["\'].*?<textarea\b[^>]*\bname=["\']{field_name}["\']'
                if not re.search(hint_pattern, content, re.DOTALL):
                    self.warn(file_path, f"Field '{field_name}' is missing a `<details class=\"hint\">` thinking cue block", line_no)

        # 4. Hint block quality check
        hints = list(re.finditer(r'<details\b[^>]*class=["\'][^"\']*hint[^"\']*["\'][^>]*>(?P<body>.*?)</details>', content, re.DOTALL))
        for h in hints:
            h_body = h.group("body")
            if "<summary>" not in h_body:
                self.error(file_path, "<details class=\"hint\"> must have a <summary> element")
            clean_text = re.sub(r'<[^>]+>', '', h_body).strip()
            if len(clean_text) < 25:
                self.warn(file_path, "Hint content is suspiciously short (< 25 chars); provide substantive clues")

        # 5. SVG check
        svgs = list(re.finditer(r'<svg\b(?P<attrs>[^>]*)>(?P<body>.*?)</svg>', content, re.DOTALL))
        for svg in svgs:
            attrs = svg.group("attrs")
            if "viewBox" not in attrs:
                self.warn(file_path, "<svg> missing 'viewBox' attribute for responsive scaling")
            if 'role="img"' not in attrs:
                self.warn(file_path, "<svg> missing role=\"img\" for accessibility")
            if 'aria-label' not in attrs and '<title>' not in svg.group("body"):
                self.warn(file_path, "<svg> missing 'aria-label' or <title> for accessibility")


def main():
    parser = argparse.ArgumentParser(description="Doc-UX Linter")
    parser.add_argument("files", nargs="*", help="HTML files to validate (default: auto-detect)")
    parser.add_argument("--strict", action="store_true", help="Treat warnings as errors")
    args = parser.parse_args()

    target_files = []
    if args.files:
        for f in args.files:
            p = Path(f)
            if p.is_file():
                target_files.append(p)
            elif p.is_dir():
                target_files.extend(p.glob("**/*.html"))
    else:
        # Default scan in workspace
        root = Path(".").resolve()
        for p in root.glob("**/*.html"):
            if "node_modules" not in p.parts and "template" not in p.name.lower():
                target_files.append(p)

    if not target_files:
        print("No HTML files found to lint.")
        sys.exit(0)

    linter = DocUXLinter(strict=args.strict)
    print(f"Doc-UX Linter: Validating {len(target_files)} file(s)...")

    for f in sorted(target_files):
        linter.lint_file(f)

    if linter.warnings:
        print("\nWarnings:")
        for w in linter.warnings:
            print(w)

    if linter.errors:
        print("\nErrors:")
        for e in linter.errors:
            print(e)

    total_issues = len(linter.errors) + (len(linter.warnings) if args.strict else 0)
    print(f"\nSummary: {len(target_files)} files checked. {len(linter.errors)} error(s), {len(linter.warnings)} warning(s).")

    if total_issues > 0:
        print("❌ Validation FAILED.")
        sys.exit(1)
    else:
        print("✅ Validation PASSED.")
        sys.exit(0)


if __name__ == "__main__":
    main()
