# Zepben Protobuf and GRPC definitions
## [1.11.0] - UNRELEASED
### Breaking Changes
* None.

### New Features
* Added new classes to the model:
  * `BaseReading` - Common representation for reading values. Note that a reading value may have multiple qualities,
    as produced by various systems ('ReadingQuality.source').
  * `MeterReading` - Set of values obtained from the meter.
  * `Reading` - Specific value measured by a meter or other asset, or calculated by a system. Each Reading is
    associated with a specific ReadingType.
  * `ShuntCompensatorControl` - Control parameters for a shunt compensator.
  * `BasicIntervalSchedule` - Schedule of values at points in time.
  * `Bay` - A collection of power system resources (within a given substation) including conducting equipment,
    protection relays, measurements, and telemetry.
  * `ConformLoad` - ConformLoad represent loads that follow a daily load change pattern where the pattern can be used
    to scale the load with a system load.
  * `ConformLoadGroup` - A group of loads conforming to an allocation pattern.
  * `ConformLoadSchedule` - A curve of load versus time (X-axis) showing the active power values (Y1-axis) and
    reactive power (Y2-axis) for each unit of the period covered. This curve represents a typical pattern of load over
    the time period for a given day type and season.
  * `DayType` - Group of similar days. For example it could be used to represent weekdays, weekend, or holidays.
  * `EnergyArea` - Describes an area having energy production or consumption. Specializations are intended to support
    the load allocation function as typically required in energy management systems or planning studies to allocate
    hypothesized load levels to individual load points for power flow analysis. Often the energy area can be linked to
    both measured and forecast load levels.
  * `EquivalentInjection` - This class represents equivalent injections (generation or load). Voltage regulation is
    allowed only at the point of connection.
  * `ExternalNetworkInjection` - This class represents external network and it is used for IEC 60909 calculations.
  * `GeneratingUnit` - A single or set of synchronous machines for converting mechanical power into
    alternating-current power. For example, individual machines within a set may be defined for scheduling purposes
    while a single control signal is derived for the set. In this case there would be a GeneratingUnit for each member
    of the set and an additional GeneratingUnit corresponding to the set.
  * `HydroGeneratingUnit` - A generating unit whose prime mover is a hydraulic turbine (e.g., Francis, Pelton,
    Kaplan).
  * `HydroPowerPlant` - A hydro power station which can generate or pump. When generating, the generator turbines
    receive water from an upper reservoir. When pumping, the pumps receive their water from a lower reservoir.
  * `HydroPump` - A synchronous motor-driven pump, typically associated with a pumped storage plant.
  * `LoadArea` - The class is the root or first level in a hierarchical structure for grouping of loads for the
    purpose of load flow load scaling.
  * `LoadGroup` - The class is the third level in a hierarchical structure for grouping of loads for the purpose of
    load flow load scaling.
  * `NonConformLoad` - NonConformLoad represent loads that do not follow a daily load change pattern and changes are
    not correlated with the daily load change pattern.
  * `NonConformLoadGroup` - Loads that do not follow a daily and seasonal load variation pattern.
  * `NonConformLoadSchedule` - An active power (Y1-axis) and reactive power (Y2-axis) schedule (curves) versus time
    (X-axis) for non-conforming loads, e.g. large industrial load or power station service (where modeled).
  * `NonlinearShuntCompensator` - A non linear shunt compensator has bank or section admittance values that differs.
  * `PSRType` - Classifying instances of the same class, e.g. overhead and underground ACLineSegments. This
    classification mechanism is intended to provide flexibility outside the scope of this standard, i.e. provide
    customisation that is non standard.
  * `RegularIntervalSchedule` - The schedule has time points where the time between them is constant.
  * `RegularTimePoint` - Time point for a schedule where the time between the consecutive points is constant.
  * `RegulationSchedule` - A pre-established pattern over time for a controlled variable, e.g. busbar voltage.
  * `Season` - A specified time period of the year.
  * `SeasonDayTypeSchedule` - A time schedule covering a 24 hour period, with curve data for a specific type of season
    and day.
  * `Sectionaliser` - Automatic switch that will lock open to isolate a faulted section. It may, or may not, have load
    breaking capability. Its primary purpose is to provide fault sectionalising at locations where the fault current
    is either too high, or too low, for proper coordination of fuses.
  * `SolarGeneratingUnit` - A solar thermal generating unit.
  * `StationSupply` - Station supply with load derived from the station output.
  * `SubLoadArea` - The class is the second level in a hierarchical structure for grouping of loads for the purpose of
    load flow load scaling.
  * `SurgeArrester` - Shunt device, installed on the network, usually in the proximity of electrical equipment in
    order to protect the said equipment against transient voltage transients caused by lightning or switching
    activity.
  * `ThermalGeneratingUnit` - A generating unit whose prime mover could be a steam turbine, combustion turbine, or
    diesel engine.
  * `TopologicalNode` - For a detailed substation model a topological node is a set of connectivity nodes that, in the
    current network state, are connected together through any type of closed switches, including jumpers. Topological
    nodes change as the current network state changes (i.e., switches, breakers, etc. change state). For a planning
    model, switch statuses are not used to form topological nodes. Instead they are manually created or deleted in a
    model builder tool. Topological nodes maintained this way are also called "busses".
  * `VoltageLevel` - A collection of equipment at one common system voltage forming a switchgear. The equipment
    typically consist of breakers, busbars, instrumentation, control, regulation and protection devices as well as
    assemblies of all these.
  * `WaveTrap` - Line traps are devices that impede high frequency power line carrier signals yet present a negligible
    impedance at the main power frequency.
  * `WindGeneratingUnit` - A wind driven generating unit. May be used to represent a single turbine or an aggregation.

