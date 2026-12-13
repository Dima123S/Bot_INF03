"""Ładowanie banku i przeprowadzanie testu INF.03."""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent
BANK_PATH = ROOT / "questions.json"


def load_bank() -> List[Dict]:
    data = json.loads(BANK_PATH.read_text(encoding="utf-8"))
    if not isinstance(data, list) or not data:
        raise RuntimeError(f"Pusty bank: {BANK_PATH}")
    return data


def topics(bank: List[Dict]) -> List[str]:
    return sorted({q["topic"] for q in bank})


def filter_by_topic(bank: List[Dict], topic: Optional[str]) -> List[Dict]:
    if not topic or topic.lower() in ("all", "wszystkie", "*"):
        return list(bank)
    t = topic.lower()
    return [q for q in bank if q["topic"].lower() == t]


def pick_questions(bank: List[Dict], n: int = 30, topic: Optional[str] = None) -> List[Dict]:
    pool = filter_by_topic(bank, topic)
    if not pool:
        raise ValueError(f"Brak pytań dla tematu: {topic}")
    n = min(n, len(pool))
    return random.sample(pool, n)


def letter(index: int) -> str:
    return chr(65 + index)


def shuffle_options(q: Dict) -> Tuple[List[str], int]:
    """Tasuje odpowiedzi, żeby poprawna litera nie była zawsze B."""
    pairs = list(enumerate(q["opts"]))
    random.shuffle(pairs)
    opts = [text for _, text in pairs]
    # stary indeks poprawnej → nowe miejsce
    old_correct = q["a"]
    new_correct = next(i for i, (old_i, _) in enumerate(pairs) if old_i == old_correct)
    return opts, new_correct


def parse_answer(raw: str, n_opts: int = 4) -> Optional[int]:
    s = (raw or "").strip().upper()
    if not s:
        return None
    if s in ("Q", "WYJSCIE", "WYJŚCIE", "EXIT", "QUIT"):
        return -1
    if len(s) == 1 and "A" <= s <= "Z":
        idx = ord(s) - 65
        if 0 <= idx < n_opts:
            return idx
    if s.isdigit():
        idx = int(s) - 1
        if 0 <= idx < n_opts:
            return idx
    return None


def run_quiz(
    bank: List[Dict],
    n: int = 30,
    topic: Optional[str] = None,
    explain_wrong: bool = False,
) -> Tuple[int, int]:
    """Interaktywny test. Zwraca (poprawne, zadane)."""
    from ai_client import explain_question, is_configured

    try:
        questions = pick_questions(bank, n=n, topic=topic)
    except ValueError as exc:
        print(exc)
        return 0, 0

    correct = 0
    asked = 0
    label = topic or "wszystkie tematy"
    print()
    print("=" * 56)
    print(f"  TEST INF.03 — {len(questions)} pytań ({label})")
    print("  Odpowiedź: A/B/C/D  |  wyjście: Q")
    print("=" * 56)

    for i, q in enumerate(questions, 1):
        opts, right = shuffle_options(q)
        shown = dict(q)
        shown["opts"] = opts
        shown["a"] = right

        print()
        print(f"[{i}/{len(questions)}] [{q['topic']}]")
        print(q["q"])
        for j, opt in enumerate(opts):
            print(f"  {letter(j)}) {opt}")

        while True:
            raw = input("Twoja odpowiedź: ")
            idx = parse_answer(raw, len(opts))
            if idx == -1:
                print()
                print(f"Przerwano. Poprawne: {correct}/{asked}")
                return correct, asked
            if idx is None:
                print("  Wpisz A, B, C albo D (lub Q).")
                continue
            break

        asked += 1
        if idx == right:
            correct += 1
            print(f"  ✓ Dobrze. {q.get('why', '')}")
        else:
            print(f"  ✗ Źle. Poprawnie: {letter(right)}) {opts[right]}")
            print(f"    {q.get('why', '')}")
            if explain_wrong and is_configured():
                ans = input("  Wyjaśnić przez AI? [t/N]: ").strip().lower()
                if ans in ("t", "tak", "y", "yes"):
                    print()
                    print(explain_question(shown, letter(idx), letter(right)))
                    print()

    pct = round(100 * correct / asked) if asked else 0
    print()
    print("=" * 56)
    print(f"  WYNIK: {correct}/{asked}  ({pct}%)")
    if pct >= 80:
        print("  Świetnie — pewny poziom.")
    elif pct >= 60:
        print("  Nieźle — powtórz słabsze tematy.")
    else:
        print("  Potrzeba więcej treningu — pomaga tryb czatu AI.")
    print("=" * 56)
    return correct, asked
