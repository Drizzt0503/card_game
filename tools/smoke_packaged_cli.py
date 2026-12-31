"""Exercise the packaged game without installing RL packages."""
import argparse
import json
import os
from pathlib import Path
import subprocess


def smoke(executable):
    executable = str(Path(executable).resolve())
    environment = {**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}
    common = dict(capture_output=True, encoding="utf-8", errors="replace",
                  timeout=120, env=environment)
    help_run = subprocess.run([executable, "--help"], **common)
    if help_run.returncode or "ai_v2" not in help_run.stdout:
        raise RuntimeError("Packaged game does not expose ai_v2: " + help_run.stderr)
    rows = []
    for policy in ("heuristic", "ai_v2"):
        result = subprocess.run(
            [executable, "--preset-decks", "--ai-policy", policy, "--seed", "27"],
            input="1\n2\n" + "\n" * 4 + "5\n" * 100, **common,
        )
        if (result.returncode or "遊戲結束！" not in result.stdout
                or "AI 行動失敗" in result.stdout):
            raise RuntimeError(f"Packaged CLI failed for {policy}: {result.stderr}\n{result.stdout[-1000:]}")
        rows.append({"policy": policy, "finished": True})
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=Path)
    args = parser.parse_args(argv)
    print(json.dumps(smoke(args.executable), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