* Added new relationships to existing classes:
  * `Meter.MeterReadings` -> `MeterReading` (0..*) - All meter readings obtained from this meter.
  * `UsagePoint.MeterReadings` -> `MeterReading` (0..*) - All meter readings obtained from this usage point.
  * `ConnectivityNode.TopologicalNode` -> `TopologicalNode` (0..1) - The topological node to which this connectivity
    node is assigned. May depend on the current state of switches in the network.
  * `ConnectivityNode.ConnectivityNodeContainer` -> `ConnectivityNodeContainer` (1) - Container of this connectivity
    node.
  * `ConnectivityNodeContainer.TopologicalNodes` -> `TopologicalNode` (0..*) - The topological nodes which belong to
    this connectivity node container.
  * `ConnectivityNodeContainer.ConnectivityNodes` -> `ConnectivityNode` (0..*) - Connectivity nodes which belong to
    this connectivity node container.
  * `Terminal.TopologicalNode` -> `TopologicalNode` (0..1) - The topological node associated with the terminal. This
    can be used as an alternative to the connectivity node path to topological node, thus making it unnecessary to
    model connectivity nodes in some cases. Note that if connectivity nodes are in the model, this association would
    probably not be used as an input specification.

### Enhancements
* The profile manager will now make minor spelling and formatting fixes on an imported CIM model.
* Spec/(tests|schemas)/ added, with validation and linting for the yaml based cim spec files.

### Fixes
* Generated MDX pages for diagrams will now have their titles in double-quotes.
* Generated UML diagrams will now have consistent handling of fonts, preferring the best font available at time of generation. The font stack can be configured by passing the `--font` option of the `generate` command multiple times, most preferred first, and defaults to `DejaVu Sans`, `Verdana`, `Arial`.
* Added missing descriptions, fixed file names containing spaces, and references that dont resolve.
* Fixed cim-ple yaml output to write files that will pass CI tests.

### Notes
* Updated `cim100` yaml spec from:
  * IEC61970 CIM17 v40
  * IEC61968 CIM13 v13b
  * IEC62325 CIM03 v17b
* Updated the JVM super pom to build with Kotlin `2.4.21`.

## [1.10.0] - 2026-11-23
### Breaking Changes
* The profile manager now uses `CIM` as the default import package instead of `ewb`. This aligns with the latest name from the EA databases distributed by the CIM user group.

### New Features
* Added a PoC for diagram extraction as a Python script. See its README for details on how to run it.
* Added diagram extraction and generation to `profile-manager`. Diagram definitions are stored in a `__diagrams.yaml` file at the top of a profile.
* CIM-ple can compare the current commit's EWB spec files against any other commit (defaults to `main`) with the `c` shortcut, presenting a brief field-level diff in an overlay panel.
* CIM-ple's footer is now live, showing only the key bindings relevant to the current context (focused tree, search box, or open overlay panel).
* Added Dart bindings as the `zepben_protobuf` package in `dart/`. The generated messages and gRPC clients are produced by `dart/build.sh` and built in CI, and the generated code is not committed.

### Enhancements
* The profile manager now supports EA databases in SQLite format.
* The profile manager generates nicer and more descriptive MDX, describing attributes and relationships from inheritance, and displaying the inheritance hierarchy as a tree.
* Formatting of generated YAML spec files has been uplifted for readability and consistency.

### Fixes
* None.

### Notes
* None.

## [1.9.0] - 2026-09-02
### Breaking Changes
* None.

### New Features
* None.

### Enhancements
* None.

### Fixes
* None.

### Notes
* None.

## [1.8.0] - 2026-08-03
### Breaking Changes
* Java build updated to use Vert.x v5 transitive dependency.
* `OpenDssReport` now includes asset-level voltage and thermal loading summary report payloads.

### New Features
* Added protobuf message `AssetLevelVoltageSummaryReport`, with fields for per-phase asset-level conductor voltage summary reports.
* Added protobuf message `AssetLevelThermalLoadingSummaryReport`, wiht fields for asset-level thermal loading summary reports, including loading, rating,
  overload, direction, and worst-phase data.

### Enhancements
* None.

### Fixes
* Added python3.14 to compatibility list.
* Fixed build on python3.13

### Notes
* None.


## [1.7.0] - 2026-04-08
### Breaking Changes
* None.

### New Features
* None.

### Enhancements
* None.

### Fixes
* None.

### Notes
* None.

## [1.6.0] - 2026-04-08
### Breaking Changes
* The gRPC Java project requires JVM 17 to build

### New Features
* None.

### Enhancements
* None.

### Fixes
* None.

### Notes
* None.

## [1.5.0] - 2026-03-26
### Breaking Changes
* None.

### New Features
* None.

### Enhancements
* None.

### Fixes
* None.

### Notes
* None.

