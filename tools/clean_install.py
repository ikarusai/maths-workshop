"""Install only tracked project files in a temporary environment and run the installed CLI."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import venv

ROOT = Path(__file__).resolve().parents[1]


def main():
    tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode().split("\0")
    with tempfile.TemporaryDirectory(prefix="maths-install-") as tmp:
        base = Path(tmp)
        source = base / "source"
        for name in filter(None, tracked):
            target = source / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, target)
        env = base / "env"
        venv.EnvBuilder(with_pip=True).create(env)
        bin_dir = env / ("Scripts" if sys.platform == "win32" else "bin")
        python = bin_dir / "python"
        subprocess.run(
            [
                str(python),
                "-m",
                "pip",
                "install",
                "--disable-pip-version-check",
                "--no-deps",
                "--no-cache-dir",
                str(source),
            ],
            cwd=base,
            check=True,
        )
        cli = bin_dir / ("maths-workshop.exe" if sys.platform == "win32" else "maths-workshop")

        def call(*args):
            output = subprocess.check_output([str(cli), *args], cwd=base, text=True)
            return json.loads(output)

        assert call("demo")["student_answer"] == "(3,8)"
        q = call("practice", "--unit", "WMA11", "--topic", "integration")
        assert "working" not in q
        feedback = call("answer", "--attempt", q["attempt"], "--answer=4x^3-2x^2+3x+15")
        assert feedback["status"] == "correct"
        follow = call("follow-up", "--attempt", q["attempt"])
        assert follow["question"] != q["question"]
        assert call("learn", "--topic", "geometry")["example"]["diagram"]
        subprocess.run(
            [str(python), str(source / "tools/bundles.py"), "verify"], cwd=base, check=True
        )
        print(
            "Clean wheel install, console entry point, persisted practice, installed data and both ZIPs passed."
        )


if __name__ == "__main__":
    main()
