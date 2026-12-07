/*
 * Copyright 2026 Zeppelin Bend Pty Ltd
 *
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

package com.zepben.profilemanager.exporters.diagrams.layout

/**
 * The font the diagram tests measure and render with, resolved against the fonts installed on this machine.
 *
 * Arial is on Windows and macOS, Liberation Sans is its metric compatible stand-in on most Linux distributions, and
 * SansSerif is a logical font every JVM provides, so something always resolves and no fallback warning is raised.
 */
val testFont: ResolvedFont = FontStack.parse(listOf("Arial", "Helvetica", "Liberation Sans", "DejaVu Sans", "SansSerif")).resolve()