## [1.4.0] - 2026-03-13
### Breaking Changes
* Renamed the following to support identifiable objects that don't descend from `IdentifiedObject` (such as `DataSet`):
  * In the `cc` protos:
    * `CustomerConsumer.getIdentifiedObjects` -> `CustomerConsumer.getIdentifiables`
    * `GetIdentifiedObjectsRequest` -> `GetIdentifiablesRequest`
    * `GetIdentifiedObjectsResponse` -> `GetIdentifiablesResponse`
    * `GetIdentifiablesResponse.identifiedObjects` -> `GetIdentifiablesResponse.identifiables`
    * `CustomerIdentifiedObject` -> `CustomerIdentifiable`
    * `CustomerIdentifiable.identifiedObject` -> `CustomerIdentifiable.identifiable`
    * `GetCustomersForContainerResponse.identifiedObject` -> `GetCustomersForContainerResponse.identifiables`
  * In the `dc` protos:
    * `DiagramConsumer.getIdentifiedObjects` -> `DiagramConsumer.getIdentifiables`
    * `GetIdentifiedObjectsRequest` -> `GetIdentifiablesRequest`
    * `GetIdentifiedObjectsResponse` -> `GetIdentifiablesResponse`
    * `GetIdentifiablesResponse.identifiedObjects` -> `GetIdentifiablesResponse.identifiables`
    * `DiagramIdentifiedObject` -> `DiagramIdentifiable`
    * `DiagramIdentifiable.identifiedObject` -> `DiagramIdentifiable.identifiable`
    * `GetDiagramObjectsResponse.identifiedObject` -> `GetDiagramObjectsResponse.identifiables`
  * In the `nc` protos:
    * `NetworkConsumer.getIdentifiedObjects` -> `NetworkConsumer.getIdentifiables`
    * `GetIdentifiedObjectsRequest` -> `GetIdentifiablesRequest`
    * `GetIdentifiedObjectsResponse` -> `GetIdentifiablesResponse`
    * `GetIdentifiablesResponse.identifiedObjects` -> `GetIdentifiablesResponse.identifiables`
    * `NetworkIdentifiedObject` -> `NetworkIdentifiable`
    * `NetworkIdentifiable.identifiedObject` -> `NetworkIdentifiable.identifiable`
    * `GetEquipmentForContainersResponse.identifiedObject` -> `GetEquipmentForContainersResponse.identifiables`
    * `GetEquipmentForRestrictionResponse.identifiedObject` -> `GetEquipmentForRestrictionResponse.identifiables`

### New Features
* None.

### Enhancements
* None.

### Fixes
* None.

### Notes
* None.

## [1.3.0] - 2026-02-13
### Breaking Changes
* None.

### New Features
* None.

### Enhancements
* None.

### Fixes
* None.

### Notes
* None.

## [1.2.0] - 2025-12-23
### Breaking Changes
* None.

### New Features
* Added `generate_cim_profile_schema.py` for generating a Turtle RDFS file based off our yaml spec.
* Added new classes to the model:
  * `HvCustomer` - [ZBEX] an `EquipmentContainer` for high voltage customer assets.
  * `LvSubstation` - [ZBEX] an `EquipmentContainer` to represent distribution transformer sites, with associations to `Feeder` and `LvFeeder`
  * `AcLineSegmentPhase` - Details about an individual phase of an `AcLineSegment`.
* Added new properties to the model:
  * `PricingStructure.code` - User allocated key for a pricing structure.
  * `ShuntCompensator.groundingTerminal` - [ZBEX] The terminal connecting to grounded network.
  * `WireInfo` - extra properties for conductors:
    * `sizeDescription`
    * `strandCount`
    * `coreStrandCount`
    * `insulated`
    * `insulationMaterial`
    * `insulationThickness`
* Added new enum `WireInsulationKind` with extensions.
* Added support to filter NetworkHierarchy responses through `GetNetworkHierarchyRequest`. A client can now choose what hierarchy containers should
  be populated in the response.
* Added `IncludedEnergizedContainers.INCLUDED_ENERGIZING_CONTAINERS_LV_SUBSTATIONS` and `INCLUDED_ENERGIZED_CONTAINERS_LV_SUBSTATIONS` for controlling
  inclusion of `LvSubstation`s when retrieving `EquipmentContainers`

### Enhancements
* None.

### Fixes
* Add missing documentation for yaml spec files in `spec/ewb/`
  * Removed errant quotation mark from`description` of `extensions/IEC61968/Common/ContactDetails.yaml`
  * Correctly set `targetCardinality` `IEC61968/Metering/EndDevice.yaml`
  * Removed incorrectly set `attributes: contacts` from `IEC61968/Metering/UsagePoint.yaml`
  * `IEC61970/Base/Core/Substation.yaml`:
    * Set `targetDescription` for `associations: Substations`
    * renamed `sourceCardinality` to `targetCardinality`  for `associations: Substation`
  * set `targetDescription` for `association: Terminal` for `IEC61970/InfIEC61970/Feeder/Circuit.yaml`

### Notes
* None.

## [1.1.0] - 2025-09-30
### Breaking Changes
* `Document`, `Equipment`, `MeasurementValue` and `Reading` messages have breaking changes to fix nullability issues with timestamp fields. You will need to make sure your versions align to correctly use these classes, or any classes that derive

