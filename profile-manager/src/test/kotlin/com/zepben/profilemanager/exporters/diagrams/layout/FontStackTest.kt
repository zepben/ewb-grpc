/*
 * Copyright 2026 Zeppelin Bend Pty Ltd
 *
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

package com.zepben.profilemanager.exporters.diagrams.layout

import com.zepben.profilemanager.exporters.diagrams.render.SvgRenderer
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFailsWith
import kotlin.test.assertFalse
import kotlin.test.assertTrue

class FontStackTest {

    @Test
    fun `parses a list, ignoring quotes, whitespace and empty entries`() {
        assertEquals(listOf("DejaVu Sans", "Verdana", "Arial"), FontStack.parse(listOf(" 'DejaVu Sans' ", "\"Verdana\"", "", " Arial ")).families)
    }

    @Test
    fun `an empty stack is rejected`() {
        assertFailsWith<IllegalArgumentException> { FontStack.parse(listOf(" ", "")) }
    }

    @Test
    fun `resolves to the first installed family, skipping missing ones`() {
        val font = FontStack.parse(listOf("Missing", "Verdana", "Arial")).resolve(setOf("Arial", "Verdana"))

        assertEquals("Verdana", font.family)
        assertFalse(font.isFallback)
        assertEquals(listOf("Verdana", "Missing", "Arial"), font.stack)
    }

    @Test
    fun `matches installed families ignoring case, using the installed spelling`() {
        assertEquals("DejaVu Sans", FontStack.parse(listOf("dejavu sans")).resolve(setOf("DejaVu Sans")).family)
    }

    @Test
    fun `falls back to the JVM sans serif font when nothing is installed`() {
        val font = FontStack.parse(listOf("Missing", "Absent")).resolve(emptySet())

        assertTrue(font.isFallback)
        assertEquals(java.awt.Font.SANS_SERIF, font.family)
        assertEquals("'Missing', 'Absent', sans-serif", font.cssValue())
    }

    @Test
    fun `css starts with the resolved family, followed by the rest of the stack and a generic family`() {
        val font = FontStack.parse(listOf("Missing", "Verdana", "Arial", "sans-serif")).resolve(setOf("Arial", "Verdana"))

        assertEquals("'Verdana', 'Missing', 'Arial', sans-serif", font.cssValue())
    }

    @Test
    fun `the rendered svg asks first for the font the text was measured with`() {
        val font = FontStack.parse(listOf("Missing", "Verdana", "Arial")).resolve(setOf("Arial", "Verdana"))

        val svg = SvgRenderer(font).render(DiagramLayout(emptyList(), emptyList(), 10.0, 10.0))

        assertTrue(svg.contains("font-family: 'Verdana', 'Missing', 'Arial', sans-serif;"), svg)
    }

}
