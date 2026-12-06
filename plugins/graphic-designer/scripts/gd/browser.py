"""Przeglądarka bez okna: wyszukiwanie, zrzut ekranu, DOM po skryptach, PDF."""
from __future__ import annotations

import hashlib
import json
import os
import plistlib
import shutil
import signal
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Callable, List

from . import png
from .common import GdError, gd_home

TIMEOUT = 120
VIRTUAL_TIME_MS = 5000

_MAC = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser"]
_LINUX = ["google-chrome", "chromium", "chromium-browser", "microsoft-edge"]
_WIN = [("Google", "Chrome", "Application", "chrome.exe"),
        ("Microsoft", "Edge", "Application", "msedge.exe")]

# Przeglądarka po regule Codexa działa poza piaskownicą (i z siecią), więc odcinamy to, czego do
# składania grafiki nie potrzebuje: rozszerzenia, synchronizację, ruch w tle i rozwiązywanie nazw
# (żadna nazwa hosta się nie rozwiąże). Drugą linią obrony jest zasada CSP wstrzykiwana do strony.
HARDEN_FLAGS = ["--disable-extensions", "--disable-sync", "--disable-background-networking",
                "--host-resolver-rules=MAP * ~NOTFOUND"]

_HINT = ("zainstaluj Google Chrome (albo Chromium, Microsoft Edge) albo wskaż przeglądarkę zmienną "
         "środowiskową GD_BROWSER=<ścieżka do pliku programu>")


def _candidates() -> List[Path]:
    out: List[Path] = [Path(p) for p in _MAC]
    for name in _LINUX:
        found = shutil.which(name)
        if found:
            out.append(Path(found))
    for var in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        base = os.environ.get(var)
        if base:
            out.extend(Path(base).joinpath(*parts) for parts in _WIN)
    return out


def find() -> Path:
    env = os.environ.get("GD_BROWSER")
    if env:
        p = Path(env).expanduser()
        if p.is_file():
            return p
        raise GdError(f"NO BROWSER: GD_BROWSER wskazuje {env}, a tam nie ma pliku. "
                      f"Popraw ścieżkę albo usuń zmienną. Inaczej: {_HINT}")
    for p in _candidates():
        if p.is_file():
            return p
    raise GdError(f"NO BROWSER: nie znalazłem przeglądarki. {_HINT}")


NEXT_TEST = ("Następny krok: po zmianie konfiguracji ponów eksport albo uruchom jawnie "
             "`env --test-renderer`.")
BLOCKED_HINT = ("wykryto CODEX_SANDBOX=seatbelt; uruchomienie renderera jest wstrzymane. "
                "Następny krok: użyj zatwierdzonej ścieżki eksportu, jeśli jest dostępna.")
MAC_SERVICES = ("com.apple.coreservices.launchservicesd", "com.apple.windowserver.active")


def _mac_blocked_services() -> List[str]:
    """Sprawdź uprawnienia bieżącego procesu, bez połączenia z usługą ani startu Chrome."""
    if sys.platform != "darwin":
        return []
    import ctypes

    try:
        sandbox = ctypes.CDLL("/usr/lib/libsandbox.1.dylib")
        check = sandbox.sandbox_check
        check.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int]
        check.restype = ctypes.c_int
        # Wewnętrzny interfejs systemu, używany też przez WebKit.
        # SANDBOX_FILTER_GLOBAL_NAME = 2. Brak symbolu oznacza brak wyniku.
        flags = 2 | ctypes.c_int.in_dll(sandbox, "SANDBOX_CHECK_NO_REPORT").value
    except (AttributeError, OSError, ValueError):
        return []
    return [service for service in MAC_SERVICES
            if check(os.getpid(), b"mach-lookup", flags, ctypes.c_char_p(service.encode("ascii"))) > 0]


def _renderer_blocked() -> str:
    """Zgłoszona piaskownica lub faktyczna odmowa dostępu do usług macOS."""
    if os.environ.get("CODEX_SANDBOX") == "seatbelt" and not os.environ.get("GD_BROWSER_TRY"):
        return BLOCKED_HINT
    services = _mac_blocked_services()
    if services:
        return ("macOS blokuje dostęp do usług wymaganych do startu renderera ("
                + ", ".join(services) + "). "
                "Następny krok: użyj zatwierdzonej ścieżki eksportu, jeśli jest dostępna.")
    return ""


