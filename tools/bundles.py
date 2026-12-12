"""Build the two distributable skills and run a synthetic learner in each extracted ZIP."""

import argparse
import io
import json
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
NAME = "maths-workshop"
MODULES = (
    "__init__",
    "__main__",
    "catalog",
    "checker",
    "cli",
    "practice",
    "resources",
    "syllabus",
    "templates",
)
ASSETS = ("p1.json", "topics.json", "sources.json", "right-triangle.svg")


def files_for(host):
    files = {
        "SKILL.md": ROOT / "skills" / host / "SKILL.md",
        "scripts/tutor.py": ROOT / "skills" / host / "tutor.py",
    }
    for doc in ("commands", "examples", "teaching", "personal", "research"):
        files[f"references/{doc}.md"] = ROOT / "docs" / f"{doc}.md"
    for module in MODULES:
        files[f"scripts/workshop/{module}.py"] = ROOT / "workshop" / f"{module}.py"
    for asset in ASSETS:
        files["scripts/workshop/data/" + asset] = ROOT / "workshop/data" / asset
    return {NAME + "/" + name: path for name, path in files.items()}


def zipped(files):
    raw = io.BytesIO()
    with zipfile.ZipFile(raw, "w", zipfile.ZIP_STORED) as z:
        for name, source in sorted(files.items()):
            entry = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = (stat.S_IFREG | 0o644) << 16
            z.writestr(entry, source.read_bytes())
    return raw.getvalue()


def validate(z, files, host):
    if sorted(z.namelist()) != sorted(files):
        raise ValueError("Missing, duplicate or unexpected package member.")
    for entry in z.infolist():
        path = PurePosixPath(entry.filename)
        if (
            path.is_absolute()
            or path.parts[0] != NAME
            or ".." in path.parts
            or not stat.S_ISREG(entry.external_attr >> 16)
        ):
            raise ValueError("Invalid member path or file mode.")
        z.read(entry).decode("utf-8")
    manifest = z.read(NAME + "/SKILL.md").decode()
    fields = re.match(r"\A---\nname: ([a-z0-9-]+)\ndescription: ([^\n:#]+)\n---\n", manifest)
    if (
        not fields
        or fields[1] != NAME
        or not 1 <= len(fields[2]) <= (200 if host == "claude" else 1024)
    ):
        raise ValueError("Skill front matter is invalid.")
    for reference in re.findall(r"`((?:references|scripts)/[\w./-]+)`", manifest):
        if NAME + "/" + reference not in files:
            raise ValueError("Skill reference missing: " + reference)


def exercise(z, host):
    with tempfile.TemporaryDirectory(prefix="maths-skill-") as tmp:
        base = Path(tmp)
        z.extractall(base)
        script = base / NAME / "scripts/tutor.py"
        state = base / "student.sqlite3"

        def run(action, args=None, fail=False):
            args = args or {}
            argv = [sys.executable, "-I", "-B", str(script), "--state", str(state)]
            payload = None
            if host == "chatgpt":
                payload = json.dumps({"action": action, "args": args})
            else:
                argv.append(action)
                for key, value in args.items():
                    if key == "steps":
                        for step in value:
                            argv.extend(["--step", step])
                    else:
                        argv.append("--" + key.replace("_", "-") + "=" + str(value))
            result = subprocess.run(argv, input=payload, cwd=base, capture_output=True, text=True)
            if fail:
                if result.returncode == 0 or "hidden" not in result.stderr:
                    raise ValueError(
                        "Packaged helper leaked a pending solution or failed unexpectedly."
                    )
                return None
            if result.returncode:
                raise ValueError(result.stderr)
            return json.loads(result.stdout)

        assert run("learn", {"topic": "probability"})["example"]["steps"]
        hint = run("unstuck", {"topic": "differentiation", "steps": ["3x^2+4", "14"]})
        assert hint["line"] == 2 and "working" not in hint
        issued = run("practice", {"topic": "graphs", "unit": "WMA11"})
        assert set(issued) == {
            "attempt",
            "pack",
            "question",
            "topic",
            "source",
            "syllabus_reference",
        }
        run("solution", {"attempt": issued["attempt"]}, fail=True)
        wrong = run("answer", {"attempt": issued["attempt"], "answer": "3x+7"})
        assert wrong["status"] == "incorrect" and wrong["working"]
        follow = run("follow-up", {"attempt": issued["attempt"]})
        assert follow["question"] != issued["question"] and "working" not in follow
        assert (
            run("answer", {"attempt": follow["attempt"], "answer": "(3,-3)"})["status"] == "correct"
        )
        third = run("follow-up", {"attempt": follow["attempt"]})
        assert run("reveal", {"attempt": third["attempt"]})["status"] == "revealed"
        exact = run(
            "resources",
            {"year": 2024, "session": "June", "paper_code": "WMA11/01R", "question": "7(a)"},
        )
        assert [r["pdf_page"] for r in exact["results"]] == [16, 17]
        assert (
            run(
                "practice",
                {"topic": "graphs", "board": "Edexcel", "qualification": "9MA0", "unit": "P1"},
            )["available"]
            is False
        )


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("mode", choices=("build", "verify"))
    mode = cli.parse_args().mode
    for host in ("claude", "chatgpt"):
        files = files_for(host)
        output = ROOT / "packages" / f"{NAME}-{host}.zip"
        expected = zipped(files)
        if mode == "build":
            output.parent.mkdir(exist_ok=True)
            output.write_bytes(expected)
            print("Built", output.name)
        else:
            if output.read_bytes() != expected:
                raise ValueError(f"{output.name} is out of date. Rebuild both archives.")
            with zipfile.ZipFile(output) as bundle:
                validate(bundle, files, host)
                exercise(bundle, host)
            print(
                f"{host}: {len(files)} members, metadata, reproducibility and four-mode extracted workflow passed"
            )


if __name__ == "__main__":
    main()
