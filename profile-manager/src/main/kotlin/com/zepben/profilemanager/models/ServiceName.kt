/*
 * Copyright 2026 Zeppelin Bend Pty Ltd
 *
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

package com.zepben.profilemanager.models

//
// NOTE: The enum values themselves are used by the schema import via reflection. The suppression
//       is on each value instead of the class to allow us to see if the enum is being used.
//
enum class ServiceName {
    @Suppress("unused")
    Customer,
    @Suppress("unused")
    Diagram,
    @Suppress("unused")
    Network,
    @Suppress("unused")
    Variant,

    // Inline is used to indicate the leaf class is not added directly to a service, but is instead inlined into other classes.
    @Suppress("unused")
    Inline,
}
