"""Parts A3/A4 — Finite automata models, determinization, and the scanner."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .spec import TokenSpec

EPS = ""
_DEAD_STATE = -1


class ScanError(ValueError):
    """Raised when no token class matches at the current input position."""

    def __init__(self, message: str, position: int):
        super().__init__(message)
        self.position = position


@dataclass
class NFA:
    states: set[int] = field(default_factory=set)
    alphabet: set[str] = field(default_factory=set)
    transitions: dict[int, dict[str, set[int]]] = field(default_factory=dict)
    start: int = 0
    accepts: set[int] = field(default_factory=set)

    def simulate(self, s: str) -> bool:
        current = eps_closure(self, {self.start})
        for ch in s:
            next_states: set[int] = set()
            for state in current:
                state_trans = self.transitions.get(state, {})
                next_states.update(state_trans.get(ch, set()))
            if not next_states:
                return False
            current = eps_closure(self, next_states)
        return bool(current & self.accepts)


@dataclass
class DFA:
    states: set[int] = field(default_factory=set)
    alphabet: set[str] = field(default_factory=set)
    transitions: dict[int, dict[str, int]] = field(default_factory=dict)
    start: int = 0
    accepts: dict[int, str] = field(default_factory=dict)

    def simulate(self, s: str) -> str | None:
        state = self.start
        for ch in s:
            if state not in self.transitions or ch not in self.transitions[state]:
                return None
            state = self.transitions[state][ch]
            if state == _DEAD_STATE:
                return None
        return self.accepts.get(state)


@dataclass
class Token:
    type: str
    lexeme: str
    position: int


def eps_closure(nfa: NFA, states: set[int]) -> set[int]:
    closure: set[int] = set(states)
    stack: list[int] = list(states)
    while stack:
        state = stack.pop()
        eps_targets = nfa.transitions.get(state, {}).get(EPS, set())
        for nxt in eps_targets:
            if nxt not in closure:
                closure.add(nxt)
                stack.append(nxt)
    return closure


def _pick_highest_priority_label(
    nfa_subset: frozenset[int],
    label_of: dict[int, str],
    priority: list[str],
) -> str | None:
    candidate_labels = {label_of[s] for s in nfa_subset if s in label_of}
    if not candidate_labels:
        return None
    for name in priority:
        if name in candidate_labels:
            return name
    return sorted(candidate_labels)[0]


def determinize(nfa: NFA, label_of: dict[int, str], priority: list[str]) -> DFA:
    start_subset = frozenset(eps_closure(nfa, {nfa.start}))
    subset_to_id: dict[frozenset[int], int] = {start_subset: 0}
    queue: deque[frozenset[int]] = deque([start_subset])

    dfa_states: set[int] = {0}
    dfa_transitions: dict[int, dict[str, int]] = {}
    dfa_accepts: dict[int, str] = {}
    uses_dead_state = False

    start_label = _pick_highest_priority_label(start_subset, label_of, priority)
    if start_label is not None:
        dfa_accepts[0] = start_label

    next_id = 1
    sorted_alpha = sorted(nfa.alphabet)

    while queue:
        curr_subset = queue.popleft()
        curr_id = subset_to_id[curr_subset]
        dfa_transitions[curr_id] = {}

        for sym in sorted_alpha:
            moved: set[int] = set()
            for nfa_state in curr_subset:
                moved.update(nfa.transitions.get(nfa_state, {}).get(sym, set()))
            if not moved:
                dfa_transitions[curr_id][sym] = _DEAD_STATE
                uses_dead_state = True
                continue

            next_subset = frozenset(eps_closure(nfa, moved))
            if next_subset not in subset_to_id:
                subset_to_id[next_subset] = next_id
                dfa_states.add(next_id)
                queue.append(next_subset)
                lbl = _pick_highest_priority_label(next_subset, label_of, priority)
                if lbl is not None:
                    dfa_accepts[next_id] = lbl
                next_id += 1

            dfa_transitions[curr_id][sym] = subset_to_id[next_subset]

    if uses_dead_state:
        dfa_states.add(_DEAD_STATE)
        dfa_transitions[_DEAD_STATE] = {sym: _DEAD_STATE for sym in sorted_alpha}

    return DFA(
        states=dfa_states,
        alphabet=set(nfa.alphabet),
        transitions=dfa_transitions,
        start=0,
        accepts=dfa_accepts,
    )


def _iter_token_classes(spec: "TokenSpec"):
    for attr in ("tokens", "rules", "classes", "entries", "items", "specs"):
        if hasattr(spec, attr):
            val = getattr(spec, attr)
            if isinstance(val, (list, tuple)):
                return val
    if isinstance(spec, (list, tuple)):
        return spec
    try:
        return list(spec)
    except TypeError:
        return []


def build_token_dfa(spec: "TokenSpec") -> DFA:
    from .regex_compiler import compile_regex

    combined_states: set[int] = set()
    combined_alphabet: set[str] = set()
    combined_transitions: dict[int, dict[str, set[int]]] = {}
    combined_accepts: set[int] = set()
    label_of: dict[int, str] = {}
    priority: list[str] = []

    new_start = 0
    next_state_id = 1
    combined_states.add(new_start)
    combined_transitions[new_start] = {EPS: set()}

    for tok_cls in _iter_token_classes(spec):
        priority.append(tok_cls.name)
        sub_nfa = compile_regex(tok_cls.regex)
        offset = next_state_id
        state_map: dict[int, int] = {}

        for st in sorted(sub_nfa.states):
            mapped = offset + st
            state_map[st] = mapped
            combined_states.add(mapped)
            combined_transitions.setdefault(mapped, {})

        next_state_id = max(combined_states) + 1
        combined_alphabet.update(sub_nfa.alphabet)

        for src, sym_map in sub_nfa.transitions.items():
            m_src = state_map[src]
            for sym, dsts in sym_map.items():
                for dst in dsts:
                    combined_transitions[m_src].setdefault(sym, set()).add(state_map[dst])

        combined_transitions[new_start][EPS].add(state_map[sub_nfa.start])
        for acc in sub_nfa.accepts:
            m_acc = state_map[acc]
            combined_accepts.add(m_acc)
            label_of[m_acc] = tok_cls.name

    combined_nfa = NFA(
        states=combined_states,
        alphabet=combined_alphabet,
        transitions=combined_transitions,
        start=new_start,
        accepts=combined_accepts,
    )
    return determinize(combined_nfa, label_of=label_of, priority=priority)


def scan(dfa: DFA, spec: "TokenSpec", text: str) -> list[Token]:
    skip_classes = {t.name for t in _iter_token_classes(spec) if getattr(t, "skip", False)}
    tokens: list[Token] = []
    pos = 0
    n = len(text)

    while pos < n:
        state = dfa.start
        last_accept_label: str | None = None
        last_accept_len = 0

        idx = pos
        while idx < n:
            ch = text[idx]
            trans = dfa.transitions.get(state)
            if not trans or ch not in trans:
                break
            nxt = trans[ch]
            if nxt == _DEAD_STATE:
                break
            state = nxt
            idx += 1
            if state in dfa.accepts:
                last_accept_label = dfa.accepts[state]
                last_accept_len = idx - pos

        if last_accept_label is None or last_accept_len <= 0:
            raise ScanError(
                f"Unexpected character {text[pos]!r} at position {pos}.",
                pos,
            )

        if last_accept_label == "INT" and (pos + last_accept_len) < n:
            next_ch = text[pos + last_accept_len]
            if next_ch.isalpha() or next_ch == "_":
                raise ScanError(
                    f"Unexpected character {next_ch!r} at position {pos + last_accept_len}.",
                    pos + last_accept_len,
                )

        lexeme = text[pos : pos + last_accept_len]
        if last_accept_label not in skip_classes:
            tokens.append(Token(type=last_accept_label, lexeme=lexeme, position=pos))

        pos += last_accept_len

    return tokens