### New Features
* None.

### Enhancements
* None.

### Fixes
* None.

### Notes
* None.

## [1.0.0] - 2025-08-27
### Breaking Changes
* Renamed the JVM package to:
  ```xml
  <dependency>
      <groupId>com.zepben</groupId>
      <artifactId>protobuf</artifactId>
  </dependency>
  ```
* Relocated the following classes into the Zepben extensions area, marking them as `[ZBEX]`:
  * `DistanceRelay`: `cim.iec61970.base.protection` -> `cim.extensions.iec61970.base.protection`.
  * `EvChargingUnit`: `cim.iec61970.infiec61970.wires.generation.production` -> `cim.extensions.iec61970.base.generation.production`.
  * `Loop`: `cim.iec61970.infiec61970.feeder` -> `cim.extensions.iec61970.base.feeder`.
  * `LvFeeder`: `cim.iec61970.infiec61970.feeder` -> `cim.extensions.iec61970.base.feeder`.
  * `PowerDirectionKind`: `cim.iec61970.infiec61970.protection` -> `cim.extensions.iec61970.base.protection`.
  * `ProtectionKind`: `cim.iec61970.infiec61970.protection` -> `cim.extensions.iec61970.base.protection`.
  * `ProtectionRelayFunction`: `cim.iec61970.base.protection` -> `cim.extensions.iec61970.base.protection`.
  * `ProtectionRelayScheme`: `cim.iec61970.base.protection` -> `cim.extensions.iec61970.base.protection`.
  * `ProtectionRelaySystem`: `cim.iec61970.base.protection` -> `cim.extensions.iec61970.base.protection`.
  * `RelayInfo`: `cim.iec61968.infiec61968.infassetinfo` -> `cim.extensions.iec61968.assetinfo`.
  * `RelaySetting`: `cim.iec61970.base.protection` -> `cim.extensions.iec61970.base.protection`.
  * `Site`: `cim.iec61970.base.core` -> `cim.extensions.iec61970.base.core`.
  * `TransformerCoolingType`: `cim.iec61970.base.wires` -> `cim.extensions.iec61970.base.wires`.
  * `TransformerEndRatedS`: `cim.iec61970.base.wires` -> `cim.extensions.iec61970.base.wires`.
  * `VectorGroup`: `cim.iec61970.base.wires` -> `cim.extensions.iec61970.base.wires`.
  * `VoltageRelay`: `cim.iec61970.base.protection` -> `cim.extensions.iec61970.base.protection`.
  * `WindingConnection`: `cim.iec61970.base.wires.winding` -> `cim.iec61970.base.wires`.
* Updated the values of the following enums to conform to Protobuf standard naming:
  * `BatteryControlMode`
  * `BatteryStateKind`
  * `CustomerKind`
  * `DiagramStyle`
  * `EndDeviceFunctionKind`
  * `FeederDirection`
  * `IncludedEnergizedContainers`
  * `IncludedEnergizingContainers`
  * `LogLevel`
  * `LogSource`
  * `NetworkState`
  * `OrientationKind`
  * `PhaseCode`
  * `PhaseShuntConnectionKind`
  * `PotentialTransformerKind`
  * `PowerDirectionKind`
  * `ProtectionKind`
  * `RegulatingControlModeKind`
  * `SinglePhaseKind`
  * `StreetlightLampKind`
  * `SVCControlMode`
  * `SwitchAction`
  * `SynchronousMachineKind`
  * `TransformerConstructionKind`
  * `TransformerCoolingType`
  * `TransformerFunctionKind`
  * `UnitSymbol`
  * `VectorGroup`
  * `WindingConnection`
  * `WireMaterialKind`
* Renamed the following enum values (in addition to the gRPC scoping changes):
  * `IncludedEnergizingContainers.EXCLUDED` -> `IncludedEnergizingContainers.NONE`
  * `IncludedEnergizedContainers.EXCLUDED` -> `IncludedEnergizedContainers.NONE`
* Relocated the following classes that were in the wrong packages:
  * `Pole`: `cim.iec61968.assets` -> `cim.iec61968.infiec61968.infassets`.
  * `StreetlightLampKind`: `cim.iec61968.assets` -> `cim.iec61968.infiec61968.infassets`.
  * All classes in the incorrectly located `cim.iec61970.base.wires.generation.production` -> `cim.iec61970.base.generation.production`.
* Renumbered the protobuf fields for:
  * `AcLineSegment`
  * `Control`
  * `Diagram`
  * `TransformerEnd`
* Added new message `SamplePointReport` for sending sample point reports from the opendss jvm executor. It has been added to the `OpenDssReport`.
* The majority of number types, booleans and strings have been made oneof 'nullables'.

### New Features
* Added the following CIM classes:
  * `ContactDetails`: [ZBEX] The details required to contact a person or company.
  * `ContactMethodType`: [ZBEX] The method to use to make contact with a person or company.
  * `DateTimeInterval`: Interval between two date and time points, where the interval includes the start time but excludes end time.
  * `DirectionalCurrentRelay`: [ZBEX] A Directional Current Relay is a type of protective relay used in electrical power systems to detect the direction of current flow and operate only when the current exceeds a certain threshold in a specified direction.
  * `ElectronicAddress`: Electronic address information.
  * `PolarizingQuantityType`: [ZBEX] Defines the type of polarizing quantity used by the directional relay. This informs how the relay determines the reference voltage from the Voltage transformers associated with its parent ProtectionEquipment.
  * `TelephoneNumber`: Telephone number.

