"""Self-checks for the FormFlow report before it is submitted.

Run after every edit:   python selfcheck.py
Exit code 0 means every check passed. It reads only files in this folder.
"""

from __future__ import annotations

import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MD = os.path.join(HERE, "FormFlow-Explanation.md")
CHECKLIST = os.path.join(HERE, "SCREENSHOT-CHECKLIST.md")
SHOTS = os.path.join(HERE, "..", "Screenshots")

failures: list[str] = []
notes: list[str] = []


def fail(msg: str) -> None:
    failures.append(msg)


def read(path: str) -> str:
    with open(path, encoding="utf-8") as f:
        return f.read()


text = read(MD)
lines = text.split("\n")

# Split the document into prose and fenced code, so code is not judged as prose.
prose_lines, code_lines, in_code = [], [], False
for line in lines:
    if line.strip().startswith("```"):
        in_code = not in_code
        continue
    (code_lines if in_code else prose_lines).append(line)
prose = "\n".join(prose_lines)

# ---------------------------------------------------------------- 1. forbidden
FORBIDDEN = [
    ("blue-green", r"blue[\s-]?green"),
    ("the other project", r"quicktill|quick till"),
    ("Project 1 / Project 2", r"\bProject\s*[12]\b"),
    ("Azure", r"\bazure\b"),
    ("zero-downtime claim", r"zero[\s-]downtime"),
    ("a marker left in the text", r"\[CONFIRM\]|TODO|FIXME|XXX"),
    ("a note to myself", r"\bNOTE TO SELF\b|\bask Mark\b"),
]
for label, pattern in FORBIDDEN:
    for m in re.finditer(pattern, prose, re.IGNORECASE):
        line_no = prose[: m.start()].count("\n") + 1
        fail(f"forbidden ({label}) in prose line {line_no}: {m.group(0)!r}")

# 'downtime' may stay: it describes a real limitation, not a rival project.
for m in re.finditer(r"downtime", prose, re.IGNORECASE):
    line_no = prose[: m.start()].count("\n") + 1
    notes.append(f"'downtime' at prose line {line_no} (allowed, it is the limitation)")

