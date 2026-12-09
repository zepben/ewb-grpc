#  Copyright 2026 Zeppelin Bend Pty Ltd
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""
Loads the yaml model specification (`spec/ewb`) into plain objects, independent of any generator.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path
from typing import Optional

import yaml

from zepben.codegen.generators import InvalidYamlError

BUILTIN_TYPES = {"String", "Boolean", "Integer", "Long", "Float", "Double", "DateTime"}
LIST_TYPE_SUFFIX = " list"
ENUM = "enum"


def _clean_description(description: Optional[str]) -> str:
    return (description or "").replace("\\[", "[").replace("\\]", "]").strip()


@dataclass
class SpecAttribute:
    name: str
    type: str
    nullable: Optional[bool] = None
    description: str = ""

    @property
    def is_list(self) -> bool:
        return self.type.endswith(LIST_TYPE_SUFFIX)

    @property
    def element_type(self) -> str:
        return self.type.removesuffix(LIST_TYPE_SUFFIX)

    @property
    def is_builtin(self) -> bool:
        return self.element_type in BUILTIN_TYPES


@dataclass
class SpecAssociation:
    source: str
    target: str
    target_cardinality: str
    target_name: Optional[str] = None
    target_description: str = ""
    source_cardinality: Optional[str] = None
    source_name: Optional[str] = None
    source_description: str = ""

    @property
    def is_list(self) -> bool:
        return self.target_cardinality.endswith("*")


@dataclass
class SpecClass:
    name: str
    path: Path
    """Path of the yaml file relative to the spec root, e.g. `IEC61970/Base/Wires/AcLineSegment.yaml`."""
    description: str = ""
    is_enum: bool = False
    ancestors: list[str] = field(default_factory=list)
    attributes: list[SpecAttribute] = field(default_factory=list)
    associations: list[SpecAssociation] = field(default_factory=list)

    @property
    def package(self) -> tuple[str, ...]:
        return self.path.parent.parts

    @property
    def base_class(self) -> Optional[str]:
        return self.ancestors[0] if self.ancestors else None

    @property
    def is_zbex(self) -> bool:
        return self.description.startswith("[ZBEX]")


class Spec:
    """Every class in a spec tree, indexed by name."""

    def __init__(self, root: Path):
        self.root = root
        self.classes: dict[str, SpecClass] = {}
        for path in sorted(root.rglob("*.yaml")):
            if path.name.startswith("__"):
                continue
            spec_class = load_spec_class(path, root)
            if (existing := self.classes.get(spec_class.name)) is not None:
                raise InvalidYamlError(f"Duplicate class {spec_class.name}: {existing.path} and {spec_class.path}")
            self.classes[spec_class.name] = spec_class

    def __getitem__(self, name: str) -> SpecClass:
        return self.classes[name]

    def get(self, name: str) -> Optional[SpecClass]:
        return self.classes.get(name)

    def __iter__(self):
        return iter(self.classes.values())

    @cached_property
    def _lowered(self) -> dict[str, SpecClass]:
        return {name.lower(): c for name, c in self.classes.items()}

    def get_ignore_case(self, name: str) -> Optional[SpecClass]:
        return self._lowered.get(name.lower())

    def ancestry(self, name: str) -> list[SpecClass]:
        """The class followed by its ancestors, nearest first."""
        result = []
        current = self.get(name)
        while current is not None:
            result.append(current)
            current = self.get(current.base_class) if current.base_class else None
        return result

    def is_subclass_of(self, name: str, ancestor: str) -> bool:
        return any(c.name == ancestor for c in self.ancestry(name))

    def descendants(self, name: str) -> list[SpecClass]:
        return [c for c in self if c.name != name and self.is_subclass_of(c.name, name)]

    def is_concrete(self, name: str) -> bool:
        """A class with no subclasses in the spec."""
        return not any(c.base_class == name for c in self)


def load_spec_class(path: Path, root: Path) -> SpecClass:
    with open(path) as f:
        data = yaml.safe_load(f) or {}

    relative = path.relative_to(root)
    try:
        attributes = [
            SpecAttribute(
                name=a["name"],
                type=a.get("type", ENUM),
                nullable=a.get("nullable"),
                description=_clean_description(a.get("description")),
            )
            for a in data.get("attributes") or []
        ]
        associations = [
            SpecAssociation(
                source=a["source"],
                target=a["target"],
                target_cardinality=str(a["targetCardinality"]),
                target_name=a.get("targetName"),
                target_description=_clean_description(a.get("targetDescription")),
                source_cardinality=str(a["sourceCardinality"]) if "sourceCardinality" in a else None,
                source_name=a.get("sourceName"),
                source_description=_clean_description(a.get("sourceDescription")),
            )
            for a in data.get("associations") or []
        ]
        return SpecClass(
            name=data["name"],
            path=relative,
            description=_clean_description(data.get("description")),
            is_enum=data.get("type") == ENUM,
            ancestors=list(data.get("ancestors") or []),
            attributes=attributes,
            associations=associations,
        )
    except (KeyError, TypeError) as e:
        raise InvalidYamlError(f"Spec file {path} could not be parsed: {e!r}") from e