def _is_root() -> bool:
    return hasattr(os, "geteuid") and os.geteuid() == 0


def _identity(exe: Path) -> dict:
    """Rozpoznaj plik i wersję bez uruchamiania przeglądarki."""
    command = str(exe.absolute())
    exe = exe.resolve()
    stat = exe.stat()
    version = None
    if exe.parent.name == "MacOS":
        try:
            with (exe.parent.parent / "Info.plist").open("rb") as plist:
                version = plistlib.load(plist).get("CFBundleShortVersionString")
        except (OSError, ValueError, AttributeError, plistlib.InvalidFileException):
            pass
    return {"path": str(exe), "command": command, "version": version,
            "size": stat.st_size, "mtime_ns": stat.st_mtime_ns,
            "platform": sys.platform, "sandbox": os.environ.get("CODEX_SANDBOX") or "unknown",
            "codex": bool(os.environ.get("CODEX_THREAD_ID")), "launcher": os.environ.get("GD_LAUNCHER_PATH"),
            "forced": bool(os.environ.get("GD_BROWSER_TRY")), "root": _is_root()}


def _state_path(identity: dict) -> Path:
    key = hashlib.sha256(json.dumps(identity, sort_keys=True).encode("ascii")).hexdigest()
    return gd_home() / "renderer" / f"{key}.json"


def _read_state(identity: dict) -> dict:
    try:
        data = json.loads(_state_path(identity).read_text(encoding="utf-8"))
        if (isinstance(data, dict) and data.get("state") in ("ready", "failed")
                and isinstance(data.get("detail"), str)):
            return data
    except (OSError, ValueError):
        pass
    return {"state": "untested"}


def _write_state(identity: dict, state: str, detail: str = "") -> bool:
    path = _state_path(identity)
    tmp = None
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=path.parent, encoding="utf-8", mode="w", delete=False) as f:
            tmp = Path(f.name)
            json.dump({"renderer": identity, "state": state, "detail": detail}, f, ensure_ascii=False)
        tmp.replace(path)
        return True
    except OSError:
        return False
    finally:
        if tmp is not None:
            try:
                tmp.unlink(missing_ok=True)
            except OSError:
                pass


def renderer_state() -> tuple[str, str]:
    """Stan konfiguracji i zapamiętany wynik. Sam odczyt niczego nie uruchamia."""
    try:
        exe = find()
        identity = _identity(exe)
    except (GdError, OSError) as e:
        return "unavailable", str(e)
    if blocked := _renderer_blocked():
        return "unavailable", blocked
    result = _read_state(identity)
    detail = result["detail"] if result["state"] == "failed" else f"przeglądarka {exe}"
    return result["state"], detail


def renderer_identity() -> dict:
    try:
        return _identity(find())
    except (GdError, OSError) as e:
        raise GdError(f"RENDERER: unavailable — {e}") from e


def record_ready(identity: dict) -> None:
    try:
        if identity == renderer_identity():
            _write_state(identity, "ready")
    except GdError:
        pass


def failure_message(detail: str) -> str:
    return f"RENDERER: failed — {detail}. {NEXT_TEST}"


def _exit_detail(code: int, stderr: str) -> str:
    # Na Windows kody procesu nie są sygnałami POSIX.
    if os.name == "posix":
        number = -code if code < 0 else code - 128
        try:
            name = signal.Signals(number).name
        except ValueError:
            pass
        else:
            return f"przeglądarka zakończyła się sygnałem {name} (kod {code})"
    detail = " ".join(stderr.split())[-240:]
    shown = f"0x{code:08X}" if os.name == "nt" and code >= 0x80000000 else str(code)
    return f"przeglądarka zakończyła się kodem {shown}" + (f" ({detail})" if detail else "")


def _record_failure(identity: dict, detail: str) -> GdError:
    detail = " ".join(detail.split())[:350].rstrip(". ")
    message = failure_message(detail)
    if not _write_state(identity, "failed", detail):
        message += " Zapis wyniku diagnostyki jest niedostępny."
    return GdError(message)


