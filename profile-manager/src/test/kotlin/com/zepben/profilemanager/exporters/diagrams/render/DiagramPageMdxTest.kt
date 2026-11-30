/*
 * Copyright 2026 Zeppelin Bend Pty Ltd
 *
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

package com.zepben.profilemanager.exporters.diagrams.render

import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertTrue

class DiagramPageMdxTest {

    @Test
    fun `the title is quoted so YAML syntax in the diagram name stays part of it`() {
        val page = diagramPageMdx("13-Wires: Generation, Line", slug = "13-WiresGenerationLine", svgPath = "./13-WiresGenerationLine.svg")

        assertTrue(page.startsWith("---\ntitle: \"13-Wires: Generation, Line 🔹\"\n"), page)
    }

    @Test
    fun `backslashes and double quotes are escaped in double-quoted YAML`() {
        assertEquals("""""""", yamlDoubleQuoted(""))
        assertEquals(""""a \"b\" \\ c"""", yamlDoubleQuoted("""a "b" \ c"""))
    }

}