### Enhancements
* Added the following properties from the base CIM profile:
  * `Agreement.validityInterval`.
  * `TownDetail.country`.
* Added the following extensions properties/associations:
  * `StreetDetail.buildingNumber`.
  * `UsagePoint.contacts`.
* Updated profile manager processing to:
  * Handle lists of types in specs.
  * Split class descriptions with `<br/>`.
  * Use correct case for `Descendants` section.

### Fixes
* Fixed typos in some class docstrings and specs.
* Added missing descriptions in some class docstrings and specs.
* Added missing ancestor/descendant links in some specs.
* Marked some extensions properties and classes with `[ZBEX]` that were missing them (might still be more). In addition to the ones moved into the extensions
  package:
  * `PhaseCode.Y`
  * `PhaseCode.YN`
  * `PowerElectronicsConnection.inverterStandard`
  * `PowerElectronicsConnection.sustainOpOvervoltLimit`
  * `PowerElectronicsConnection.stopAtOverFreq`
  * `PowerElectronicsConnection.stopAtUnderFreq`
  * `PowerElectronicsConnection.invVoltWattRespMode`
  * `PowerElectronicsConnection.invWattRespV1`
  * `PowerElectronicsConnection.invWattRespV2`
  * `PowerElectronicsConnection.invWattRespV3`
  * `PowerElectronicsConnection.invWattRespV4`
  * `PowerElectronicsConnection.invWattRespPAtV1`
  * `PowerElectronicsConnection.invWattRespPAtV2`
  * `PowerElectronicsConnection.invWattRespPAtV3`
  * `PowerElectronicsConnection.invWattRespPAtV4`
  * `PowerElectronicsConnection.invVoltVarRespMode`
  * `PowerElectronicsConnection.invVarRespV1`
  * `PowerElectronicsConnection.invVarRespV2`
  * `PowerElectronicsConnection.invVarRespV3`
  * `PowerElectronicsConnection.invVarRespV4`
  * `PowerElectronicsConnection.invVarRespQAtV1`
  * `PowerElectronicsConnection.invVarRespQAtV2`
  * `PowerElectronicsConnection.invVarRespQAtV3`
  * `PowerElectronicsConnection.invVarRespQAtV4`
  * `PowerElectronicsConnection.invReactivePowerMode`
  * `PowerElectronicsConnection.invFixReactivePower`
  * `PowerTransformerEnd.ratings`
  * `RegulatingControl.ratedCurrent`
  * `Sensor.relayFunctions`
  * `UsagePoint.approvedInverterCapacity`

### Notes
* Added a note to the protection extension objects that were modelled off a CIM working groups discussions.

## [0.37.0] - 2025-05-07
### Breaking Changes
* Downgrade python grpcio/protobuf versions (grpcio to `1.61.3`, protobuf to `4.25.7`).

### New Features
* None.

### Enhancements
* None.

### Fixes
* None.

### Notes
* None.

## [0.36.0] - 2025-04-28
### Breaking Changes
* Super pom updated to 0.38.0 which introduces:
  * Latest versions of protobuf (4.30.2 for java and 5.26.2 for python)
  * Latest versions of gRPC (1.71.0)

### New Features
* None.

### Enhancements
* None.

### Fixes
* None.

### Notes
* None.

## [0.35.0] - 2025-04-24
### Breaking Changes
* None.

### New Features
* Added relationships between `Assets` and `PowerSystemResources`.

### Enhancements
* None.

### Fixes
* From 0.34.1:
  * Added `checkConnection` methods to all services. This will return an empty response for SDK connection tests.
  * Changed AddJumperEvent to not use reserved words.

### Notes
* None.

## [0.34.1] - 2025-01-23
### Fixes
* Added `checkConnection` methods to all services. This will return an empty response for SDK connection tests.
* Changed AddJumperEvent to not use reserved words.

## [0.34.0] - 2025-01-21
### Breaking Changes
* None.

### New Features
* Added New Classes
  * `Clamp`: A Clamp is a galvanic connection at a line segment where other equipment is connected. A Clamp does not cut the line segment. A Clamp is
    ConductingEquipment and has one Terminal with an associated ConnectivityNode. Any other ConductingEquipment can be connected to the Clamp ConnectivityNode.
  * `Cut`: A cut separates a line segment into two parts. The cut appears as a switch inserted between these two parts and connects them together. As the cut is
    normally open there is no galvanic connection between the two line segment parts. But it is possible to close the cut to get galvanic connection. The cut
    terminals are oriented towards the line segment terminals with the same sequence number. Hence the cut terminal with sequence number equal to 1 is oriented
    to the line segment's terminal with sequence number equal to 1. The cut terminals also act as connection points for jumpers and other equipment, e.g. a
    mobile generator. To enable this, connectivity nodes are placed at the cut terminals. Once the connectivity nodes are in place any conducting equipment can
    be connected at them.
* Adds FeederDirection.CONNECTOR for single-terminal busbar support

### Enhancements
* None.

