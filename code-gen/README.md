# Dobby

As part of any data model change, you likely have to touch the following files in the Jvm sdk
... and then again in the python sdk
... and write .proto files
... and write .yaml spec files for the website.

    changelog.md
    pom.xml

    src/main/kotlin/com/zepben/ewb/cim/<AS PER YAML PATHS>
    src/main/kotlin/com/zepben/ewb/database/sqlite/cim/network/NetworkCimReader.kt
    src/main/kotlin/com/zepben/ewb/database/sqlite/cim/network/NetworkCimWriter.kt
    src/main/kotlin/com/zepben/ewb/database/sqlite/cim/network/NetworkDatabaseTables.kt
    src/main/kotlin/com/zepben/ewb/database/sqlite/cim/network/NetworkServiceReader.kt
    src/main/kotlin/com/zepben/ewb/database/sqlite/cim/network/NetworkServiceWriter.kt
    src/main/kotlin/com/zepben/ewb/database/sqlite/cim/tables/TableCimVersion.kt
    src/main/kotlin/com/zepben/ewb/database/sqlite/cim/tables/<AS PER YAML PATHS>
    src/main/kotlin/com/zepben/ewb/database/sqlite/cim/upgrade/UpgradeRunner.kt
    src/main/kotlin/com/zepben/ewb/database/sqlite/cim/upgrade/changesets/ChangeSet<NEXT>.kt
    src/main/kotlin/com/zepben/ewb/services/common/ReferenceResolvers.kt
    src/main/kotlin/com/zepben/ewb/services/common/Resolvers.kt
    src/main/kotlin/com/zepben/ewb/services/network/NetworkService.kt
    src/main/kotlin/com/zepben/ewb/services/network/NetworkServiceComparator.kt
    src/main/kotlin/com/zepben/ewb/services/network/NetworkServiceUtils.kt
    src/main/kotlin/com/zepben/ewb/services/network/translator/NetworkCimToProto.kt
    src/main/kotlin/com/zepben/ewb/services/network/translator/NetworkEnumMappers.kt
    src/main/kotlin/com/zepben/ewb/services/network/translator/NetworkPbExtensions.kt
    src/main/kotlin/com/zepben/ewb/services/network/translator/NetworkProtoToCim.kt
    src/main/kotlin/com/zepben/ewb/streaming/get/NetworkConsumerClient.kt

    (... and the same again under src/test)

All of these files need to have the same docs copied everywhere
... The same types copied everywhere
... in their own language's syntax.

Dobby aims to help with this task. The CIM proto definitions are generated from the yaml spec files, and stubs are
populated in the JVM SDK.

## Setup

Set up a virtualenv, and then in this directory run:

    pip install -e ".[test]"

## Proto definitions

The spec (`spec/ewb`) says what exists. The protos (`proto/`) say how it is numbered. Dobby keeps the two in step:

    dobby proto check              # report every difference between the spec and the protos
    dobby proto sync --dry-run     # show what sync would change, as a diff
    dobby proto sync               # make the changes
    dobby proto sync Feeder Loop   # only sync these spec classes (and their aggregate entries)

Then review the changes and update the lock with `protolock commit` from `proto/zepben`.

Run these from anywhere in the repository, or pass `--repo PATH` before `proto`.

### What sync does

Sync only ever adds, it never removes, renames or renumbers anything:

- A spec class with no proto definition gets a new file at the path matching its spec package, e.g.
  `Extensions/IEC61970/Base/Feeder/LvFeeder.yaml` -> `zepben/protobuf/cim/extensions/iec61970/base/feeder/LvFeeder.proto`.
  Fields are numbered from 1: the base class first, then attributes, then associations, in spec order. New enums must
  have an `UNKNOWN` value in the spec, which becomes value 0.
- A spec member missing from an existing message or enum is appended to the end of it, numbered from the highest
  number used by the message (or recorded for it in `proto.lock`) plus one.
- A new concrete class is added to the aggregate oneofs it belongs to (`NetworkIdentifiable`, `CustomerIdentifiable`,
  `DiagramIdentifiable`, `VariantObject`, `VariantChangeSetMember`), numbered after the highest entry, ignoring the
  `google.protobuf.Any other = 999` catch all.
- Imports are added for any new types used.

Removing a field is still done by hand. Mark its number and name as `reserved` (see LESSONS.md), and remove the member
from the spec.

Services, requests and responses (`nc.proto`, `nc-requests.proto`, ...), and everything outside the CIM model (`hc/`,
`ns/`, `mapbox/`, ...) are not generated, and are still written by hand.

### Naming conventions

| Spec                                          | Proto                                                                 |
|-----------------------------------------------|-----------------------------------------------------------------------|
| `ancestors: [Conductor]`                      | `Conductor cd = 1;` named as other messages name that base, or derived |
| nullable `Double` attribute `r`               | `oneof r { google.protobuf.NullValue rNull = n; double rSet = n+1; }` |
| non-nullable or enum attribute `phaseCode`    | `PhaseCode phaseCode = n;`                                            |
| `String list` attribute `labels`              | `repeated string labels = n;`                                         |
| association `phases` to an `IdentifiedObject` | `repeated string phaseMRIDs = n;` (`string xMRID` when `0..1`/`1`)    |
| association to anything without an mRID       | the message is embedded, `repeated ContactDetails contacts = n;`      |
| enum `BatteryStateKind` value `charging`      | `BATTERY_STATE_KIND_CHARGING = n;`                                    |

Spec types map as `Integer` -> `int32`, `Long` -> `int64`, `Double` -> `double`, `Float` -> `float`, `String` ->
`string`, `Boolean` -> `bool`, `DateTime` -> `google.protobuf.Timestamp`. Attributes without a `nullable` value are
nullable when their type is a scalar.

### proto-mapping.yaml

Hand maintained. Lists the places where the existing protos don't follow the conventions above: renamed classes
(`ACDCTerminal` -> `AcDcTerminal`), renamed members (`Substation.feeders` -> `normalEnergizedFeederMRIDs`), and which
classes belong in which aggregate. If check reports a spec member as missing and a proto field as proto only, and they
are the same thing, add the name here.

### proto-baseline.yaml

Generated. Lists the differences between the spec and the protos that have been accepted: classes and members that
intentionally have no proto, proto fields with no spec member, and fields whose type differs from the spec. Check
fails on any difference not in the baseline, and on any baseline entry that no longer applies.

To accept the current state, run `dobby proto check --write-baseline` and review the diff. Be careful: accepting a
missing member stops sync from ever adding it. Fix the spec or the protos instead where you can.

### CI

The `code-gen` job in `.github/workflows/build.yml` runs the tests, and `dobby proto check`, so a spec change without
the matching proto change (or vice versa) fails the build.

## Kotlin SDK stubs

    dobby kotlin --sdk-jvm ../ewb-sdk-jvm IEC61970/Base/Wires/AcLineSegment.yaml
    dobby kotlin --sdk-jvm ../ewb-sdk-jvm --changed-since main

New files are written into the SDK, and stubs for existing files are appended to the end of them for a developer to
move into place. Check everything it generates.

## Tests

    python -m pytest
