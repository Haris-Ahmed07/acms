package com.example.acmsconnectapp.ui.theme

import androidx.compose.material3.Typography
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.sp

private fun style(weight: FontWeight, size: Int, line: Int, spacing: Double = 0.0) = TextStyle(
    fontFamily = FontFamily.Default,
    fontWeight = weight,
    fontSize = size.sp,
    lineHeight = line.sp,
    letterSpacing = spacing.sp
)

// Hierarchy: title (screen / card headings), body (content), label (chips, buttons, captions)
val Typography = Typography(
    headlineMedium = style(FontWeight.Bold, 28, 36),
    titleLarge = style(FontWeight.Bold, 22, 28),
    titleMedium = style(FontWeight.SemiBold, 16, 24, 0.1),
    bodyLarge = style(FontWeight.Normal, 16, 24, 0.2),
    bodyMedium = style(FontWeight.Normal, 14, 20, 0.2),
    labelLarge = style(FontWeight.SemiBold, 14, 20, 0.1),
    labelMedium = style(FontWeight.Medium, 12, 16, 0.3),
    labelSmall = style(FontWeight.Medium, 12, 16, 0.3)
)
