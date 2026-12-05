# guc-net — pluginy do Codexa

Marketplace pluginów do **Codexa** (w aplikacji desktopowej ChatGPT i w Codex CLI).
Jedno repozytorium, wiele pluginów: dodajesz je raz, a kolejne pluginy i ich nowe
wersje przychodzą z tego samego miejsca.

| Plugin | Co robi | Wersja |
|---|---|---|
| [komiks](plugins/komiks/) | Pracownia komiksu ze stałymi postaciami: biblia stylu i postaci z zatwierdzanymi zmianami, odcinki z wersjami plansz, strona HTML | 0.3.0 |
| [graphic-designer](plugins/graphic-designer/) | Projektant grafik zgodnych z marką: biblia marki, plakaty i posty składane z warstw, sprawdzanie kontrastu, znaków i stref bezpiecznych, zapis każdej wersji | 0.2.2 |

## Instalacja

Krok po kroku, ze zrzutami: [docs/instalacja.md](docs/instalacja.md).
W skrócie (terminal albo poproś o to Codexa):

```
codex plugin marketplace add guc-net/codex-marketplace
codex plugin add komiks@guc-net      # albo: graphic-designer@guc-net
```

Potem uruchom ponownie aplikację ChatGPT i zacznij nową rozmowę w Codexie.

## Aktualizacja

Sprawdzanie aktualizacji graphic-designer jest osobną czynnością. Plugin komiks informuje o nowej wersji na początku rozmowy.
Ręcznie:

```
codex plugin marketplace upgrade guc-net
```

## Dla twórców

```
.agents/plugins/marketplace.json   # katalog pluginów (nazwa marketplace: guc-net)
plugins/<plugin>/plugin.json       # manifest (format Agent Plugins + extensions.com.openai)
plugins/<plugin>/skills/*/SKILL.md # skille
plugins/<plugin>/CHANGELOG.md      # „co nowego” — czyta go plugin przy aktualizacji
tests/                             # python -m unittest discover -s tests
```

Wydanie: podbij `version` w `plugin.json`, dopisz sekcję na górze `CHANGELOG.md`
(pierwsza sekcja musi mieć tę samą wersję — pilnuje tego test) i scal do `main`.
Resztę robi CI: gdy testy przejdą, a wersja nie ma jeszcze tagu, zadanie `wydanie`
tworzy tag `<plugin>-v<wersja>` i wydanie na GitHubie z notatkami z sekcji CHANGELOG
(`.github/scripts/wydanie.py`; `--sprawdz` pokazuje plan bez wydawania). Scalenie bez
zmiany wersji niczego nie wydaje. Użytkownicy dostają wersję z `main` (tak działa
`marketplace upgrade`), więc **`main` = wydana wersja**.

Licencja: MIT.
