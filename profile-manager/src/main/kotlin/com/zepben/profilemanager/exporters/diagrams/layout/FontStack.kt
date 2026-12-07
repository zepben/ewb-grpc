/*
 * Copyright 2026 Zeppelin Bend Pty Ltd
 *
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

package com.zepben.profilemanager.exporters.diagrams.layout

import java.awt.Font
import java.awt.GraphicsEnvironment

/**
 * An ordered list of preferred font families, most preferred first, like a CSS `font-family` value.
 *
 * Call [resolve] once, as early as possible, and give the result to both the [TextMeasurer] and the SVG renderer so the
 * font text is measured with is the font the SVG asks for first.
 */
class FontStack(val families: List<String>) {

    init {
        require(families.isNotEmpty()) { "A font stack needs at least one font family." }
    }

    /**
     * Pick the first family in the stack that is installed.
     *
     * @param available The font families installed on the system. Matched ignoring case.
     */
    fun resolve(available: Set<String> = systemFontFamilies()): ResolvedFont {
        val installed = available.associateBy { it.lowercase() }
        val match = families.firstNotNullOfOrNull { installed[it.lowercase()] }
        return if (match != null)
            ResolvedFont(match, listOf(match) + families.filter { !it.equals(match, ignoreCase = true) }, isFallback = false)
        else
            ResolvedFont(Font.SANS_SERIF, families, isFallback = true)
    }

    companion object {

        val DEFAULT = listOf("DejaVu Sans", "Verdana", "Arial")

        /** Parse a list of families, most preferred first. Whitespace and quotes around names are ignored, as are empty names. */
        fun parse(values: List<String>): FontStack =
            FontStack(values.map { it.trim().trim('\'', '"').trim() }.filter { it.isNotEmpty() })

        fun systemFontFamilies(): Set<String> {
            // Only fonts are needed, so AWT mustn't try to open a display. This has to be set before AWT is first used.
            System.setProperty("java.awt.headless", "true")
            return GraphicsEnvironment.getLocalGraphicsEnvironment().availableFontFamilyNames.toSet()
        }

    }

}

/**
 * A [FontStack] resolved against the installed fonts.
 *
 * @property family The font to measure text with, which is also the first family of the rendered CSS. When
 *   [isFallback], the JVM's logical sans-serif font, which isn't something a browser can be asked for.
 * @property stack The families to render with, in order, starting with [family] unless [isFallback].
 * @property isFallback True if none of the requested families are installed.
 */
class ResolvedFont(val family: String, val stack: List<String>, val isFallback: Boolean) {

    /** The value of a CSS `font-family` property: the [stack], then the generic `sans-serif`. */
    fun cssValue(): String =
        (stack + GENERIC_SANS)
            .distinctBy { it.lowercase() }
            .joinToString(", ") { if (it.lowercase() in GENERIC_FAMILIES) it.lowercase() else "'${it.replace("'", "")}'" }

    companion object {

        private const val GENERIC_SANS = "sans-serif"
        private val GENERIC_FAMILIES = setOf("serif", GENERIC_SANS, "monospace", "cursive", "fantasy", "system-ui")

    }

}
