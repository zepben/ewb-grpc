#  Copyright 2026 Zeppelin Bend Pty Ltd
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""
An index over every proto file in the repository, and over `proto.lock`.
"""
from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Union

from zepben.codegen.proto.parser import Enum, Message, ProtoFile, parse_proto_file


@dataclass
class Definition:
    file: ProtoFile
    path: str
    """Path relative to the proto root (`proto/`), as used in import statements."""
    definition: Union[Message, Enum]

    @property
    def package(self) -> str:
        return self.file.package or ""

    @property
    def name(self) -> str:
        return self.definition.name

    @property
    def is_enum(self) -> bool:
        return isinstance(self.definition, Enum)


class ProtoIndex:

    def __init__(self, proto_root: Path):
        self.root = proto_root
        self.files: dict[str, ProtoFile] = {}
        self._definitions: dict[str, list[Definition]] = {}
        self.packages: set[str] = set()
        for path in sorted(proto_root.rglob("*.proto")):
            self._add(str(path.relative_to(proto_root)), parse_proto_file(path))

    def _add(self, relative: str, proto_file: ProtoFile):
        self.files[relative] = proto_file
        if proto_file.package:
            parts = proto_file.package.split(".")
            self.packages.update(".".join(parts[:i]) for i in range(1, len(parts) + 1))
        for definition in [*proto_file.messages, *proto_file.enums]:
            self._definitions.setdefault(definition.name, []).append(Definition(proto_file, relative, definition))

    def get(self, name: str) -> Optional[Definition]:
        """The top level message or enum with this name, preferring the cim packages when the name is reused."""
        candidates = self._definitions.get(name) or []
        if not candidates:
            return None
        cim = [c for c in candidates if c.path.startswith("zepben/protobuf/cim/")]
        return (cim or candidates)[0]

    def base_aliases(self) -> dict[str, str]:
        """The most common field name used to embed each message as the base of another."""
        counts: dict[str, Counter] = {}
        for proto_file in self.files.values():
            for message in proto_file.messages:
                if message.fields and message.fields[0].number == 1 and not message.fields[0].repeated:
                    first = message.fields[0]
                    base = first.type.split(".")[-1]
                    definition = self.get(base)
                    if definition is not None and not definition.is_enum:
                        counts.setdefault(base, Counter())[first.name] += 1
        return {base: sorted(c.items(), key=lambda kv: (-kv[1], kv[0]))[0][0] for base, c in counts.items()}


class ProtoLock:
    """The field numbers recorded by protolock for each top level message and enum."""

    def __init__(self, path: Path):
        self.numbers: dict[tuple[str, str], list[tuple[int, str]]] = {}
        """(path, name) -> [(number, type)], with reserved numbers given an empty type."""
        if not path.exists():
            return
        with open(path) as f:
            data = json.load(f)
        for definition in data.get("definitions", []):
            relative = "zepben/" + definition["protopath"].replace(":/:", "/")
            body = definition.get("def", {})
            for message in body.get("messages") or []:
                numbers = [(f.get("id", 0), f.get("type", "")) for f in message.get("fields") or []]
                numbers += [(r, "") for r in message.get("reserved_ids") or []]
                self.numbers[(relative, message["name"])] = numbers
            for enum in body.get("enums") or []:
                numbers = [(f.get("integer", 0), "") for f in enum.get("enum_fields") or []]
                numbers += [(r, "") for r in enum.get("reserved_ids") or []]
                self.numbers[(relative, enum["name"])] = numbers

    def max_number(self, relative: str, name: str, ignore_types: frozenset[str] = frozenset()) -> Optional[int]:
        numbers = self.numbers.get((relative, name))
        if numbers is None:
            return None
        return max((n for n, t in numbers if t not in ignore_types), default=0)
