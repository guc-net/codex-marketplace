"""Buduje osobny marketplace z wersją testową Projektanta grafik."""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
NAME = "graphic-designer-gd03"
MARKETPLACE = "guc-net-gd03-test"
VERSION = "0.3.1-rc.1"
TITLE = "Projektant grafik GD-03 (TEST)"
SKILL = """---
name: gd03-render-test
description: Wykonaj jednorazową próbę eksportu GD-03 na macOS z przypiętym chrome-headless-shell.
---

Użyj tego testu na Macu z Apple Silicon. Uruchom `python3 <folder-pluginu>/scripts/designer.py version`.
Wybierz nowy podkatalog w zapisowalnym projekcie otwartym w tej rozmowie Work, np. `./gd03-proba-01`.
Ścieżka do renderera może leżeć poza bieżącym projektem.
Do `GD03` podstaw pełną ścieżkę do `scripts/smoke_gd_macos_renderer.py` tej wersji testowej.

```sh
python3 GD03 "/pełna/ścieżka/do/chrome-headless-shell" "/pełna/ścieżka/do/nowego projektu" --renderer-sha256 6eb299c93fa56dadeb201176422b8acd3c48e26e68a42e123cec2ba8bf320285
```

W profilu bez jednorazowych zgód uruchom polecenie z `--prepare-only`. Sprawdzi zapis szkiców i odtworzenie kierunku C.
Jeśli profil obsługuje jednorazowe zgody, możesz poprosić o jednorazową zgodę na pełną próbę. Po odmowie podaj powód i zakończ. Zachowaj bieżący tryb uprawnień i ustawienia wtyczki. Używaj wyłącznie podanego chrome-headless-shell. Próbne pliki są w paczce.

Podaj wersję wtyczki, wersję renderera, wynik kontroli lub dokładny błąd oraz ścieżki zapisanych PNG i PDF. Wynik kończy się wierszem zaczynającym się od `GD-03:`. O ewentualnym oknie awarii może poinformować osoba wykonująca próbę.
"""


def save_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="nowy katalog lokalnego marketplace")
    args = parser.parse_args()
    destination = args.destination.expanduser().resolve()
    destination.mkdir()
    plugin = destination / "plugins" / NAME
    shutil.copytree(REPO / "plugins" / "graphic-designer", plugin,
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    for skill in (plugin / "skills").glob("*/SKILL.md"):
        skill.unlink()
    skill = plugin / "skills" / "gd03-render-test" / "SKILL.md"
    skill.parent.mkdir()
    skill.write_text(SKILL, encoding="utf-8")
    shutil.copy2(REPO / "tests" / "smoke_gd_macos_renderer.py", plugin / "scripts")
    shutil.copytree(REPO / "tests" / "fixture" / "graphic-designer" / "kiwi" / "brand",
                    plugin / "fixtures" / "kiwi" / "brand")
    manifest_path = plugin / "plugin.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest.update(name=NAME, version=VERSION, description="Próba eksportu PNG i PDF w ChatGPT Work.")
    extension = manifest["extensions"]["com.openai"]
    extension.pop("onboardingSkill", None)
    extension["interface"].update(
        displayName=TITLE,
        shortDescription="Próba eksportu na Macu",
        longDescription="Testuje pomiar, podgląd, PNG i PDF przez chrome-headless-shell.",
        defaultPrompt=["Uruchom próbę GD-03 na tym Macu."],
    )
    save_json(manifest_path, manifest)
    marketplace = {
        "name": MARKETPLACE,
        "interface": {"displayName": "guc-net GD-03 TEST"},
        "plugins": [{
            "name": NAME,
            "source": {"source": "local", "path": f"./plugins/{NAME}"},
            "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
            "category": "Creativity",
        }],
    }
    save_json(destination / ".agents" / "plugins" / "marketplace.json", marketplace)


if __name__ == "__main__":
    main()
