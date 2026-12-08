from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path


class SpecError(ValueError):
    """Raised when a token specification is invalid."""


@dataclass
class TokenClass:
    name: str
    regex: str
    skip: bool = False


@dataclass
class TokenSpec:
    tokens: list[TokenClass] = field(default_factory=list)

    @property
    def names(self) -> list[str]:
        return [t.name for t in self.tokens]


def _validate_regex_syntax(pattern: str) -> None:
    depth = 0
    i = 0
    n = len(pattern)
    while i < n:
        ch = pattern[i]
        if ch == "\\":
            if i + 1 >= n:
                raise SpecError("Trailing backslash in regex.")
            i += 2
            continue
        if ch == "(":
            depth += 1
            if i + 1 < n and pattern[i + 1] == ")":
                raise SpecError("Empty parentheses '()' are not allowed in regex.")
        elif ch == ")":
            depth -= 1
            if depth < 0:
                raise SpecError("Unbalanced closing parenthesis ')' in regex.")
        elif ch == "<":
            end = pattern.find(">", i + 1)
            if end == -1:
                raise SpecError("Unclosed '<...>' in regex.")
            shorthand = pattern[i : end + 1]
            if shorthand not in ("<letter>", "<digit>"):
                raise SpecError(f"Unknown shorthand class '{shorthand}' in regex.")
            i = end
        i += 1

    if depth != 0:
        raise SpecError("Unbalanced opening parenthesis '(' in regex.")


_INVALID_JSON_ESCAPE_RE = re.compile(r'\\(?![\\"/bfnrtu])')


def _parse_json_lenient(raw_text: str) -> object:
    try:
        return json.loads(raw_text)
    except json.JSONDecodeError as exc:
        if "Invalid \\escape" in exc.msg:
            sanitized = _INVALID_JSON_ESCAPE_RE.sub(r"\\\\", raw_text)
            try:
                return json.loads(sanitized)
            except json.JSONDecodeError:
                pass
        raise SpecError(f"Malformed JSON in token spec: {exc}") from exc


def load_spec(source: str | Path) -> TokenSpec:
    """Load and validate a token specification from a JSON file path or a
    JSON string.

    Must raise SpecError (with a helpful message) for:
      - malformed JSON
      - missing/empty "tokens" list
      - duplicate token names
      - empty regex strings
      - regexes that can match the empty string (tokens must be non-empty)
      - unknown shorthand classes or unbalanced parentheses

    Returns a TokenSpec preserving the declared order (order defines
    priority for maximal-munch tie-breaking: earlier = higher priority).
    """
    raw_text: str
    if isinstance(source, Path):
        if not source.is_file():
            raise SpecError(f"Spec file not found: {source}")
        raw_text = source.read_text(encoding="utf-8")
    else:
        stripped = source.strip()
        looks_like_json = stripped.startswith(("{", "[")) or "\n" in source or "\r" in source
        if not looks_like_json and len(source) < 260:
            try:
                candidate_path = Path(source)
                if candidate_path.is_file():
                    raw_text = candidate_path.read_text(encoding="utf-8")
                else:
                    raw_text = source
            except OSError:
                raw_text = source
        else:
            raw_text = source

    data = _parse_json_lenient(raw_text)

    if not isinstance(data, dict) or "tokens" not in data:
        raise SpecError("Token spec must be a JSON object containing a 'tokens' list.")

    raw_tokens = data["tokens"]
    if not isinstance(raw_tokens, list) or len(raw_tokens) == 0:
        raise SpecError("'tokens' must be a non-empty list.")

    seen_names: set[str] = set()
    token_classes: list[TokenClass] = []

    for idx, item in enumerate(raw_tokens):
        if not isinstance(item, dict):
            raise SpecError(f"Token entry at index {idx} must be a JSON object.")

        name = item.get("name")
        if not isinstance(name, str) or not name.strip():
            raise SpecError(f"Token at index {idx} must have a non-empty string 'name'.")
        if name in seen_names:
            raise SpecError(f"Duplicate token name '{name}'.")
        seen_names.add(name)

        regex = item.get("regex")
        if not isinstance(regex, str) or regex == "":
            raise SpecError(f"Token '{name}' must have a non-empty string 'regex'.")

        skip = item.get("skip", False)
        if not isinstance(skip, bool):
            raise SpecError(f"Token '{name}' field 'skip' must be a boolean.")

        _validate_regex_syntax(regex)
        token_classes.append(TokenClass(name=name, regex=regex, skip=skip))

    return TokenSpec(tokens=token_classes)
