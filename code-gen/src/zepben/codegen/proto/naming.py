#  Copyright 2026 Zeppelin Bend Pty Ltd
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""
Naming conventions used by the proto definitions in this repository.
"""
import re
from typing import Iterable

PROTO_ROOT_PACKAGE = "zepben.protobuf"
CIM_PACKAGE = f"{PROTO_ROOT_PACKAGE}.cim"

_WORD_BOUNDARY = re.compile(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])")
_ES_PLURALS = ("ches", "shes", "sses", "xes", "zes")


def words(name: str) -> list[str]:
    """Split a camel or pascal case name into words, keeping acronyms together: `SVCControlMode` -> SVC, Control, Mode."""
    return [w for w in _WORD_BOUNDARY.split(name) if w]


def upper_snake(name: str) -> str:
    return "_".join(w.upper() for w in words(name))


def lower_first(name: str) -> str:
    return name[:1].lower() + name[1:]


def singular(name: str) -> str:
    if name.endswith("ies"):
        return name[:-3] + "y"
    if name.endswith(_ES_PLURALS):
        return name[:-2]
    if name.endswith("s") and not name.endswith("ss"):
        return name[:-1]
    return name


def mrid_field_name(association_name: str, is_list: bool) -> str:
    """The field holding the mRID(s) of an associated IdentifiedObject, e.g. `phases` -> `phaseMRIDs`."""
    base = singular(association_name)
    return f"{base}MRIDs" if is_list else f"{base}MRID"


def enum_prefix(enum_name: str) -> str:
    return upper_snake(enum_name) + "_"


def enum_value_name(enum_name: str, value: str) -> str:
    return enum_prefix(enum_name) + upper_snake(value)


def enum_value_candidates(enum_name: str, value: str) -> list[str]:
    """Names an existing enum value may be written as, newest convention first."""
    prefix = enum_prefix(enum_name)
    return list(dict.fromkeys([prefix + upper_snake(value), prefix + value.upper(), value]))


def derive_alias(base_class: str, taken: Iterable[str] = ()) -> str:
    """
    A short name for the field embedding the base class, for when no existing message embeds the same base class.
    Multi-word names use their initials (`RegulatingCondEq` -> `rce`), single words are lowercased.
    """
    parts = words(base_class)
    alias = "".join(p[0] for p in parts).lower() if len(parts) > 1 else base_class.lower()
    return alias if alias not in set(taken) else lower_first(base_class)


def spec_package_to_proto(package: tuple[str, ...]) -> str:
    return ".".join([CIM_PACKAGE] + [p.lower() for p in package])


def relative_type_name(target_package: str, type_name: str, from_package: str, known_packages: set[str]) -> str:
    """
    The shortest name for `target_package.type_name` that protoc will resolve to the same type when used from
    `from_package`.

    protoc resolves a dotted name by searching for its first component from the innermost scope outwards, and stops at
    the first scope where it is found, so a relative name is only safe when no closer scope contains a package with the
    same first component.
    """
    if target_package == from_package:
        return type_name

    target_parts = target_package.split(".")
    from_parts = from_package.split(".")
    common = 0
    while common < min(len(target_parts), len(from_parts)) and target_parts[common] == from_parts[common]:
        common += 1

    # Try the shortest name first, qualifying it further each time a closer scope would capture its first component.
    for start in range(common, -1, -1):
        relative = target_parts[start:] + [type_name]
        first = relative[0]
        if not any(".".join(from_parts[:depth] + [first]) in known_packages
                   for depth in range(len(from_parts), start, -1)):
            return ".".join(relative)
    return ".".join(target_parts + [type_name])
