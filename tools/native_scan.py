"""Find symbolic call sites in legacy Lua/Luau text without evaluating any code."""

import re
from collections import deque
from collections.abc import Iterator
from itertools import islice

MAX_SOURCE_BYTES = 1 << 20
MAX_CALLS = 8192
MAX_SYMBOL_LENGTH = 96

_LONG_OPEN = re.compile(r"\[(=*)\[")
_TOKEN = re.compile(r"\s+|\w+|::|\.{2,3}|.", re.DOTALL)
_SYMBOL = re.compile(r"[A-Z_][A-Z_0-9]*")
_HASH = re.compile(r"(?:^|_)(?:0X[A-F0-9_]+|[A-F0-9]{8,})(?:_|$)")
_UNCLOSED = "unterminated literal or long comment"


def _symbol(word: str) -> bool:
    # Only bounded ASCII names with at least one letter can reach the report.
    return (len(word) <= MAX_SYMBOL_LENGTH and _SYMBOL.fullmatch(word) is not None
            and word.isupper() and _HASH.search(word) is None)


def _quoted_end(source: str, i: int) -> int:
    quote = source[i]
    i += 1
    while i < len(source):
        if source[i] == quote:
            return i + 1
        if source[i] == "\n":
            raise ValueError(_UNCLOSED)
        if source[i] == "\\":
            i += 1
            if source.startswith("z", i):
                i += 1
                while i < len(source) and source[i] in " \t\n\v\f":
                    i += 1
                continue
        i += 1
    raise ValueError(_UNCLOSED)


def _tokens(source: str) -> Iterator[tuple[str, int]]:
    """Skip comments, and replace each literal with a single token boundary."""
    i, line = 0, 1
    if source.startswith("#!"):
        i = source.find("\n")
        if i < 0:
            return
    # Backtick strings can contain nested backticks inside interpolation braces.
    # Treat even the expressions as opaque. An iterative stack avoids recursion.
    template = False
    braces = []
    while i < len(source):
        start = i
        char = source[i]
        if template:
            if char == "\\":
                i += 2
            else:
                if char == "`":
                    template = False
                elif char == "{":
                    braces.append(1)
                    template = False
                i += 1
        elif char == "`":
            if not braces:
                yield "", line
            template = True
            i += 1
        elif char in "'\"":
            if not braces:
                yield "", line
            i = _quoted_end(source, i)
        elif source.startswith("--", i) or char == "[":
            comment = char == "-"
            opening = _LONG_OPEN.match(source, i + 2 if comment else i)
            if opening:
                if not comment and not braces:
                    yield "", line
                closer = "]" + opening[1] + "]"
                end = source.find(closer, opening.end())
                if end < 0:
                    raise ValueError(_UNCLOSED)
                i = end + len(closer)
            elif comment:
                end = source.find("\n", i + 2)
                i = len(source) if end < 0 else end
            else:
                if not braces:
                    yield "[", line
                i += 1
        else:
            match = _TOKEN.match(source, i)
            token, i = match[0], match.end()
            if braces:
                if token == "{":
                    braces[-1] += 1
                elif token == "}":
                    braces[-1] -= 1
                    if not braces[-1]:
                        braces.pop()
                        template = True
            elif not token.isspace():
                yield token, line
        line += source.count("\n", start, i)
    if template or braces:
        raise ValueError(_UNCLOSED)


def _normalize(source: str) -> str:
    if type(source) is not str:
        raise ValueError("invalid source text")
    if len(source) > MAX_SOURCE_BYTES:
        raise ValueError("source too large")
    try:
        size = len(source.encode("utf-8"))
    except UnicodeEncodeError:
        raise ValueError("invalid source text") from None
    if size > MAX_SOURCE_BYTES:
        raise ValueError("source too large")
    if "\x00" in source:
        raise ValueError("invalid source text")

    return re.sub(r"\r\n|\n\r|\r", "\n", source)


def scan_source(source: str) -> list[dict]:
    """Report call candidates in order, using the function name's one-based line.

    Recognizes parenthesized calls and the final qualifier of a dotted or
    colon-separated name. No alias resolution, argument collection or file I/O.
    Names longer than 96 characters and hash-like identifiers are ignored.
    Oversized input, excessive call counts and unfinished literals fail the scan.
    """
    source = _normalize(source)
    calls = []
    word, qualifier, line = "", None, 0
    declaration = False
    for token, number in _tokens(source):
        if token in (".", ":", "::"):
            qualifier, word = word, ""
        elif token.isidentifier():
            if word or qualifier is None:
                declaration = word == "function"
                qualifier = None
            word, line = token, number
        else:
            if token == "(" and not declaration and qualifier != "" and _symbol(word):
                namespace = None
                if qualifier and _symbol(qualifier) and qualifier not in ("NATIVE", "NATIVES"):
                    namespace = qualifier
                if len(calls) >= MAX_CALLS:
                    raise ValueError("too many symbolic calls")
                calls.append({"line": line, "name": word, "namespace": namespace})
            word, qualifier, declaration = "", None, False
    return calls