def _exec(target: str, extra: List[str], w: int, h: int, capture_stdout: bool = False,
          retry: bool = False, timeout: int = TIMEOUT) -> str:
    identity = renderer_identity()
    if blocked := _renderer_blocked():
        raise GdError(f"RENDERER: unavailable — {blocked}")
    if not retry:
        previous = _read_state(identity)
        if previous["state"] == "failed":
            raise GdError(failure_message(previous["detail"]))
    try:
        profile = tempfile.mkdtemp(prefix="gd-profile-")
    except OSError as e:
        raise GdError(f"nie mogę utworzyć tymczasowego profilu przeglądarki: {e}") from e
    try:
        cmd = [identity["command"], "--headless", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
               "--no-default-browser-check", f"--user-data-dir={profile}",
               f"--window-size={w},{h}", f"--virtual-time-budget={VIRTUAL_TIME_MS}",
               "--default-background-color=00000000"] + HARDEN_FLAGS
        if _is_root():
            cmd.append("--no-sandbox")
        if os.name == "posix":
            cmd.append("--disable-dev-shm-usage")
        cmd += extra + [target]
        try:
            proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout)
        except subprocess.TimeoutExpired:
            detail = f"przeglądarka nie skończyła w {timeout} s i została przerwana"
        except OSError as e:
            detail = f"nie mogę uruchomić przeglądarki {identity['path']}: {e}"
        else:
            stderr = proc.stderr.decode("utf-8", "replace")
            stderr = "\n".join(line for line in stderr.splitlines()
                               if "Trying to load the allocator" not in line)
            _run.last_stderr = stderr  # type: ignore[attr-defined]
            if proc.returncode == 0:
                return proc.stdout.decode("utf-8", "replace") if capture_stdout else ""
            detail = _exit_detail(proc.returncode, stderr)
    finally:
        shutil.rmtree(profile, ignore_errors=True)
    if retry:
        raise GdError(detail)
    raise _record_failure(identity, detail)


def _run(html: Path, extra: List[str], w: int, h: int, capture_stdout: bool = False,
         retry: bool = False) -> str:
    return _exec(Path(html).resolve().as_uri(), extra, w, h, capture_stdout,
                 retry=retry, timeout=30 if retry else TIMEOUT)


def test_renderer(probe: Callable[[], None]) -> None:
    """Jawnie ponów próbę i zapisz wynik znanej kompozycji testowej."""
    identity = renderer_identity()
    if blocked := _renderer_blocked():
        raise GdError(f"RENDERER: unavailable — {blocked}")
    try:
        probe()
        if identity != renderer_identity():
            raise GdError("wersja lub konfiguracja renderera zmieniła się w trakcie próby")
    except (GdError, OSError) as e:
        raise _record_failure(identity, str(e)) from e
    if not _write_state(identity, "ready"):
        raise GdError("próba renderera przeszła, ale zapis wyniku diagnostyki jest niedostępny")


def _tail() -> str:
    return getattr(_run, "last_stderr", "")[-600:]


def screenshot(html: Path, out: Path, w: int, h: int, *, retry: bool = False) -> None:
    tmp = Path(tempfile.mkdtemp(prefix="gd-shot-"))
    try:
        shot = tmp / "shot.png"
        _run(html, [f"--screenshot={shot}"], w, h, retry=retry)
        if not shot.is_file():
            raise GdError(f"przeglądarka nie zapisała zrzutu. {_tail()}")
        got = png.size(shot)
        if tuple(got) != (w, h):
            raise GdError(f"zrzut ma rozmiar {got[0]}×{got[1]} zamiast {w}×{h}. {_tail()}")
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(shot, out)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def dump_dom(html: Path, w: int, h: int, *, retry: bool = False) -> str:
    return _run(html, ["--dump-dom"], w, h, capture_stdout=True, retry=retry)


def pdf(html: Path, out: Path, w: int, h: int) -> None:
    tmp = Path(tempfile.mkdtemp(prefix="gd-pdf-"))
    try:
        dest = tmp / "out.pdf"
        _run(html, [f"--print-to-pdf={dest}", "--no-pdf-header-footer"], w, h)
        if not dest.is_file():
            raise GdError(f"przeglądarka nie zapisała PDF. {_tail()}")
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(dest, out)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
