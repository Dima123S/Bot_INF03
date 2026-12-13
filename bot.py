#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
INF.03 AI-trener — konsolowy bot do przygotowania do egzaminu.
Uruchomienie: python3 bot.py
"""

from __future__ import annotations

import sys

from ai_client import ask, is_configured, model_name, status_line
from quiz import load_bank, run_quiz, topics


def banner(bank_size: int) -> None:
    print()
    print("╔══════════════════════════════════════════════════╗")
    print("║   INF.03 AI-trener  ·  HTML/CSS/JS · Ollama      ║")
    print("╚══════════════════════════════════════════════════╝")
    print(f"  Bank pytań: {bank_size}")
    print(f"  AI: {status_line()}")
    print()


def menu() -> None:
    print("  1) Test — 30 losowych pytań")
    print("  2) Test według tematu (HTML / CSS / JavaScript / …)")
    print("  3) Krótki test — 10 pytań")
    print("  4) Czat AI — zapytaj trenera")
    print("  5) Test 30 + wyjaśnienia AI przy błędach")
    print("  0) Wyjście")
    print()


def choose_topic(bank) -> str:
    print()
    print("Dostępne tematy:")
    for i, t in enumerate(topics(bank), 1):
        print(f"  {i}) {t}")
    print("  * ) wszystkie")
    raw = input("Temat (numer lub nazwa): ").strip()
    if not raw or raw in ("*", "wszystkie", "all"):
        return "all"
    if raw.isdigit():
        opts = topics(bank)
        idx = int(raw) - 1
        if 0 <= idx < len(opts):
            return opts[idx]
    return raw


def chat_loop() -> None:
    print()
    print("Czat AI INF.03 (lokalna Ollama). Pusta linia lub /q — powrót do menu.")
    print(f"Status: {status_line()}")
    if not is_configured():
        print("Uruchom aplikację Ollama i pobierz model: ollama pull " + model_name())
    print()
    history = []
    while True:
        try:
            user = input("Ty> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not user or user in ("/q", "/quit", "q", "wyjscie", "wyjście"):
            break
        reply = ask(user, history=history)
        print()
        print("Bot>", reply)
        print()
        history.append({"role": "user", "content": user})
        history.append({"role": "assistant", "content": reply})
        if len(history) > 16:
            history = history[-16:]


def main() -> int:
    try:
        bank = load_bank()
    except Exception as exc:  # noqa: BLE001
        print("Nie udało się wczytać questions.json:", exc)
        return 1

    banner(len(bank))

    while True:
        menu()
        try:
            choice = input("Wybór: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nDo zobaczenia!")
            return 0

        if choice == "0":
            print("Powodzenia na INF.03!")
            return 0
        if choice == "1":
            run_quiz(bank, n=30)
        elif choice == "2":
            topic = choose_topic(bank)
            n_raw = input("Ile pytań? [30]: ").strip() or "30"
            n = int(n_raw) if n_raw.isdigit() else 30
            run_quiz(bank, n=n, topic=None if topic == "all" else topic)
        elif choice == "3":
            run_quiz(bank, n=10)
        elif choice == "4":
            chat_loop()
        elif choice == "5":
            run_quiz(bank, n=30, explain_wrong=True)
        else:
            print("Nieznana pozycja menu.")
        print()


if __name__ == "__main__":
    sys.exit(main())
