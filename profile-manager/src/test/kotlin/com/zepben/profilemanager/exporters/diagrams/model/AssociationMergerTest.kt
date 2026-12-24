/*
 * Copyright 2026 Zeppelin Bend Pty Ltd
 *
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

package com.zepben.profilemanager.exporters.diagrams.model

import com.zepben.profilemanager.importers.YamlFileSystem
import com.zepben.profilemanager.models.Class
import com.zepben.profilemanager.models.Link
import java.io.File
import kotlin.test.Test
import kotlin.test.assertEquals

class AssociationMergerTest {

    @Test
    fun `merging fills in the missing end of a one sided copy`() {
        val full = Link(
            source = "A",
            target = "B",
            sourceCardinality = "0..1",
            sourceName = "a",
            sourceDescription = null,
            targetCardinality = "0..*",
            targetName = "bs",
            targetDescription = null
        )
        val oneSided = Link(source = "B", target = "A", targetCardinality = "0..1", targetName = "a")

        assertEquals(listOf(full), AssociationMerger.merge(listOf(oneSided, full)))
    }

    @Test
    fun `copies are paired even when the files disagree on role names`() {
        // As recorded in Equipment.yaml and EquipmentContainer.yaml.
        val fromEquipment = listOf(
            Link(
                source = "Equipment",
                target = "EquipmentContainer",
                sourceCardinality = "0..*",
                sourceName = "equipment",
                sourceDescription = null,
                targetCardinality = "0..1",
                targetName = "containers",
                targetDescription = null
            ),
            Link(
                source = "Equipment",
                target = "EquipmentContainer",
                sourceCardinality = "0..*",
                sourceName = "equipment",
                sourceDescription = null,
                targetCardinality = "0..1",
                targetName = "currentContainers",
                targetDescription = null
            ),
        )
        val fromContainer = listOf(
            Link(
                source = "EquipmentContainer",
                target = "Equipment",
                sourceCardinality = "0..1",
                sourceName = "equipmentContainer",
                sourceDescription = null,
                targetCardinality = "0..*",
                targetName = "equipment",
                targetDescription = null
            ),
            Link(
                source = "EquipmentContainer",
                target = "Equipment",
                sourceCardinality = "0..1",
                sourceName = "equipmentContainer",
                sourceDescription = null,
                targetCardinality = "0..*",
                targetName = "currentEquipment",
                targetDescription = null
            ),
        )

        val merged = AssociationMerger.merge(fromEquipment + fromContainer)

        // Each end is named by the class that owns it: the normal and current containers each pair with their equipment.
        assertEquals(
            setOf("+equipment 0..*" to "+containers 0..1", "+currentEquipment 0..*" to "+currentContainers 0..1"),
            merged.map { it.labels() }.map { if (merged.first().source == "Equipment") it.source to it.target else it.target to it.source }.toSet(),
        )
    }

    @Test
    fun `copies with nothing in common are not paired`() {
        val a = Link(
            source = "A",
            target = "B",
            sourceCardinality = "0..1",
            sourceName = "parent",
            sourceDescription = null,
            targetCardinality = "0..*",
            targetName = "children",
            targetDescription = null
        )
        val b = Link(
            source = "B",
            target = "A",
            sourceCardinality = "1",
            sourceName = "owner",
            sourceDescription = null,
            targetCardinality = "1..*",
            targetName = "items",
            targetDescription = null
        )

        assertEquals(2, AssociationMerger.merge(listOf(a, b)).size)
    }

    @Test
    fun `owners cardinality wins when copies with matching names disagree`() {
        // As recorded in Feeder.yaml and LvFeeder.yaml: Feeder.yaml guesses 0..1 for the end LvFeeder owns as 0..*.
        val fromFeeder = Link(
            source = "Feeder",
            target = "LvFeeder",
            sourceCardinality = "0..1",
            sourceName = "normalEnergizingFeeders",
            sourceDescription = null,
            targetCardinality = "0..*",
            targetName = "normalEnergizedLvFeeders",
            targetDescription = null
        )
        val fromLvFeeder = Link(
            source = "LvFeeder",
            target = "Feeder",
            sourceCardinality = "0..*",
            sourceName = "normalEnergizedLvFeeders",
            sourceDescription = null,
            targetCardinality = "0..*",
            targetName = "normalEnergizingFeeders",
            targetDescription = null
        )

        val merged = AssociationMerger.merge(listOf(fromFeeder, fromLvFeeder)).single()

        assertEquals(AssociationLabels("+normalEnergizingFeeders 0..*", "+normalEnergizedLvFeeders 0..*"), merged.labels())
    }

    @Test
    fun `distinct associations between the same classes are kept`() {
        val first = Link(
            source = "A",
            target = "B",
            sourceCardinality = "0..1",
            sourceName = "a",
            sourceDescription = null,
            targetCardinality = "0..*",
            targetName = "bs",
            targetDescription = null
        )
        val second = Link(
            source = "A",
            target = "B",
            sourceCardinality = "0..1",
            sourceName = "otherA",
            sourceDescription = null,
            targetCardinality = "0..*",
            targetName = "otherBs",
            targetDescription = null
        )

        assertEquals(2, AssociationMerger.merge(listOf(first, second, second.swap())).size)
    }

    @Test
    fun `each association between two classes in the ewb spec is drawn once`() {
        val classes = mutableListOf<Class>().also { list ->
            YamlFileSystem(File("../spec")).import("ewb").iterate(classCallback = { list += it })
        }
        val links = classes.flatMap { it.associations() }.filter { it.source != it.target }

        links.groupBy { setOf(it.source, it.target) }.forEach { (pair, group) ->
            val (a, b) = pair.toList()
            val expected = maxOf(group.count { it.source == a }, group.count { it.source == b })
            val merged = AssociationMerger.merge(group)

            if (System.getenv("PRINT_MERGES") != null && group.size > expected)
                println("$a <-> $b: " + merged.joinToString { "${it.source}[${it.labels().source}] - ${it.target}[${it.labels().target}]" })

            assertEquals(expected, merged.size, "Associations between $a and $b: $merged")
        }
    }

}