### Fixes
* None.

### Notes
* None.

## [0.33.0] - 2025-01-05
### Breaking Changes
* Removed the `ProcessingPaused` current state status response due to pause/resume support being dropped.
* Corrected `AcLineSegment.perLengthSequenceImpedanceMRID` to `AcLineSegment.perLengthImpedanceMRID`.
* Removed `getCurrentEquipmentForFeeder` as its functionality is now incorporated in `getEquipmentForContainers`.

### New Features
* Added New Classes
  * `StaticVarCompensator`: A facility for providing variable and controllable shunt reactive power. The SVC typically consists of a stepdown transformer,
    filter, thyristor-controlled reactor, and thyristor-switched capacitor arms. The SVC may operate in fixed MVar output mode or in voltage control mode.
    When in voltage control mode, the output of the SVC will be proportional to the deviation of voltage at the controlled bus from the voltage setpoint.
    The SVC characteristic slope defines the proportion. If the voltage at the controlled bus is equal to the voltage setpoint, the SVC MVar output is zero.
  * `SVCControlMode`: Static VAr Compensator control mode.
  * `EndDeviceFunction`: Function performed by an end device such as a meter, communication equipment, controllers, etc.
  * `PanDemandResponseFunction`: PAN function that an end device supports, distinguished by 'kind'.
  * `ControlledAppliance`: Appliance controlled with a PAN device control.
  * `EndDeviceFunctionKind`: Kind of end device function.
  * `AssetFunction`: Function performed by an asset.
  * `BatteryControl`: Describes behaviour specific to controlling batteries.
  * `PerLengthPhaseImpedance`: Impedance and admittance parameters per unit length for n-wire unbalanced lines, in matrix form.
  * `PhaseImpedanceData`: Impedance and conductance matrix element values. The diagonal elements are described by the elements having the same toPhase and
    fromPhase value an the off diagonal elements have different toPhase and fromPhase values.

### Enhancements
* State update batches that are skipped/ignored because they have already been processed in the backlog processing can now return `BatchNotProcessed`.
* Added `StateEventFailure.message` to provide a descriptive message of the failure.
* Added new event failure type `StateEventUnsupportedMrid`, which can be used to indicate a valid element was found, but the operation isn't supported by the
  server. e.g. As of writing, you can't operate switches at the EHV level.
* Added new attributes to `RegulatingControl`
  * `ctPrimary`: Current rating of the CT, expressed in terms of the current (in Amperes) that flows in the Primary where the 'Primary' is the conductor being
    monitored. It ensures proper operation of the regulating equipment by providing the necessary current references for control actions. An important side
    effect of this current value is that it also defines the current value at which the full LDC R and X voltages are applied by the controller, where enabled.
  * `minTargetDeadband`: This is the minimum allowable range for discrete control in regulating devices, used to prevent frequent control actions and promote
    operational stability. This attribute sets a baseline range within which no adjustments are made, applicable across various devices like voltage regulators,
    shunt compensators, or battery units.
* Added repeated attribute of `batteryControls` to `BatteryUnit`.
* Added repeated attribute of `endDeviceFunctions` to `EndDevice`.
* Added the energized relationship for the current state of network between `Feeder` and `LvFeeder`.
* Updated `getEquipmentForContainers` to allow requesting normal, current or all equipments.

### Fixes
* None.

### Notes
* None.

## [0.32.0] - 2024-12-02
### Breaking Changes
* Renamed `from` and `to` fields in the `GetCurrentStatesRequest` message to `fromTimestamp` and `toTimestamp` to ensure compatibility with Python's reserved
  keywords.

### New Features
* None.

### Enhancements
* None.

### Fixes
* None.

### Notes
* None.

## [0.31.0] - 2024-10-18
### Breaking Changes
* Updated the hosting capacity 'Job' and 'Syf' protos to support the configuration for the generator, executor, and result processor modules be passed as base64
  encoded json objects.
* `Switch.ratedCurrent` has been converted to a `double` (used to be an `integer`). Type safe languages will need to be updated to support floating point
  arithmatic/syntax.
* Refactored switch state events from `com.zepben.protobuf.nm` to `com.zepben.protobuf.ns`.

### New Features
* Added New Classes
  * `RotatingMachine`: A rotating machine which may be used as a generator or motor.
  * `SynchronousMachine`: An electromechanical device that operates with shaft rotating synchronously with the network. It is a single machine operating
    either as a generator or synchronous condenser or pump.
  * `SynchronousMachineKind`: Synchronous machine type.
  * `Curve`: A multipurpose curve or functional relationship between an independent variable (X-axis) and dependent (Y-axis) variables.
  * `CurveData`: Multi-purpose data points for defining a curve. The use of this generic class is discouraged if a more specific class can be used to specify
    the X and Y axis values along with their specific data types.
  * `ReactiveCapabilityCurve`: Reactive power rating envelope versus the synchronous machine's active power, in both the generating and motoring modes.
    For each active power value there is a corresponding high and low reactive power limit value. Typically there will be a separate curve for each coolant
    condition, such as hydrogen pressure. The Y1 axis values represent reactive minimum and the Y2 axis values represent reactive maximum.
  * `EarthFaultCompensator`: A conducting equipment used to represent a connection to ground which is typically used to compensate earth faults. An earth fault
    compensator device modelled with a single terminal implies a second terminal solidly connected to ground. If two terminals are modelled, the ground is not
    assumed and normal connection rules apply.
  * `GroundingImpedance`: A fixed impedance device used for grounding.
  * `PetersenCoil`: A variable impedance device normally used to offset line charging during single line faults in an ungrounded section of network.
  * Added new 'failure' type to OpendssReport.
