#  Copyright 2026 Zeppelin Bend Pty Ltd
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""
The hand maintained mapping between the spec and the proto definitions (`proto-mapping.yaml`), and the generated
baseline of accepted differences between them (`proto-baseline.yaml`).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import yaml

BASE_MEMBER = "<base>"
"""The member name used in the mapping and baseline for the field embedding the base class."""


@dataclass
class Aggregate:
    """A message with a oneof that has an entry for every class of a kind, e.g. `NetworkIdentifiable`."""
    file: str
    """Path relative to `proto/zepben/protobuf`."""
    message: str
    oneof: str
    roots: list[str] = field(default_factory=lambda: ["IdentifiedObject"])
    """Concrete descendants of these classes are members."""
    packages: list[str] = field(default_factory=list)
    """Spec packages (relative to the spec root) the members are taken from. Packages listed by one aggregate are
    excluded from the default aggregate."""
    classes: list[str] = field(default_factory=list)
    """Classes that are members regardless of their package."""
    default: bool = False
    """Takes members from every package not listed by another aggregate."""


@dataclass
class Mapping:
    class_names: dict[str, str] = field(default_factory=dict)
    """Spec class name -> proto message/enum name, where they differ."""
    members: dict[str, dict[str, str]] = field(default_factory=dict)
    """Spec class -> spec member name -> proto field, oneof or enum value name, where it isn't the conventional name."""
    aggregates: list[Aggregate] = field(default_factory=list)

    def proto_class_name(self, spec_name: str) -> str:
        return self.class_names.get(spec_name, spec_name)

    def member_name(self, spec_class: str, member: str) -> Optional[str]:
        return self.members.get(spec_class, {}).get(member)

    @classmethod
    def load(cls, path: Path) -> Mapping:
        data = _load_yaml(path)
        return cls(
            class_names=dict(data.get("classNames") or {}),
            members={k: dict(v or {}) for k, v in (data.get("members") or {}).items()},
            aggregates=[
                Aggregate(
                    file=a["file"],
                    message=a["message"],
                    oneof=a["oneof"],
                    roots=list(a.get("roots") or ["IdentifiedObject"]),
                    packages=list(a.get("packages") or []),
                    classes=list(a.get("classes") or []),
                    default=bool(a.get("default", False)),
                )
                for a in data.get("aggregates") or []
            ],
        )


@dataclass
class Baseline:
    """
    Differences between the spec and the protos that have been accepted. `check` fails on any difference that isn't
    listed here, and on any listed difference that no longer exists.
    """
    not_generated: set[str] = field(default_factory=set)
    """Spec classes that intentionally have no proto definition."""
    not_serialised: dict[str, set[str]] = field(default_factory=dict)
    """Spec class -> spec members that intentionally have no proto field. `sync` won't add these."""
    proto_only: dict[str, set[str]] = field(default_factory=dict)
    """Spec class -> proto fields or enum values with no spec member."""
    type_mismatches: dict[str, dict[str, str]] = field(default_factory=dict)
    """Spec class -> spec member -> description of how the proto field differs from the spec."""
    aggregate_extras: dict[str, set[str]] = field(default_factory=dict)
    """Aggregate message -> entries in its oneof that aren't expected members."""
    proto_only_classes: set[str] = field(default_factory=set)
    """CIM messages and enums with no spec class."""

    def is_not_serialised(self, spec_class: str, member: str) -> bool:
        return member in self.not_serialised.get(spec_class, set())

    @classmethod
    def load(cls, path: Path) -> Baseline:
        if not path.exists():
            return cls()
        data = _load_yaml(path)
        return cls(
            not_generated=set(data.get("notGenerated") or []),
            not_serialised={k: set(v or []) for k, v in (data.get("notSerialised") or {}).items()},
            proto_only={k: set(v or []) for k, v in (data.get("protoOnly") or {}).items()},
            type_mismatches={k: dict(v or {}) for k, v in (data.get("typeMismatches") or {}).items()},
            aggregate_extras={k: set(v or []) for k, v in (data.get("aggregateExtras") or {}).items()},
            proto_only_classes=set(data.get("protoOnlyClasses") or []),
        )

    def dump(self, path: Path):
        def sorted_sets(d: dict[str, set[str]]):
            return {k: sorted(v) for k, v in sorted(d.items()) if v}

        data = {
            "notGenerated": sorted(self.not_generated),
            "notSerialised": sorted_sets(self.not_serialised),
            "protoOnly": sorted_sets(self.proto_only),
            "typeMismatches": {k: dict(sorted(v.items())) for k, v in sorted(self.type_mismatches.items()) if v},
            "aggregateExtras": sorted_sets(self.aggregate_extras),
            "protoOnlyClasses": sorted(self.proto_only_classes),
        }
        with open(path, "w") as f:
            f.write(BASELINE_HEADER)
            yaml.safe_dump(data, f, sort_keys=False, width=120)


BASELINE_HEADER = """\
# Generated by `dobby proto check --write-baseline`. Review changes to this file like code.
#
# Accepted differences between spec/ewb and proto/. `dobby proto check` fails on any difference not listed here, and on
# any entry that no longer applies.
#
# notGenerated:    spec classes that intentionally have no proto definition.
# notSerialised:   spec members that intentionally have no proto field. `dobby proto sync` won't add these.
# protoOnly:       proto fields and enum values with no spec member.
# typeMismatches:  spec members whose proto field differs from what the spec describes (spec -> proto).
# aggregateExtras: aggregate oneof entries that aren't expected from the spec.
# protoOnlyClasses: CIM messages and enums with no spec class.
"""


def _load_yaml(path: Path) -> dict:
    with open(path) as f:
        return yaml.safe_load(f) or {}
