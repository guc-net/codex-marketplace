"""Ręczna próba GD-03 jednym rendererem, w bieżącym profilu uprawnień."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
DESIGNER = REPO / "plugins" / "graphic-designer" / "scripts" / "designer.py"
BRAND = REPO / "tests" / "fixture" / "graphic-designer" / "kiwi" / "brand"
TITLE = "Próba renderera"
COMPOSITION = """<!doctype html>
<html lang="pl">
<head><meta charset="utf-8"><title>Próba renderera</title></head>
<body style="background:var(--color-background);color:var(--color-text)">
  <img id="logo" data-gd="logo" src="brand:logo/full.png"
       style="position:absolute;left:12%;top:21%;width:30%;height:auto">
  <div style="position:absolute;left:12%;top:43%;width:76%;height:2%;background:var(--color-primary)"></div>
  <h1 id="title" data-gd="text" style="position:absolute;left:12%;top:48%;
      margin:0;font:TITLE_SIZEpx Anton">Zażółć gęślą jaźń</h1>
</body>
</html>
"""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("renderer", type=Path, help="ścieżka do programu renderującego")
    parser.add_argument("project", type=Path, help="nowy lokalny katalog na pliki próby")
    args = parser.parse_args()
    project = args.project.expanduser().resolve()
    renderer = args.renderer.expanduser().absolute()
    if not renderer.is_file():
        parser.error(f"brak programu: {renderer}")
    project.mkdir()
    shutil.copytree(BRAND, project / "brand")
    env = {**os.environ, "GD_BROWSER": str(renderer), "GD_HOME": str(project / "settings")}
    env.pop("GD_BROWSER_TRY", None)

    def run(*command: str) -> str:
        result = subprocess.run([sys.executable, str(DESIGNER), *command],
                                cwd=project, env=env, capture_output=True, text=True)
        print(result.stdout, end="", flush=True)
        if result.returncode:
            raise SystemExit(result.stderr.strip() or f"{command[0]}: kod {result.returncode}")
        return result.stdout

    print(f"Renderer: {renderer}\nProfil: {env.get('CODEX_SANDBOX', 'brak znacznika')}", flush=True)
    run("doctor")
    run("new", "--title", TITLE, "--project-dir", str(project), "--formats", "ig-story,a3-print")
    job = project / "generated_images" / "proba-renderera"
    job_arg = str(job)
    (job / "brief.md").write_text(
        "Relacja i wydruk do porównania polskich znaków, zasobów marki i wymiarów.\n", encoding="utf-8")
    for direction in "ABC":
        logo = "mark.png" if direction == "B" else "full.png"
        run("draft", "--job", job_arg, "--file", str(project / "brand" / "logo" / logo),
            "--direction", direction, "--note", "Materiał z testowej biblii marki")
    run("choose", "--job", job_arg, "--direction", "C")
    for fmt, title_size in (("ig-story", "86"), ("a3-print", "286")):
        html = COMPOSITION.replace("TITLE_SIZE", title_size)
        (job / "composition" / f"{fmt}.html").write_text(html, encoding="utf-8")
    run("env", "--test-renderer")
    subprocess.run([str(renderer), "--version"], env=env, check=True)
    run("render", "--job", job_arg, "--format", "ig-story", "--preview")
    run("render", "--job", job_arg)
    run("check", "--job", job_arg)
    status = run("status", "--job", job_arg)
    if "kierunek: C" not in status or "eksport: sprawdzony" not in status:
        raise SystemExit("Po wznowieniu status nie potwierdził kierunku C i sprawdzonego eksportu")
    delivery = json.loads((job / "job.json").read_text(encoding="utf-8"))["delivery"]["files"]
    exports = {entry["path"] for entry in delivery if entry.get("verified")}
    if exports != {"final/ig-story.png", "final/a3-print.png", "final/a3-print.pdf"}:
        raise SystemExit(f"Zapis kontroli nie obejmuje wszystkich plików: {sorted(exports)}")


if __name__ == "__main__":
    main()
