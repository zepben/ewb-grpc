#  Copyright 2026 Zeppelin Bend Pty Ltd
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""
A small parser for the subset of proto3 used in this repository.

It only reads what dobby needs to extend existing files: imports, messages, oneofs, fields, enums and their values,
along with the character offsets needed to patch new content into the original text without reformatting it.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


class ProtoParseError(Exception):
    pass


@dataclass
class Token:
    kind: str  # 'ident', 'number', 'string', 'symbol', 'comment'
    value: str
    start: int
    end: int


_TOKEN_PATTERN = re.compile(
    r"(?P<comment>/\*.*?\*/|//[^\n]*)"
    r"|(?P<string>\"(?:[^\"\\]|\\.)*\"|'(?:[^'\\]|\\.)*')"
    r"|(?P<number>-?\d+(?:\.\d+)?)"
    r"|(?P<ident>[A-Za-z_][A-Za-z0-9_.]*)"
    r"|(?P<symbol>[{}()\[\];=<>,])"
    r"|(?P<ws>\s+)",
    re.DOTALL,
)


def tokenise(text: str) -> list[Token]:
    tokens = []
    pos = 0
    while pos < len(text):
        match = _TOKEN_PATTERN.match(text, pos)
        if not match:
            raise ProtoParseError(f"Unexpected character {text[pos]!r} at offset {pos}")
        kind = match.lastgroup
        if kind is not None and kind != "ws":
            tokens.append(Token(kind, match.group(), match.start(), match.end()))
        pos = match.end()
    return tokens


@dataclass
class Field:
    name: str
    type: str
    number: int
    repeated: bool = False
    oneof: Optional[str] = None
    doc: Optional[str] = None
    # Offsets of the start of the field (excluding its doc comment) and just after its ';'.
    start: int = 0
    end: int = 0


@dataclass
class Oneof:
    name: str
    fields: list[Field] = field(default_factory=list)
    # Offset of the closing brace of the oneof.
    close: int = 0


@dataclass
class EnumValue:
    name: str
    number: int
    doc: Optional[str] = None
    start: int = 0
    end: int = 0


@dataclass
class Enum:
    name: str
    values: list[EnumValue] = field(default_factory=list)
    reserved_numbers: set[int] = field(default_factory=set)
    reserved_names: set[str] = field(default_factory=set)
    open: int = 0
    close: int = 0

    @property
    def max_number(self) -> int:
        return max([v.number for v in self.values] + list(self.reserved_numbers), default=-1)


@dataclass
class Message:
    name: str
    fields: list[Field] = field(default_factory=list)
    oneofs: list[Oneof] = field(default_factory=list)
    messages: list[Message] = field(default_factory=list)
    enums: list[Enum] = field(default_factory=list)
    reserved_numbers: set[int] = field(default_factory=set)
    reserved_names: set[str] = field(default_factory=set)
    open: int = 0
    close: int = 0

    @property
    def all_fields(self) -> list[Field]:
        return self.fields + [f for o in self.oneofs for f in o.fields]

    @property
    def max_number(self) -> int:
        return max([f.number for f in self.all_fields] + list(self.reserved_numbers), default=0)

    def field(self, name: str) -> Optional[Field]:
        return next((f for f in self.all_fields if f.name == name), None)

    def oneof(self, name: str) -> Optional[Oneof]:
        return next((o for o in self.oneofs if o.name == name), None)


@dataclass
class ProtoFile:
    path: Optional[Path]
    text: str
    package: Optional[str] = None
    imports: list[str] = field(default_factory=list)
    messages: list[Message] = field(default_factory=list)
    enums: list[Enum] = field(default_factory=list)
    # Offset just after the last import statement, or the package statement when there are no imports.
    imports_end: int = 0

    def message(self, name: str) -> Optional[Message]:
        return next((m for m in self.messages if m.name == name), None)

    def enum(self, name: str) -> Optional[Enum]:
        return next((e for e in self.enums if e.name == name), None)


