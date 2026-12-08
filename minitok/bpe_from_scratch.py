"""Bonus — Byte-Pair Encoding (BPE) from scratch."""

from __future__ import annotations

from collections import Counter


def train_bpe(corpus: str, num_merges: int) -> list[tuple[str, str]]:
    if num_merges <= 0 or not corpus:
        return []

    tokens: list[str] = list(corpus)
    merges: list[tuple[str, str]] = []

    for _ in range(num_merges):
        if len(tokens) < 2:
            break

        pair_counts: Counter[tuple[str, str]] = Counter()
        for i in range(len(tokens) - 1):
            pair_counts[(tokens[i], tokens[i + 1])] += 1

        if not pair_counts:
            break

        best_pair = max(
            pair_counts.keys(),
            key=lambda p: (pair_counts[p], -p[0].encode("utf-8")[0] if p[0] else 0),
        )
        # Deterministic tie-break by highest count, then lexicographically smallest pair
        best_pair = min(
            (p for p, c in pair_counts.items() if c == max(pair_counts.values())),
            key=lambda p: p,
        )

        merges.append(best_pair)
        a, b = best_pair
        merged_sym = a + b

        new_tokens: list[str] = []
        i = 0
        while i < len(tokens):
            if i + 1 < len(tokens) and tokens[i] == a and tokens[i + 1] == b:
                new_tokens.append(merged_sym)
                i += 2
            else:
                new_tokens.append(tokens[i])
                i += 1
        tokens = new_tokens

    return merges


def encode(text: str, merges: list[tuple[str, str]]) -> list[str]:
    if not text:
        return []

    tokens: list[str] = list(text)
    for a, b in merges:
        merged_sym = a + b
        i = 0
        new_tokens: list[str] = []
        while i < len(tokens):
            if i + 1 < len(tokens) and tokens[i] == a and tokens[i + 1] == b:
                new_tokens.append(merged_sym)
                i += 2
            else:
                new_tokens.append(tokens[i])
                i += 1
        tokens = new_tokens

    return tokens


def decode(tokens: list[str]) -> str:
    return "".join(tokens)
