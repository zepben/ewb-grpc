package com.zepben.profilemanager.models

import kotlinx.serialization.Serializable

@Serializable
// NOTE: All attributes, except enum values, should have a defined type. 
data class Attribute(
    val name: String,
    val since: String? = null,
    val isZbex: Boolean = false,
    val type: String? = null,
    val nullable: Boolean? = null,
    val description: String? = null,
)