class _Parser:

    def __init__(self, text: str, path: Optional[Path]):
        self.text = text
        self.path = path
        self.tokens = tokenise(text)
        self.pos = 0

    # Token helpers

    def _skip_comments(self) -> Optional[str]:
        doc = None
        while self.pos < len(self.tokens) and self.tokens[self.pos].kind == "comment":
            value = self.tokens[self.pos].value
            if value.startswith("/**"):
                doc = value
            self.pos += 1
        return doc

    def peek(self) -> Optional[Token]:
        self._skip_comments()
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def next(self) -> Token:
        token = self.peek()
        if token is None:
            raise self.error("Unexpected end of file")
        self.pos += 1
        return token

    def expect(self, value: str) -> Token:
        token = self.next()
        if token.value != value:
            raise self.error(f"Expected {value!r} but found {token.value!r}", token)
        return token

    def error(self, message: str, token: Optional[Token] = None) -> ProtoParseError:
        where = ""
        if token is not None:
            line = self.text.count("\n", 0, token.start) + 1
            where = f" (line {line})"
        return ProtoParseError(f"{self.path or '<text>'}{where}: {message}")

    def skip_statement(self):
        """Skip to and including the next ';', or over a balanced '{...}' block, whichever ends the statement."""
        depth = 0
        while True:
            token = self.next()
            if token.value == "{":
                depth += 1
            elif token.value == "}":
                depth -= 1
                if depth == 0:
                    return
            elif token.value == ";" and depth == 0:
                return

    def skip_options(self):
        """Skip a `[...]` field option list if present."""
        token = self.peek()
        if token is not None and token.value == "[":
            depth = 0
            while True:
                token = self.next()
                if token.value == "[":
                    depth += 1
                elif token.value == "]":
                    depth -= 1
                    if depth == 0:
                        return

    # Grammar

    def parse(self) -> ProtoFile:
        result = ProtoFile(self.path, self.text)
        while (token := self.peek()) is not None:
            if token.value == "import":
                self.next()
                modifier = self.peek()
                if modifier is not None and modifier.value in ("public", "weak"):
                    self.next()
                result.imports.append(self.next().value[1:-1])
                result.imports_end = self.expect(";").end
            elif token.value == "package":
                self.next()
                result.package = self.next().value
                end = self.expect(";").end
                result.imports_end = max(result.imports_end, end)
            elif token.value == "message":
                result.messages.append(self.parse_message())
            elif token.value == "enum":
                result.enums.append(self.parse_enum())
            else:
                self.skip_statement()
        return result

    def parse_message(self) -> Message:
        self.expect("message")
        message = Message(self.next().value)
        message.open = self.expect("{").start
        while True:
            doc = self._skip_comments()
            token = self.peek()
            if token is None:
                raise self.error(f"Unterminated message {message.name}")
            if token.value == "}":
                message.close = self.next().start
                return message
            if token.value == "message":
                message.messages.append(self.parse_message())
            elif token.value == "enum":
                message.enums.append(self.parse_enum())
            elif token.value == "oneof":
                message.oneofs.append(self.parse_oneof())
            elif token.value == "reserved":
                self.parse_reserved(message.reserved_numbers, message.reserved_names)
            elif token.value in ("option", "extensions", "extend"):
                self.skip_statement()
            elif token.value == ";":
                self.next()
            else:
                message.fields.append(self.parse_field(doc))

    def parse_field(self, doc: Optional[str], oneof: Optional[str] = None) -> Field:
        repeated = False
        token = self.next()
        start = token.start
        if token.value in ("repeated", "optional", "required"):
            repeated = token.value == "repeated"
            token = self.next()
        type_name = token.value
        if type_name == "map":
            # map<K, V>
            parts = []
            self.expect("<")
            while (token := self.next()).value != ">":
                parts.append(token.value)
            type_name = f"map<{''.join(parts)}>"
        name = self.next().value
        self.expect("=")
        number_token = self.next()
        if number_token.kind != "number":
            raise self.error(f"Expected field number for {name}", number_token)
        self.skip_options()
        end = self.expect(";").end
        return Field(name, type_name, int(number_token.value), repeated, oneof, doc, start, end)

    def parse_oneof(self) -> Oneof:
        self.expect("oneof")
        oneof = Oneof(self.next().value)
        self.expect("{")
        while True:
            doc = self._skip_comments()
            token = self.peek()
            if token is None:
                raise self.error(f"Unterminated oneof {oneof.name}")
            if token.value == "}":
                oneof.close = self.next().start
                return oneof
            if token.value == "option":
                self.skip_statement()
                continue
            oneof.fields.append(self.parse_field(doc, oneof.name))

    def parse_enum(self) -> Enum:
        self.expect("enum")
        enum = Enum(self.next().value)
        enum.open = self.expect("{").start
        while True:
            doc = self._skip_comments()
            token = self.peek()
            if token is None:
                raise self.error(f"Unterminated enum {enum.name}")
            if token.value == "}":
                enum.close = self.next().start
                return enum
            if token.value == "option":
                self.skip_statement()
            elif token.value == "reserved":
                self.parse_reserved(enum.reserved_numbers, enum.reserved_names)
            elif token.value == ";":
                self.next()
            else:
                name_token = self.next()
                self.expect("=")
                number = int(self.next().value)
                self.skip_options()
                end = self.expect(";").end
                enum.values.append(EnumValue(name_token.value, number, doc, name_token.start, end))

    def parse_reserved(self, numbers: set[int], names: set[str]):
        self.expect("reserved")
        while True:
            token = self.next()
            if token.value == ";":
                return
            if token.value == ",":
                continue
            if token.kind == "string":
                names.add(token.value[1:-1])
            elif token.kind == "number":
                start = int(token.value)
                following = self.peek()
                if following is not None and following.value == "to":
                    self.next()
                    end_token = self.next()
                    # 'max' reservations only matter for the upper bound, so cap them at the start value.
                    end = start if end_token.value == "max" else int(end_token.value)
                    numbers.update(range(start, end + 1))
                else:
                    numbers.add(start)


def parse_proto(text: str, path: Optional[Path] = None) -> ProtoFile:
    return _Parser(text, path).parse()


def parse_proto_file(path: Path) -> ProtoFile:
    return parse_proto(path.read_text(), path)