_ROOTS = {"game": ".", "m": ".", "ui": ".", "vector": ".", "veh": ":", "ped": ":"}
_PARSED_PED = "game.player.ped()"
_TOGGLE_MEMBERS = {"onEnable", "onDisable", "isOn", "set"}


def _window(source):
    """Keep enough tokens for direct bindings and a single literal argument."""
    stream = _tokens(_normalize(source))
    before = deque(maxlen=6)
    window = deque(islice(stream, 5))
    while window:
        token, line = window.popleft()
        yield token, line, before, window
        before.append(token)
        following = next(stream, None)
        if following is not None:
            window.append(following)


def _variant(name, upcoming):
    args = [word for word, _ in upcoming]
    if name == "m.toggle" and args[:2] in (["nil", ","], ["nil", ")"]):
        return "unbound-toggle"
    if ((name == "ped:setInvincible" and args[:2] == ["false", ")"])
            or (name == "ped:setCanRagdoll" and args[:2] == ["true", ")"])
            or (name == "game.world.setTimeScale" and
                (args[:2] == ["1", ")"] or args == ["1", ".", "0", ")"]))):
        return "release"
    return None


def scan_framework(source: str, known: set[str], *, review=None) -> tuple[list[dict], list[int]]:
    """Find explicit framework spellings. Unknown sites expose only line numbers.

    Names are case-sensitive. The last identifier sets the line. A method on
    game.player.ped() is a separate site after that exact empty argument list.
    Aliases, value types and shadowed bindings are outside this lexical scan.
    """
    matches, unknown = [], []
    path = []
    previous, name_line = "", 0
    ped_open = False
    type_depth = 0
    toggles = {}
    for token, line, before, upcoming in _window(source):
        if review is not None and not type_depth:
            if token in toggles and previous not in (".", ":", "::"):
                if previous in ("local", "function", "for") or (
                        upcoming and upcoming[0][0] == "=" and
                        (len(upcoming) == 1 or upcoming[1][0] != "=")):
                    del toggles[token]
            if path == ["game", ".", "Control", "."] and token.isidentifier():
                review.append(dict(kind="control", line=line))
            if (token == "(" and previous in _TOGGLE_MEMBERS and len(before) >= 3
                    and before[-2] == "." and before[-3] in toggles
                    and (len(before) == 3 or before[-4] not in (".", ":", "::", "function"))):
                review.append(dict(kind="toggle." + previous, line=name_line,
                                   bindingLine=toggles[before[-3]]))
            if len(review) > MAX_CALLS:
                raise ValueError("too many framework review sites")
        # Luau type queries can contain calls that are never executed.
        if type_depth:
            type_depth += (token == "(") - (token == ")")
        elif token == "(":
            ped_open = False
            if previous == "typeof":
                type_depth = 1
            elif len(path) >= 3 and len(path) % 2:
                if len(matches) + len(unknown) >= MAX_CALLS:
                    raise ValueError("too many symbolic calls")
                name = "".join(path)
                if name in known:
                    site = {"line": name_line, "name": name}
                    if review is not None:
                        variant = _variant(name, upcoming)
                        if variant:
                            site["variant"] = variant
                        if (name == "m.toggle" and len(before) == 6 and before[0] == "local"
                                and before[1].isidentifier() and before[2] == "="):
                            toggles[before[1]] = name_line
                    matches.append(site)
                else:
                    unknown.append(name_line)
                ped_open = name == "game.player.ped"
            path.clear()
        elif token == ")" and previous == "(" and ped_open:
            path = [_PARSED_PED]
            ped_open = False
        elif token in (".", ":") and len(path) % 2:
            # The first separator is fixed by the root. Later identifiers
            # remain part of that path, even if they look like another root.
            if len(path) == 1:
                required = ":" if path[0] == _PARSED_PED else _ROOTS[path[0]]
                if token != required:
                    path.clear()
            elif path[0] == _PARSED_PED:
                path.clear()
            if path:
                path.append(token)
        elif token.isidentifier():
            if path and len(path) % 2 == 0:
                path.append(token)
            elif token in _ROOTS and previous not in (".", ":", "::", "function", "local", "type"):
                path = [token]
            else:
                path.clear()
            name_line = line
        else:
            path.clear()
        previous = token
    return matches, unknown
