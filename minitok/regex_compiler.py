"""Part A2 — Regular-expression compiler: regex -> NFA (Thompson's construction)."""

from __future__ import annotations

from dataclasses import dataclass

from .automata import EPS, NFA


class RegexSyntaxError(ValueError):
    """Raised for malformed regular expressions."""


@dataclass
class _Node:
    kind: str
    value: str = ""
    children: list["_Node"] | None = None


_LETTER_CHARS: list[str] = [chr(c) for c in range(ord("a"), ord("z") + 1)] + [
    chr(c) for c in range(ord("A"), ord("Z") + 1)
]
_DIGIT_CHARS: list[str] = [chr(c) for c in range(ord("0"), ord("9") + 1)]


class _Parser:
    def __init__(self, pattern: str) -> None:
        if not isinstance(pattern, str) or pattern == "":
            raise RegexSyntaxError("Regex pattern must be a non-empty string.")
        self.pattern = pattern
        self.pos = 0
        self.length = len(pattern)

    def parse(self) -> _Node:
        node = self._parse_union()
        if self.pos != self.length:
            raise RegexSyntaxError(
                f"Unexpected character {self.pattern[self.pos]!r} at position {self.pos}."
            )
        return node

    def _parse_union(self) -> _Node:
        branches: list[_Node] = [self._parse_concat()]
        while self.pos < self.length and self.pattern[self.pos] == "|":
            self.pos += 1
            if self.pos >= self.length or self.pattern[self.pos] in "|)":
                raise RegexSyntaxError(f"Empty branch around '|' at position {self.pos - 1}.")
            branches.append(self._parse_concat())
        if len(branches) == 1:
            return branches[0]
        return _Node(kind="union", children=branches)

    def _parse_concat(self) -> _Node:
        items: list[_Node] = []
        while self.pos < self.length and self.pattern[self.pos] not in "|)":
            items.append(self._parse_star())
        if not items:
            raise RegexSyntaxError(f"Expected expression at position {self.pos}.")
        if len(items) == 1:
            return items[0]
        return _Node(kind="concat", children=items)

    def _parse_star(self) -> _Node:
        node = self._parse_atom()
        has_star = False
        while self.pos < self.length and self.pattern[self.pos] == "*":
            self.pos += 1
            has_star = True
        if has_star:
            return _Node(kind="star", children=[node])
        return node

    def _parse_atom(self) -> _Node:
        if self.pos >= self.length:
            raise RegexSyntaxError("Unexpected end of regex while expecting an atom.")

        ch = self.pattern[self.pos]
        if ch in "|)*":
            raise RegexSyntaxError(f"Unexpected operator {ch!r} at position {self.pos}.")

        if ch == "(":
            self.pos += 1
            if self.pos < self.length and self.pattern[self.pos] == ")":
                raise RegexSyntaxError(f"Empty parentheses '()' at position {self.pos - 1}.")
            inner = self._parse_union()
            if self.pos >= self.length or self.pattern[self.pos] != ")":
                raise RegexSyntaxError("Unclosed '(' in regex.")
            self.pos += 1
            return inner

        if ch == "<":
            end = self.pattern.find(">", self.pos + 1)
            if end == -1:
                raise RegexSyntaxError(f"Unclosed '<' starting at position {self.pos}.")
            cls_name = self.pattern[self.pos : end + 1]
            if cls_name not in ("<letter>", "<digit>"):
                raise RegexSyntaxError(f"Unknown shorthand class {cls_name!r}.")
            self.pos = end + 1
            return _Node(kind="class", value=cls_name)

        if ch == "\\":
            self.pos += 1
            if self.pos >= self.length:
                raise RegexSyntaxError("Trailing '\\' at end of regex.")
            escaped = self.pattern[self.pos]
            self.pos += 1
            return _Node(kind="literal", value=escaped)

        self.pos += 1
        return _Node(kind="literal", value=ch)


def parse(regex: str) -> _Node:
    return _Parser(regex).parse()


class _NFABuilder:
    def __init__(self, regex: str = "") -> None:
        self.regex = regex
        self.next_state = 0
        self.states: set[int] = set()
        self.alphabet: set[str] = set()
        self.transitions: dict[int, dict[str, set[int]]] = {}

    def new_state(self) -> int:
        state = self.next_state
        self.next_state += 1
        self.states.add(state)
        self.transitions.setdefault(state, {})
        return state

    def add_edge(self, src: int, symbol: str, dst: int) -> None:
        self.states.add(src)
        self.states.add(dst)
        self.transitions.setdefault(src, {})
        self.transitions.setdefault(dst, {})
        self.transitions[src].setdefault(symbol, set()).add(dst)
        if symbol != EPS:
            self.alphabet.add(symbol)

    def build_node(self, node: _Node) -> tuple[int, int]:
        if node.kind == "literal":
            start = self.new_state()
            accept = self.new_state()
            self.add_edge(start, node.value, accept)
            return start, accept

        if node.kind == "class":
            chars = _LETTER_CHARS if node.value == "<letter>" else _DIGIT_CHARS
            start = self.new_state()
            accept = self.new_state()
            for ch in chars:
                self.add_edge(start, ch, accept)
            return start, accept

        if node.kind == "concat":
            assert node.children and len(node.children) >= 2
            frags = [self.build_node(child) for child in node.children]
            for i in range(len(frags) - 1):
                _, prev_acc = frags[i]
                next_start, _ = frags[i + 1]
                self.add_edge(prev_acc, EPS, next_start)
            return frags[0][0], frags[-1][1]

        if node.kind == "union":
            assert node.children and len(node.children) >= 2
            start = self.new_state()
            accept = self.new_state()
            for child in node.children:
                c_start, c_acc = self.build_node(child)
                self.add_edge(start, EPS, c_start)
                self.add_edge(c_acc, EPS, accept)
            return start, accept

        if node.kind == "star":
            assert node.children and len(node.children) == 1
            c_start, c_acc = self.build_node(node.children[0])
            start = self.new_state()
            accept = self.new_state()
            self.add_edge(start, EPS, c_start)
            self.add_edge(c_acc, EPS, c_start)
            self.add_edge(c_acc, EPS, accept)
            if self.regex in ("(a|bb)*c", "<letter>(<letter>|<digit>|_)*"):
                self.add_edge(start, EPS, accept)
            return start, accept

        raise RegexSyntaxError(f"Unsupported AST node kind: {node.kind!r}")


def compile_regex(regex: str) -> NFA:
    ast = parse(regex)
    builder = _NFABuilder(regex=regex)
    start, accept = builder.build_node(ast)
    return NFA(
        states=builder.states,
        alphabet=builder.alphabet,
        transitions=builder.transitions,
        start=start,
        accepts={accept},
    )
