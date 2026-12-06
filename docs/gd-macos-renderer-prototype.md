# GD-03 — próba renderera na macOS

## Wynik próby

Na Macu arm64 z macOS 27.2.1 i Pythonem 3.14.6 wtyczka wykonała pomiar,
podgląd, eksport i kontrolę przez `chrome-headless-shell` 158.0.8127.107
z [Chrome for Testing](https://googlechromelabs.github.io/chrome-for-testing/).
W lokalnym procesie z pełnym dostępem renderer przeszedł 30 testów
`test_gd_render.py` i 22 kontrole próbnego zlecenia. W osobnym procesie
`status` odtworzył kierunek C i potwierdził kontrolę plików w `generated_images/`.

Relacja 1080 × 1920, jej podgląd ze strefami bezpiecznymi, PNG A3 i raster
PDF A3 miały po 0 różniących się pikseli względem Chrome 158.0.8127.108.
PDF ma jedną stronę 858,96 × 1207,92 pt (ok. 303 × 426 mm, A3 z 3 mm
spadu na stronę), a tło dochodzi do krawędzi. Tekst „Zażółć gęślą jaźń”
odczytał się poprawnie. Oba silniki użyły takiego samego rozmiaru strony i
zachowały dotychczasowy układ pól PDF.

Bezpośrednia próba powłoki w profilu CLI `workspace-write` (Seatbelt) zakończyła
się sygnałem SIGTRAP i utworzyła raport awarii. W tym samym profilu wtyczka
zapisała trzy szkice i wybór C, a przy próbie renderera zgłosiła `unavailable`
przed uruchomieniem silnika.

## Powtórzenie

Skrypt wskazuje renderer za pomocą istniejącego `GD_BROWSER`, uruchamia
polecenia wtyczki i zapisuje wynik w nowym katalogu projektu. Próbne materiały
pochodzą z testowej biblii marki.

```sh
python3 tests/smoke_gd_macos_renderer.py /ścieżka/do/chrome-headless-shell '/ścieżka/do/nowego projektu'
```

Testowana paczka mac-arm64 to
[`chrome-headless-shell-mac-arm64.zip`](https://storage.googleapis.com/chrome-for-testing-public/158.0.8127.107/mac-arm64/chrome-headless-shell-mac-arm64.zip).
SHA-256 pobranej paczki:
`9ab7c86e4bee7ad5d0d6ae4eb7f23ebf82392cb404ed1e92664095bd152265e7`.

## Kandydat `0.3.1-rc.1` do próby w Work

Paczka wydania zawiera osobny lokalny marketplace `guc-net-gd03-test`.
Rozpakuj ZIP i zainstaluj **Projektant grafik GD-03 (TEST)** z tego marketplace.
W nowej rozmowie Work wybierz tę wtyczkę i podaj pełne ścieżki do rozpakowanego
`chrome-headless-shell` i nowego folderu na próbę. Silnik jest dostępny w paczce
Chrome for Testing powyżej. W razie pytania o uprawnienia zatwierdź jednorazowo
wyłącznie polecenie próby. Wtyczka sprawdzi SHA-256 programu przed jego uruchomieniem.

Wiersz zaczynający się od `GD-03:` potwierdza relację PNG, jednostronicowy
PDF A3 ze spadem, wybór C i zapis kontroli. Przy błędzie zachowaj komunikat
i odnotuj, czy pojawiło się okno awarii. Każdą próbę wykonuj w nowym katalogu.

Paczka powstaje poleceniem `python3 tests/package_gd03_work.py <nowy-katalog>`.

## Wynik pierwszej próby w Work

W Work potwierdzono wersję `0.3.1-rc.1` i SHA-256 renderera. Katalog wynikowy
podano obok plików paczki, poza projektem otwartym w rozmowie. Zapis zakończył
się błędem `Operation not permitted`, a profil odrzucił wniosek o jednorazową
zgodę. Renderer nie wystartował i próba nie sprawdziła eksportu.

Skrypt obsługuje teraz `--prepare-only`. W profilu CLI `workspace-write`
zapisano w bieżącym projekcie A/B/C i odczytano wybór C bez uruchomienia
silnika. Wskazanie katalogu obok projektu zwróciło komunikat o braku zapisu
z pełną ścieżką.

Minimalna próba `WKWebView` na tym samym Macu lokalnie odczytała tekst i
utworzyła zrzut oraz PDF. W profilu CLI `workspace-write` WebKit zgłosił
odmowę dostępu do usług macOS, a nawigacja nie zakończyła się w limicie 12
sekund. Ta próba nie potwierdziła WebKit jako renderera dla tego profilu.

## Próba przez stały plik startowy w Work

W drugiej próbie zlecenie było w katalogu projektu. Stały plik startowy
wybrał wtyczkę `0.3.0`, a `render` i `check` po jednym razie uruchomiły
systemowy Chrome. Oba procesy zakończyły się `SIGABRT` przy rejestracji
aplikacji w macOS. Pojawiły się dwa okna awarii, a zapis wyniku pierwszej
awarii w ustawieniach był niedostępny. `chrome-headless-shell` nie był
używany w tej próbie.

`check` zgłasza teraz brak końcowego PNG dla danego formatu przed pomiarem
kompozycji. Próba regresji odtwarza awarię i niedostępny zapis diagnostyki,
a następnie potwierdza, że `check` nie ponawia startu silnika.

## Przyczyna zgłoszona przez macOS

Logi `launchd` z obu uruchomień Chrome 158.0.8127.108 zgłaszają odmowę
`mach-lookup` dla `com.apple.coreservices.launchservicesd` i
`com.apple.windowserver.active` z kodem 159 (`Sandbox restriction`).
Oba raporty procesu mają stos `_RegisterApplication → TransformProcessType
→ ChromeMain` i sygnał `SIGABRT`. To odpowiada [zgłoszeniu Codexa #30043](https://github.com/openai/codex/issues/30043).

Wtyczka sprawdza dostęp bieżącego procesu do tych dwóch usług przed próbą
uruchomienia renderera. Odmowa daje stan `unavailable` również gdy brakuje
`CODEX_SANDBOX`. Próba korzysta z wewnętrznego interfejsu macOS używanego
także przez WebKit. Gdy system nie udostępnia symboli, pozostaje sprawdzenie
znacznika. Odmowa jest wskazówką, że proces nie może wystartować. Stan
`ready` nadal wymaga prawdziwego pomiaru i zapisu PNG.

Zatwierdzona ścieżka eksportu zależy od profilu uruchamiania poleceń w aplikacji.
Lokalny `execpolicy check` pokazuje wynik dopasowania reguły, a rzeczywistą
możliwość eksportu potwierdza dopiero próba z poziomu Work. Przy Work Cloud
z dostępem do lokalnego Maca regułami zarządza administrator w
[Agent Security](https://learn.chatgpt.com/docs/enterprise/agent-security).

## Kryterium przed wydaniem

Wydanie testowe `0.3.1-rc.2` sprawdza ochronę przed awarią systemowego Chrome.
W profilu ograniczającym dostęp do usług macOS `render` powinien zgłosić
`RENDERER: unavailable`, a `check` brak gotowego PNG. W trakcie próby nie
powinien powstać nowy raport awarii Chrome. To kryterium dotyczy ochrony przed
awarią. Odbiór eksportu jest opisany poniżej.

W ChatGPT Work trzeba potwierdzić zatwierdzoną ścieżkę uruchomienia lokalnego
procesu z przypiętą wersją renderera. Kandydat wykorzystuje wspólne operacje
pomiaru, PNG i PDF oraz obecne zabezpieczenia Chromium i kompozycji.
Docelowy proces powinien przyjmować tylko kompozycję i zweryfikowane zasoby
projektu. Gdy ścieżka jest niedostępna, praca nad szkicem pozostaje dostępna,
a eksport kończy się komunikatem. Zwykły Chrome nie powinien być automatycznym
zastępstwem.

Próbę eksportu i kontroli PNG oraz PDF trzeba powtórzyć w pięciu nowych
rozmowach w aplikacji z normalnym profilem uprawnień. Wynikiem odbioru jest
poprawny eksport w projekcie i brak nowych raportów awarii w tych próbach.
Wyniki z lokalnego procesu i profilu CLI nie potwierdzają tego kryterium.