* Added `OpenDssReportBatch`
* Added `interventionConfig` to both `Job` and `Syf`.

### Enhancements
* Add `phaseCode` to `UsagePoint` to record the phase data of the Usage Point.
* Add docker-based C lib bulder;
* Add `make container-lib` option to build Hosting Capacity C libraries in a container

### Fixes
* Update java to superpom 0.36.4 (which brings dokka 1.9.20).

### Notes
* None.

## [0.30.0] - 2024-05-29
### Breaking Changes
* None.

### New Features
* None.

### Enhancements
* Added `specialNeed` to `Customer` to capture any special needs of the customer, e.g. life support.

### Fixes
* None.

### Notes
* None.


## [0.29.0] - 2024-05-15

### Breaking Changes

* None.

### New Features

* None.

### Enhancements

* Added `designTemperature` and `designRating` to `Conductor` to capture limitations in the conductor based on the
  network design and physical surrounds of the conductor.

### Fixes

* None.

### Notes

* None.

## [0.28.0] - 2024-05-14

### Breaking Changes

* This is the last release using evolve-grpc, future releases will be made as ewb-grpc. This will impact the JVM and C#
  packages, but will not impact the python package which will continue to be released as `zepben.protobuf`

### New Features

* None.

### Enhancements

* None.

### Fixes

* None.

### Notes

* None.

## [0.27.0] - 20240408

### Breaking Changes

* Removed `ProtectionEquipment`.
  * Change of inheritance: `CurrentRelay` &rarr; `ProtectionEquipment`.
    becomes `CurrentRelay` &rarr; `ProtectionRelayFunction`.
  * Removed symmetric relation `ProtectionEquipment` &harr; `ProtectedSwitch`.
* Renamed `CurrentRelayInfo` to `RelayInfo`.
* Reworked values for enumerable type `ProtectionKind`.
* `LoadShape`: added reactive power values to LoadShape.

### New Features

* Added new messages and fields to support advanced modelling of protection relays:
  * `SeriesCompensator`: A series capacitor or reactor or an AC transmission line without charging susceptance.
  * `Ground`: A point where the system is grounded used for connecting conducting equipment to ground.
  * `GroundDisconnector`: A manually operated or motor operated mechanical switching device used for isolating a
    circuit
    or equipment from ground.
  * `ProtectionRelayScheme`: A scheme that a group of relay functions implement. For example, typically schemes are
    primary and secondary, or main and failsafe.
  * `ProtectionRelayFunction`: A function that a relay implements to protect equipment.
  * `ProtectionRelaySystem`: A relay system for controlling `ProtectedSwitch`es.
  * `RelaySetting`: The threshold settings for a given relay.
  * `VoltageRelay`: A device that detects when the voltage in an AC circuit reaches a preset voltage.
  * `DistanceRelay`: A protective device used in power systems that measures the impedance of a transmission line to
    determine the distance to a fault, and initiates circuit breaker tripping to isolate the faulty
    section and safeguard the power system.
  * `RelayInfo.recloseFast`: True if recloseDelays are associated with a fast Curve, False otherwise.
  * `RegulatingControl.ratedCurrent`: The rated current of associated CT in amps for a RegulatingControl.

### Enhancements

* Added MeasurementZoneInfo to the Syf proto message.
* Bumped protobuf and gRPC versions:
  * JVM (Maven): `com.google.protobuf:*:3.24.2`, `io.grpc:*:1.59.1`
  * Python (setup.py): `protobuf==4.24.2`, `grpcio==1.59.3`, `grpcio-tools==1.59.3`
  * C# (NuGet): `Google.Protobuf` version `3.24.2`, `Grpc.*` version `2.46.6`

### Fixes

* None.

### Notes

* None.

## [0.26.0] - 20231103

### Breaking Changes

* None.

### New Features

* Support passing configuration for results in Syf and Job messages.
* Support passing arbitrary one-off configuration for hosting capacity processors in Job and Syf messages.
* Added load data date time information to ModelConfig and Syf messages.
* Added load data timezone information to ModelConfig and Syf messages.
* Added calibration flag to ModelConfig message.
* Added new RPCs:
  * `getMetadata`: Get the metadata related to the service. Added to `CustomerConsumer`, `DiagramConsumer`,
    and `NetworkConsumer`.
* Added new message:
  * `GetMetadataRequest`
  * `GetMetadataResponse`
  * `DataSource`
* Added `MaybeModel` to support signalling the end of a sequence of `Model` messages.

### Enhancements

* None.

### Fixes

* None.

### Notes

* None.

## [0.25.0] - 2024-05-15

### Breaking Changes

* Renamed hosting capacity `EnergyMeterReport` to `OpenDssReport` with added support for diagnostic reports.
* A bunch of breaking changes to 0.24.0 hosting capacity spec additions. These were not in use so nobody should be
  effected.

### New Features

