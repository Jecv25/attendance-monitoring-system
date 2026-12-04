"""Check the publishable working tree or Git index without exposing credentials."""

import argparse
import ast
import hashlib
import json
import posixpath
import re
import subprocess
from pathlib import Path, PurePosixPath
from urllib.parse import unquote

from backend.app.config import ROOT
from scripts.metadata import metadata


LOCAL_FILES = {
    "35_Project_Options_Weeks_13_18_Individual_Student_Project_Guide.docx",
    "PFEBSIT_002_Weeks_13-18_Student_Module_Flutter_Web.docx",
}
LOCAL_DIRECTORIES = {".vscode", ".tools", ".local", "node_modules", "build", "__pycache__", ".dart_tool"}
PROTECTED_SUFFIXES = {".pem", ".key", ".pfx", ".p12", ".db", ".db-shm", ".db-wal", ".sqlite", ".sqlite3", ".zip"}
BINARY_SUFFIXES = {".gif", ".ico", ".jpeg", ".jpg", ".otf", ".pdf", ".png", ".ttf", ".webp", ".woff", ".woff2"}
MARKDOWN_LINK = re.compile(r"\[[^\]\n]*\]\(<([^>\n]+)>|\[[^\]\n]*\]\(([^)\s]+)\)")
LEAK_PATTERNS = {
    "private key marker": re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |ENCRYPTED )?PRIVATE KEY-----"),
    "GitHub access token format": re.compile(r"\b(?:github_pat_[A-Za-z0-9_]{50,}|gh[pousr]_[A-Za-z0-9_]{30,})\b"),
    "populated attendance account password": re.compile(
        r"\b(?:ATTENDANCE|DEMO)_(?:ADMIN|TEACHER|SUPERVISOR)_PASSWORD[ \t]*=[ \t]*"
        r"""["']?[A-Za-z0-9!@#$%&*+._~-]{12,}"""
    ),
    "populated attendance report key": re.compile(r"\bATTENDANCE_REPORT_KEY[ \t]*=[ \t]*[\"']?[A-Za-z0-9+/]{43}="),
}


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def git_paths(*args):
    return {PurePosixPath(path.decode("utf-8")) for path in git(*args).split(b"\0") if path}


def protected(path):
    return (
        path.name in LOCAL_FILES
        or bool(set(path.parts) & LOCAL_DIRECTORIES)
        or path.suffix.lower() in PROTECTED_SUFFIXES
        or (path.name.startswith(".env") and path.name != ".env.example")
    )


def candidate_paths(staged):
    indexed = git_paths("ls-files", "--cached", "-z")
    if staged:
        return indexed, git_paths("diff", "--cached", "--name-only", "-z")
    untracked = git_paths("ls-files", "--others", "--exclude-standard", "-z")
    candidates = indexed | {path for path in untracked if not protected(path)}
    present = {path for path in candidates if (ROOT / path).is_file() or (ROOT / path).is_symlink()}
    changed = git_paths("diff", "HEAD", "--name-only", "-z") | (present & untracked)
    return present, changed


def audit(staged):
    candidates, changed = candidate_paths(staged)
    directories = {parent for path in candidates for parent in path.parents}
    findings, broken, binary = [], [], []
    parsed = 0
    digest = hashlib.sha256()
    for path in sorted(candidates):
        if protected(path):
            findings.append({"path": str(path), "reason": "protected or local-only file"})
            continue
        if staged:
            data = git("show", f":{path}")
        else:
            if (ROOT / path).is_symlink():
                findings.append({"path": str(path), "reason": "symbolic link needs manual review"})
                continue
            data = (ROOT / path).read_bytes()
        digest.update(f"{path}\0".encode())
        digest.update(hashlib.sha256(data).digest())
        if path.suffix.lower() in BINARY_SUFFIXES:
            binary.append(str(path))
            continue
        try:
            content = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            findings.append({"path": str(path), "reason": "unrecognized binary or text encoding"})
            continue
        for reason, pattern in LEAK_PATTERNS.items():
            if pattern.search(content):
                findings.append({"path": str(path), "reason": reason})
        if path.suffix == ".py":
            try:
                ast.parse(content, filename=str(path))
            except SyntaxError as exc:
                findings.append({"path": str(path), "reason": f"invalid Python syntax on line {exc.lineno}"})
            else:
                parsed += 1
        if path.suffix == ".md":
            for match in MARKDOWN_LINK.finditer(content):
                target = (match.group(1) or match.group(2)).split("#", 1)[0]
                if not target or re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I) or target.startswith("//"):
                    continue
                destination = PurePosixPath(posixpath.normpath(str(path.parent / unquote(target))))
                if destination not in candidates and destination not in directories:
                    broken.append({"path": str(path), "target": target})
    result = "Failed" if findings or broken else "Passed"
    return {
        "requirement_ids": ["SA8-01", "AS3-01"],
        "snapshot": "Git index" if staged else "working tree",
        "expected": "No protected paths, targeted credential patterns, invalid Python, or broken relative links",
        "result": result,
        "files_reviewed": len(candidates),
        "changed_paths": sorted(str(path) for path in changed),
        "candidate_sha256": digest.hexdigest(),
        "python_files_parsed": parsed,
        "binary_paths_for_manual_review": binary,
        "findings": findings,
        "broken_markdown_links": broken,
        "limitations": "Targeted pattern checks only. Binary content needs separate review. Local credentials are unopened.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--staged", action="store_true", help="Inspect the exact contents in Git's index")
    parser.add_argument("--output", type=Path, help="Save to a new JSON file under evidence/")
    args = parser.parse_args()
    result = audit(args.staged)
    command = "python -m scripts.audit" + (" --staged" if args.staged else "")
    if args.output:
        output = (ROOT / args.output).resolve()
        if output.suffix != ".json" or not output.is_relative_to(ROOT / "evidence"):
            parser.error("--output must point to a JSON file under evidence/")
        command += f" --output {output.relative_to(ROOT).as_posix()}"
        result["metadata"] = metadata(command, "Versioned source and sanitized fictional-data evidence")
        with output.open("x", encoding="utf-8", newline="\n") as file:
            json.dump(result, file, indent=2)
            file.write("\n")
    print(json.dumps({key: result[key] for key in ("result", "files_reviewed", "findings", "broken_markdown_links")}))
    raise SystemExit(result["result"] != "Passed")


if __name__ == "__main__":
    main()
