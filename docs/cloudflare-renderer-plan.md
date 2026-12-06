# Plan renderera Cloudflare dla guc-net - studio grafik

Użytkownik instaluje jedną wtyczkę w ChatGPT. W Work przygotowuje i sprawdza
grafikę, a gotowy PNG lub PDF trafia do wybranego folderu zlecenia. Cloudflare
uruchamia Chromium poza ograniczeniami macOS, które blokowały eksport w
GD-03. Worker i renderer działają w Cloudflare. Infrastruktura guc-net za VPN
nie bierze udziału w tej ścieżce.

## Pierwsza próba na jednym zleceniu

1. Użyć próbnej relacji 1080 × 1920 i wydruku A3 z testową marką Kiwi Studio.
   Zachować pliki referencyjne, raport kontroli i wersję lokalnego Chromium.
   Wyniki referencyjne są udokumentowane w [próbie GD-03](https://github.com/guc-net/codex-marketplace/blob/graphic-designer-v0.3.1-rc.2/docs/gd-macos-renderer-prototype.md).
2. Uruchomić testowy Worker z połączeniem do Browser Run. Przekazać HTML
   z osadzonym fontem, logo i warstwami, wykorzystując sposób pakowania zasobów
   z lokalnego eksportera. Przeglądarka ma poczekać na fonty, zwrócić pomiary
   tej samej kompozycji oraz wygenerować PNG albo PDF. Na początek użyć jednej
   sesji Chromium na zlecenie i zamykać ją także po błędzie. Sprawdzić czas
   renderu, wersję silnika i koszt czasowy przy powtórkach. [Cloudflare Browser Run](https://developers.cloudflare.com/browser-run/get-started/)
3. Zarejestrować jedno testowe narzędzie eksportu w Work. Sprawdzić obsługę
   własnego narzędzia MCP na koncie testowym i przekazanie rzeczywistego pliku
   przez `openai/fileParams`. Zapisać zwrócony PNG w `final/` otwartego
   projektu i odczytać go z dysku. Sam podgląd pliku w czacie nie potwierdza
   zapisu w projekcie. Jeżeli zapis wymaga ręcznego pobrania, odnotować to
   przed rozbudową renderera. [Próba MCP w Work](https://developers.openai.com/plugins/quickstart) · [Obsługa plików w MCP](https://developers.openai.com/plugins/reference#file-apis)

## Odbiór

| Próba | Oczekiwany wynik |
| --- | --- |
| Relacja | Odczytany z projektu PNG ma 1080 × 1920. Font marki, polskie znaki, łamanie wierszy, logo i przezroczystość są zgodne z referencją. |
| Wydruk | PDF A3 ma jedną stronę 303 × 426 mm z 3 mm spadu. Sprawdzamy osadzenie fontu i porównujemy wygląd strony po rasteryzacji. |
| Kontrola | Pomiar, podgląd i eksport używają tego samego silnika. Raport dotyczy konkretnego pliku i wersji kompozycji. |
| Folder projektu | Work zapisuje i odczytuje rezultat w wybranym folderze. W razie błędu zachowuje poprzednią sprawdzoną wersję, a rezultat bez lokalnego zapisu jest opisany jako dostępny do pobrania. |
| Instalacja | Druga osoba instaluje wtyczkę raz, wyszukuje ją w ChatGPT i kończy próbę przy zwykłych uprawnieniach, bez osobnej aplikacji ani zmian w systemie. |

## Dostęp i darmowe limity

- Prototyp używa przygotowanych materiałów testowych. Przed pierwszym
  wysłaniem materiałów użytkownika wtyczka informuje, że render odbędzie się
  w Cloudflare i które pliki przekaże. Fonty muszą mieć licencję pozwalającą
  na tę formę użycia.
- Publiczny adres HTTPS wymaga uwierzytelnienia użytkownika. Narzędzie
  przyjmuje pojedynczą kompozycję i zatwierdzone zasoby zlecenia. Przeglądarka
  działa z zablokowanymi połączeniami wychodzącymi. Endpoint ma limity rozmiaru
  i liczby zleceń. Logowanie obejmuje wynik i czasy, a treść grafiki nie jest
  logowana. [Uwierzytelnianie MCP](https://developers.openai.com/plugins/build/auth)
- Browser Run Free daje 10 minut przeglądarki na dzień na konto. Sesje mają
  limit trzech aktywnych przeglądarek i startu jednej na 20 sekund. Quick
  Actions mają osobny limit jednego żądania na 10 sekund. Zmierzyć czas
  przeglądarki i CPU Workera, który na Free ma 10 ms CPU na żądanie. Po
  wyczerpaniu limitu wtyczka zachowuje zlecenie i podaje powód oraz możliwy
  termin ponowienia. [Limity Browser Run](https://developers.cloudflare.com/browser-run/limits/) · [Limity Workers](https://developers.cloudflare.com/workers/platform/limits/)

## Status

Plan gotowy do prototypu. Na Cloudflare nie ma jeszcze wdrożonego renderera.
Pierwszym wynikiem ma być pełna próba transportu jednego PNG z Work do
Cloudflare i z powrotem do folderu projektu. Po niej rozszerzamy test o PDF
i kolejne zlecenia.
