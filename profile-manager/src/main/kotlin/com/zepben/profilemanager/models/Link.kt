package com.zepben.profilemanager.models

import kotlinx.serialization.Serializable

@Serializable
data class Link(
    val source: String,
    val target: String,
    val since: String? = null,
    val isZbex: Boolean = false,
    val sourceCardinality: String? = null,
    val sourceName: String? = null,
    val sourceDescription: String? = null,
    val targetCardinality: String? = null,
    val targetName: String? = null,
    val targetDescription: String? = null,
) {

    fun swap(): Link {
        return Link(
            source = this.target,
            target = this.source,
            since = this.since,
            isZbex = this.isZbex,
            sourceCardinality = this.targetCardinality,
            sourceName = this.targetName,
            sourceDescription = this.targetDescription,
            targetCardinality = this.sourceCardinality,
            targetName = this.sourceName,
            targetDescription = this.sourceDescription
        )
    }
}