# ------------------------------------------------------------------- 2. secrets
SECRETS = [
    ("AWS access key", r"\bAKIA[0-9A-Z]{16}\b"),
    ("AWS secret key", r"(?i)aws_secret_access_key\s*[=:]\s*\S+"),
    ("private key block", r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    ("GitHub token", r"\bgh[pousr]_[A-Za-z0-9]{20,}"),
    ("fine-grained GitHub token", r"\bgithub_pat_[A-Za-z0-9_]{20,}"),
    ("Docker Hub token", r"\bdckr_pat_[A-Za-z0-9_-]{10,}"),
    ("Slack token", r"\bxox[abpr]-[A-Za-z0-9-]{10,}"),
    ("a wallet-like hex blob", r"\b[0-9a-f]{32,}\b"),
    ("a password assignment", r"(?i)\b(password|passwd|pwd)\s*[=:]\s*['\"]?[^\s`'\"<]{6,}"),
    ("the AWS account number", r"\b002493750553\b"),
]
for label, pattern in SECRETS:
    for m in re.finditer(pattern, text):
        snippet = m.group(0)[:24]
        line_no = text[: m.start()].count("\n") + 1
        # Placeholders such as ${DB_PASSWORD} and "the password" are fine.
        if re.fullmatch(r"(?i)password\s*[=:]?\s*", snippet):
            continue
        fail(f"possible secret ({label}) at line {line_no}: {snippet!r}")

# Long hex is legitimate in commit ids; allow 7-40 char sha references.
for m in re.finditer(r"\bsha-[0-9a-f]{7,40}\b", text):
    notes.append(f"commit tag {m.group(0)} (fine)")
if re.search(r"\b[0-9a-f]{40}\b", prose):
    notes.append("a 40-character sha is quoted in prose (commit id, not a secret)")

# ------------------------------------------------- 3. placeholders and evidence
md_shots = re.findall(r"^SCREENSHOT NEEDED:\s+(\S+)\s+-\s+(.+)$", text, re.MULTILINE)
md_names = [name for name, _ in md_shots]
dupes = {n for n in md_names if md_names.count(n) > 1}
if dupes:
    fail(f"the same screenshot is requested twice: {sorted(dupes)}")

for name, what in md_shots:
    if not what.strip().endswith("."):
        notes.append(f"{name}: caption is not a full sentence (fine if it reads well)")
    if not re.search(r"\.(png|jpg|jpeg)$", name, re.IGNORECASE):
        fail(f"{name}: not an image file name")

if os.path.exists(CHECKLIST):
    cl = read(CHECKLIST)
    cl_names = set(re.findall(r"`?([A-Za-z0-9_.*-]+\.(?:png|jpg|jpeg))`?", cl))
    missing_in_checklist = sorted(set(md_names) - cl_names)
    extra_in_checklist = sorted(cl_names - set(md_names))
    if missing_in_checklist:
        fail(f"requested but not in the checklist: {missing_in_checklist}")
    if extra_in_checklist:
        fail(f"in the checklist but never used in the document: {extra_in_checklist}")
else:
    fail("SCREENSHOT-CHECKLIST.md is missing")

present = sorted(os.listdir(SHOTS)) if os.path.isdir(SHOTS) else []
linked = re.findall(r"`([A-Za-z0-9_.-]+\.(?:png|jpg|jpeg))`", prose)
for name in md_names:
    if name in present:
        notes.append(f"{name} is already captured")
for name in sorted(set(linked) - set(md_names) - set(present)):
    fail(f"the text names {name} but the file is neither present nor a placeholder")

# --------------------------------------------------------------- 4. acronyms
# Judge only running prose: drop markers, inline code, and links.
scan = re.sub(r"^SCREENSHOT NEEDED:.*$", "", prose, flags=re.MULTILINE)
scan = re.sub(r"^DIAGRAM:.*$", "", scan, flags=re.MULTILINE)
scan = re.sub(r"`[^`]*`", " ", scan)
scan = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", scan)

GLOSSARY_TERMS = {
    "API", "AWS", "AMI", "CI/CD", "CLI", "CPU", "DNS", "EC2", "EIP", "HTTP",
    "HTTPS", "IAM", "IP", "JSON", "SHA", "SSH", "TLS", "VM", "YAML", "SQL",
    "URL", "OS", "SSD", "GB", "MB", "KB", "RAM", "UID", "PID", "TCP", "UDP",
    "CD", "CI", "ISO", "LAN", "NAT", "S3", "SDK", "SSO", "MFA", "PAT", "UTC",
    "GPU", "RSA", "ECDSA", "PEM", "GNU", "POSIX", "HTML", "ID", "ARM", "F5",
}
allowed_free = {"A", "I", "OK", "SCREENSHOT", "NEEDED", "WSL", "WSL2",
                "README", "DIAGRAM", "GET", "POST", "PATH", "ACTION", "ARG",
                "ENV", "TAG", "RUN", "ROLLBACK", "USERNAME", "VAR", "SELECT",
                "VS", "THE", "AND", "OR", "IF", "NOT", "ALL", "AWS"}

found = set(re.findall(r"\b[A-Z][A-Z0-9]*(?:/[A-Z0-9]+)?\b", scan))
undefined = []
for token in sorted(found):
    if token in GLOSSARY_TERMS or token in allowed_free:
        continue
    if re.fullmatch(r"[A-Z]", token):
        continue
    undefined.append(token)

glossary_heading = text.find("3. Tools and words")
glossary_block = text[glossary_heading: text.find("4. Build log")]
for token in undefined:
    if token in glossary_block:
        # Mentioned in the glossary but not as its own entry: still worth a look.
        notes.append(f"{token}: appears in the glossary section (check it is defined)")
    else:
        fail(f"undefined acronym in prose: {token}")

# The glossary must expand every abbreviation it lists.
for row in re.finditer(r"^\|\s*([A-Za-z./-]+)\s*\|\s*([^|]+)\|", glossary_block, re.MULTILINE):
    term, expansion = row.group(1), row.group(2).strip()
    if term.lower() in ("word",) or set(term) <= {"-"}:
        continue
    if re.fullmatch(r"[A-Za-z./-]{1,6}", term) and expansion in ("—", "-", ""):
        notes.append(f"glossary: {term} has no expanded full name (fine if not an abbreviation)")

# ------------------------------------------------------- 5. structure and tone
REQUIRED = [
    "What I built, and why",
    "1. Overview and architecture",
    "2. Phase 0 design worksheet",
    "2.1 Tier boundaries",
    "2.2 Versioning and tagging strategy",
    "2.3 Secrets handling plan",
    "2.4 Where the build departs from the worksheet",
    "3. Tools and words",
    "4. Build log",
    "4.1 ", "4.2 ", "4.3 ", "4.4 ", "4.5 ", "4.6 ", "4.7 ", "4.8 ",
    "5. Code and configuration",
    "5.1 backend/Dockerfile",
    "5.2 frontend/Dockerfile",
    "5.3 docker-compose.yml",
    "5.4 docker-compose.prod.yml",
    "5.5 backend/app.py",
    "5.6 frontend/nginx.conf",
    "5.7 .github/workflows/ci-cd.yml",
    "5.8 .github/workflows/rollback.yml",
    "5.9 deploy/deploy.sh",
    "5.10 deploy/rollback.sh",
    "6. Challenges and how I solved them",
    "7. Incident report",
    "8. Known weaknesses and what I would change",
    "9. Appendix",
    "9.1 The repository file tree",
    "9.2 Evidence index",
]
for item in REQUIRED:
    if item not in text:
        fail(f"missing section: {item}")

if "http://13.62.42.190" not in text:
    fail("the live address is missing")
if "github.com/markoluwasola/techcrush-capstone-project" not in text:
    fail("the repository link is missing")
if "CLC/2026/TC-9/0209" not in read(os.path.join(HERE, "build_report.py")):
    fail("the registration number is not on the cover")

# Incident report in five parts, twice: symptom, investigation, cause, fix, reflection.
for part in ("**Symptom.", "**Investigation trail.", "**Root cause.", "**Fix", "**Design reflection."):
    if text.count(part) < 2:
        fail(f"incident part appears fewer than twice: {part}")

# Fresh, verifiable numbers must match the evidence file.
evidence = read(os.path.join(HERE, "evidence-facts.md"))
for fact in ("sha-dadfa8e", "sha-65fc048", "8 ", "13.62.42.190"):
    if fact.strip() not in text:
        fail(f"fact missing from the document: {fact.strip()!r}")
if "formflow-frontend" not in evidence or "formflow-backend" not in evidence:
    fail("evidence-facts.md does not mention both image repositories")

# ------------------------------------------------------------------- 6. report
print("checks run on", os.path.basename(MD))
print(f"  prose lines {len(prose_lines)}, code lines {len(code_lines)}")
print(f"  screenshots requested {len(md_names)}, already captured {len([n for n in md_names if n in present])}")
print(f"  words {len(prose.split())}")
for n in dict.fromkeys(notes):
    print("  note:", n)
if failures:
    print(f"\n{len(failures)} problem(s):")
    for f in failures:
        print("  -", f)
    sys.exit(1)
print("\nall checks passed")
