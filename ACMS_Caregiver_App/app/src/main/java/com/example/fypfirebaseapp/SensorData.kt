package com.example.fypfirebaseapp

data class SensorData(
    val accelerometer: List<Double> = listOf(),
    val heartRate: Int = 0,
    val timestamp: String = "",
    val userId: String = ""
)