package com.example.acmsconnectapp.ui.theme

import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Shapes
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.unit.dp

// Light only: status colours and brand tints are designed for a light surface
private val LightColorScheme = lightColorScheme(
    primary = BrandTeal,
    onPrimary = AppSurface,
    primaryContainer = BrandTealLight,
    onPrimaryContainer = BrandTealDark,
    secondary = BrandTealDark,
    onSecondary = AppSurface,
    tertiary = BrandTealDark,
    background = AppBackground,
    onBackground = TextPrimary,
    surface = AppSurface,
    onSurface = TextPrimary,
    surfaceVariant = BrandTealLight,
    onSurfaceVariant = TextMuted,
    outline = StatusDisconnected,
    outlineVariant = BorderLight,
    error = StatusHyperactive,
    onError = AppSurface
)

private val AppShapes = Shapes(
    small = RoundedCornerShape(8.dp),
    medium = RoundedCornerShape(12.dp),
    large = RoundedCornerShape(16.dp)
)

@Composable
fun ACMSConnectAppTheme(content: @Composable () -> Unit) {
    MaterialTheme(
        colorScheme = LightColorScheme,
        typography = Typography,
        shapes = AppShapes,
        content = content
    )
}
