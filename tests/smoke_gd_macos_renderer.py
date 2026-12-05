"""Ręczna próba GD-03 jednym rendererem, w bieżącym profilu uprawnień."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPT_DIR = Path(__file__).resolve().parent
if (SCRIPT_DIR / "designer.py").is_file():
    DESIGNER = SCRIPT_DIR / "designer.py"
    BRAND = SCRIPT_DIR.parent / "fixtures" / "kiwi" / "brand"
else:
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
    parser.add_argument("--renderer-sha256", help="oczekiwany SHA-256 programu renderującego")
    parser.add_argument("--prepare-only", action="store_true", help="zapisz i sprawdź szkice bez eksportu")
    args = parser.parse_args()
    project = args.project.expanduser().resolve()
    renderer = args.renderer.expanduser().absolute()
    if not renderer.is_file():
        parser.error(f"brak programu: {renderer}")
    if args.renderer_sha256:
        with renderer.open("rb") as source:
            digest = hashlib.sha256()
            for block in iter(lambda: source.read(1024 * 1024), b""):
                digest.update(block)
        if digest.hexdigest() != args.renderer_sha256:
            parser.error(f"SHA-256 renderera nie pasuje: {renderer}")
    try:
        project.mkdir()
        shutil.copytree(BRAND, project / "brand")
    except FileExistsError:
        parser.exit(1, f"GD-03: katalog już istnieje: {project}. Wybierz nowy podkatalog projektu.\n")
    except PermissionError:
        parser.exit(1, f"GD-03: brak zapisu w {project}. Wybierz podkatalog projektu otwartego w Work.\n")
    except OSError as error:
        parser.exit(1, f"GD-03: nie udało się przygotować projektu {project}: {error}\n")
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
    run("env")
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
    if args.prepare_only:
        if "kierunek: C" not in run("status", "--job", job_arg):
            raise SystemExit("GD-03: po wznowieniu status nie potwierdził kierunku C")
        print(f"GD-03: zapis i wznowienie potwierdzone w {job}. Eksport pominięty w tej próbie.")
        return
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
    pdf = (job / "final" / "a3-print.pdf").read_bytes()
    box = re.search(rb"/MediaBox\s*\[\s*0\s+0\s+([\d.]+)\s+([\d.]+)\s*\]", pdf)
    expected_pt = (303 * 72 / 25.4, 426 * 72 / 25.4)
    if (not box or any(abs(float(value) - expected) > 0.5
                       for value, expected in zip(box.groups(), expected_pt))
            or len(re.findall(rb"/Type\s*/Page\b", pdf)) != 1):
        raise SystemExit("PDF powinien mieć jedną stronę A3 ze spadem 3 mm (303 × 426 mm)")
    print("GD-03: relacja 1080 × 1920, PDF A3 ze spadem 3 mm, kierunek C i kontrola potwierdzone.")


if __name__ == "__main__":
    main()
