#  Copyright 2026 Zeppelin Bend Pty Ltd
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at https://mozilla.org/MPL/2.0/.
import pytest

from zepben.codegen.proto.naming import derive_alias, enum_value_name, mrid_field_name, relative_type_name, \
    singular, upper_snake


@pytest.mark.parametrize("plural, expected", [
    ("phases", "phase"),
    ("switches", "switch"),
    ("boxes", "box"),
    ("equipments", "equipment"),
    ("curveDatas", "curveData"),
    ("properties", "property"),
    ("clamp", "clamp"),
    ("address", "address"),
])
def test_singular(plural, expected):
    assert singular(plural) == expected


def test_mrid_field_name():
    assert mrid_field_name("phases", True) == "phaseMRIDs"
    assert mrid_field_name("perLengthImpedance", False) == "perLengthImpedanceMRID"


@pytest.mark.parametrize("name, expected", [
    ("BatteryStateKind", "BATTERY_STATE_KIND"),
    ("SVCControlMode", "SVC_CONTROL_MODE"),
    ("reactivePower", "REACTIVE_POWER"),
    ("UNKNOWN", "UNKNOWN"),
    ("TTN11", "TTN11"),
])
def test_upper_snake(name, expected):
    assert upper_snake(name) == expected


def test_enum_value_name():
    assert enum_value_name("BatteryStateKind", "charging") == "BATTERY_STATE_KIND_CHARGING"


def test_derive_alias():
    assert derive_alias("RegulatingCondEq") == "rce"
    assert derive_alias("Conductor") == "conductor"
    assert derive_alias("RegulatingCondEq", taken=["rce"]) == "regulatingCondEq"


PACKAGES = {
    "zepben", "zepben.protobuf", "zepben.protobuf.cim",
    "zepben.protobuf.cim.iec61970", "zepben.protobuf.cim.iec61970.base", "zepben.protobuf.cim.iec61970.base.core",
    "zepben.protobuf.cim.iec61970.base.wires",
    "zepben.protobuf.cim.extensions", "zepben.protobuf.cim.extensions.iec61970",
    "zepben.protobuf.cim.extensions.iec61970.base", "zepben.protobuf.cim.extensions.iec61970.base.feeder",
}


def test_relative_type_name_same_package():
    assert relative_type_name("zepben.protobuf.cim.iec61970.base.wires", "Conductor",
                              "zepben.protobuf.cim.iec61970.base.wires", PACKAGES) == "Conductor"


def test_relative_type_name_strips_the_common_package():
    assert relative_type_name("zepben.protobuf.cim.iec61970.base.core", "Terminal",
                              "zepben.protobuf.cim.iec61970.base.wires", PACKAGES) == "core.Terminal"


def test_relative_type_name_avoids_names_captured_by_a_closer_scope():
    # From the extensions package, `iec61970.base.core.X` would resolve to `cim.extensions.iec61970...`.
    assert relative_type_name("zepben.protobuf.cim.iec61970.base.core", "EquipmentContainer",
                              "zepben.protobuf.cim.extensions.iec61970.base.feeder", PACKAGES) \
        == "cim.iec61970.base.core.EquipmentContainer"
