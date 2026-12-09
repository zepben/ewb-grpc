#  Copyright 2026 Zeppelin Bend Pty Ltd
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""
Renders proto source in the style used by the hand written definitions in this repository.
"""
from __future__ import annotations

import datetime
import textwrap
from typing import Callable, Iterable, Optional

from zepben.codegen.proto.model import ExpectedMember, NULL_VALUE, TypeRef
from zepben.codegen.proto.naming import enum_prefix

INDENT = "    "
LINE_WIDTH = 150

LICENCE = """\
/*
 * Copyright {year} Zeppelin Bend Pty Ltd
 *
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
"""

TypeNamer = Callable[[TypeRef], str]
"""Renders a type reference as it should appear in a particular file."""


def doc_comment(text: str, indent: str = "") -> str:
    paragraphs = [p.strip() for p in text.splitlines() if p.strip()]
    if not paragraphs:
        return ""
    lines: list[str] = []
    width = max(LINE_WIDTH - len(indent) - 3, 40)
    for paragraph in paragraphs:
        if lines:
            lines.append("<p>")
        lines.extend(textwrap.wrap(paragraph, width=width, break_long_words=False, break_on_hyphens=False))
    body = "".join(f"{indent} * {line}".rstrip() + "\n" for line in lines)
    return f"{indent}/**\n{body}{indent} */\n"


def render_field(member: ExpectedMember, first_number: int, type_name: TypeNamer, indent: str = INDENT) -> tuple[str, int]:
    """Render a message field, returning the text (without a trailing newline) and how many field numbers it used."""
    assert member.type is not None
    doc = doc_comment(member.doc, indent)
    rendered_type = type_name(member.type)
    if member.nullable:
        inner = indent + INDENT
        text = (
            f"{doc}{indent}oneof {member.proto_name} {{\n"
            f"{inner}{NULL_VALUE} {member.proto_name}Null = {first_number};\n"
            f"{inner}{rendered_type} {member.proto_name}Set = {first_number + 1};\n"
            f"{indent}}}"
        )
        return text, 2
    repeated = "repeated " if member.repeated else ""
    return f"{doc}{indent}{repeated}{rendered_type} {member.proto_name} = {first_number};", 1


def render_enum_value(member: ExpectedMember, number: int, indent: str = INDENT) -> str:
    return f"{doc_comment(member.doc, indent)}{indent}{member.proto_name} = {number};"


def render_unknown_enum_value(enum_name: str, number: int = 0, indent: str = INDENT) -> str:
    return f"{doc_comment('Unknown.', indent)}{indent}{enum_prefix(enum_name)}UNKNOWN = {number};"


def render_file(package: str, imports: Iterable[str], body: str, year: Optional[int] = None) -> str:
    year = year or datetime.date.today().year
    import_lines = "".join(f'import "{i}";\n' for i in sorted(set(imports)))
    return (
        LICENCE.format(year=year)
        + "\n"
        + 'syntax = "proto3";\n'
        + "option java_multiple_files = true;\n"
        + f'option java_package = "com.{package}";\n'
        + f"package {package};\n"
        + "\n"
        + (import_lines + "\n" if import_lines else "")
        + body
    )


def render_message(name: str, doc: str, fields: list[str]) -> str:
    body = "\n\n".join(fields)
    inner = f"\n{body}\n\n" if body else "\n"
    return f"{doc_comment(doc)}message {name} {{\n{inner}}}\n"


def render_enum(name: str, doc: str, values: list[str]) -> str:
    return f"{doc_comment(doc)}enum {name} {{\n\n" + "\n\n".join(values) + "\n\n}\n"