* `ratedS` has been deprecated from PowerTransformerEnd. Use `ratings` instead.
* Added configs to `Job` message for CIM to OpenDSS translation and OpenDSS solve parameters.
* Added the following metadata fields to the hosting capacity `Job` message:
  * `normVMinPu`
  * `normVMaxPu`
  * `resultsDetailLevel`
* Added `LogMessage` to the hosting capacity module, which is used to carry logs between HC processes.

### Enhancements

* None.

### Fixes

* None.

### Notes

* None.

## [0.24.0] - 2023-04-30

### Breaking Changes

* Removed `RecloseSequences` message.

### New Features

* Added new RPCs:
  * `getDiagramObjects`: Get the DiagramObjects for a given mRID.
  * `getCustomersForContainer`: Get the customers for a given EquipmentContainer.
* Added the following messages for hosting capacity:
  * `Syf` and `Job` messages for hosting capacity control.
  * `Model`, `LoadShape` and `EnergyMeter` report messages for streaming results from OpenDSS.
* Added `Job` message for hosting capacity, which describes a hosting capacity run for a single feeder.
* Added CIM enums:
  * `PowerDirectionKind`
  * `RegulatingControlModeKind`
* Added CIM message:
  * `RegulatingControl`
  * `TapChangerControl`
  * `EvChargingUnit`
* Added new fields to:
  * `Equipment`
  * `PowerElectronicsConnection`
  * `ProtectionEquipment`
  * `TapChanger`
  * `UsagePoint`

### Enhancements

* None.

### Fixes

* None.

### Notes

* None.

## [0.23.0] - 2023-02-07

### Breaking Changes

* None

### New Features

* Added new messages:
  * `Sensor`: AuxiliaryEquipment that transform a measured quantity into signals.
  * `CurrentTransformer`: Instrument transformer used to measure electrical qualities of the circuit that is being
    protected and/or monitored.
  * `PotentialTransformer`: Instrument transformer (also known as Voltage Transformer) used to measure electrical
    qualities of the circuit that is being
    protected and/or monitored.
  * `CurrentTransformerInfo`: Properties of current transformer assets. Extends AssetInfo.
  * `PotentialTransformerInfo`: Properties of potential transformer assets. Extends AssetInfo.
  * `Ratio`: A fraction specified explicitly with a numerator and denominator, which can be used to calculate the
    quotient.
  * `RecloseSequence`: A reclose sequence (open and close) is defined for each possible reclosure of a breaker.
  * `ProtectionEquipment`: An electrical device designed to respond to input conditions in a prescribed manner and
    after specified conditions are met to cause
    contact operation
    or similar abrupt change in associated electric control circuits, or simply to display the detected condition.
    Protection equipment is associated with
    conducting equipment and usually operate circuit breakers.
  * `CurrentRelay`: A device that checks current flow values in any direction or designated direction.
  * `SwitchInfo`: Switch datasheet information.
  * `CurrentRelayInfo`: Current Relay Datasheet Information.
* Added new enums:
  * `PotentialTransformerKind`: The construction kind of the potential transformer.
  * `ProtectionKind`: The kind of protection being provided by this protection equipment.
* Added new fields:
  * `ProtectedSwitch.breakingCapacity`: The maximum fault current in amps a breaking device can break safely under
    prescribed conditions of use.
  * `Switch.ratedCurrent`: The maximum continuous current carrying capacity in amps governed by the device material
    and construction. The attribute shall be a
    positive value.
  * `Breaker.inTransitTime`: The transition time from open to close in seconds.

## [0.22.0] - 2022-10-21

### Breaking Changes

* Renamed `Equipment.currentFeederMRIDs` to `Equipment.currentContainerMRIDs`.

### New Features

* Added `LvFeeder`, an `EquipmentContainer` containing only LV `Equipment`.
* Added the following fields to `GetEquipmentForContainersRequest`:
  * `includeEnergizingContainers`: Specifies whether to include equipment from containers energizing the ones listed
    in
    `mridList`. This is of the enum type `IncludedEnergizingContainers`, which has three possible values:
    * `EXCLUDE_ENERGIZING_CONTAINERS`: No additional effect (default).
    * `INCLUDE_ENERGIZING_FEEDERS`: Include HV/MV feeders that power LV feeders listed in `mridList`.
    * `INCLUDE_ENERGIZING_SUBSTATIONS`: In addition to `INCLUDE_ENERGIZING_FEEDERS`, include substations that
      energize a HV/MV feeder listed in `mridList` or included via `INCLUDE_ENERGIZING_FEEDERS`.
  * `includeEnergizedContainers`: Specifies whether to include equipment from containers energized by the ones listed
    in
    `mridList`. This is of the enum type `IncludedEnergizedContainers`, which has three possible values:
    * `EXCLUDE_ENERGIZED_CONTAINERS`: No additional effect (default).
    * `INCLUDE_ENERGIZED_FEEDERS`: Include HV/MV feeders powered by substations listed in `mridList`.
    * `INCLUDE_ENERGIZED_LV_FEEDERS`: In addition to `INCLUDE_ENERGIZED_FEEDERS`, include LV feeders that
      are energizes by a HV/MV feeder listed in `mridList` or included via `INCLUDE_ENERGIZED_FEEDERS`.
