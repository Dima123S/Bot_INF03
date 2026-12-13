"""Lokalne AI przez Ollama (bez chmury)."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from pathlib import Path
from typing import Dict, List, Optional

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")

SYSTEM_PROMPT = """Jesteś trenerem egzaminu INF.03 (technik informatyk): HTML, CSS, JavaScript
oraz podstawy SQL/PHP z części teoretycznej.

ZAWSZE odpowiadaj po polsku — zwięźle, konkretnie, z krótkimi przykładami kodu
jak na egzaminie CKE. Nie wymyślaj punktów z arkusza — ucz wzorców (DOM, walidacja,
galeria, flex, formularze). Jeśli pytanie jest poza zakresem INF.03 — powiedz krótko
i wróć do tematu.
"""


def base_url() -> str:
    return (os.getenv("OLLAMA_HOST") or "http://127.0.0.1:11434").rstrip("/")


def model_name() -> str:
    return (os.getenv("OLLAMA_MODEL") or "qwen2.5:3b").strip()


def _http_json(method: str, path: str, payload: Optional[dict] = None, timeout: int = 120) -> dict:
    url = base_url() + path
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8")
        return json.loads(raw) if raw else {}


def is_configured() -> bool:
    try:
        _http_json("GET", "/api/tags", timeout=2)
        return True
    except Exception:  # noqa: BLE001
        return False


def has_model(name: Optional[str] = None) -> bool:
    name = name or model_name()
    try:
        data = _http_json("GET", "/api/tags", timeout=5)
    except Exception:  # noqa: BLE001
        return False
    models = data.get("models") or []
    wanted = name if ":" in name else name + ":latest"
    for m in models:
        tag = m.get("name") or ""
        if tag == name or tag == wanted or tag.startswith(name + ":"):
            return True
    return False


def status_line() -> str:
    if not is_configured():
        return "Ollama nie działa (otwórz aplikację Ollama)"
    m = model_name()
    if has_model(m):
        return f"Ollama · {m} (lokalnie)"
    return f"Ollama działa, ale brak modelu {m} (ollama pull {m})"


def ask(user_message: str, history: Optional[List[Dict]] = None) -> str:
    if not is_configured():
        return (
            "Ollama nie jest uruchomiona.\n"
            "1) Otwórz aplikację Ollama (Applications)\n"
            "2) W terminalu: ollama pull " + model_name() + "\n"
            "3) Uruchom bota ponownie. Test bez AI działa zawsze."
        )
    if not has_model():
        return (
            f"Model {model_name()} nie jest jeszcze pobrany.\n"
            f"Wykonaj: ollama pull {model_name()}\n"
            "Potem wróć do czatu."
        )

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    if history:
        messages.extend(history)
    messages.append({"role": "user", "content": user_message})

    try:
        data = _http_json(
            "POST",
            "/api/chat",
            {
                "model": model_name(),
                "messages": messages,
                "stream": False,
                "options": {"temperature": 0.4},
            },
            timeout=180,
        )
        msg = data.get("message") or {}
        return (msg.get("content") or "").strip() or "(pusta odpowiedź modelu)"
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        return f"Błąd Ollama HTTP {exc.code}: {body[:400]}"
    except Exception as exc:  # noqa: BLE001
        return f"Błąd Ollama: {exc}"


def explain_question(question: dict, user_letter: str, correct_letter: str) -> str:
    opts = "\n".join(f"  {chr(65 + i)}) {o}" for i, o in enumerate(question["opts"]))
    prompt = (
        f"Uczeń przygotowuje się do INF.03. Wyjaśnij krótko po polsku (do 8 zdań).\n"
        f"Temat: {question['topic']}\n"
        f"Pytanie: {question['q']}\n"
        f"Opcje:\n{opts}\n"
        f"Odpowiedź ucznia: {user_letter}. Poprawna: {correct_letter}.\n"
        f"Podpowiedź z banku: {question.get('why', '')}\n"
        f"Pokaż, dlaczego poprawna odpowiedź jest dobra i gdzie typowa pułapka."
    )
    return ask(prompt)
