package com.example.fypfirebaseapp
import android.content.Context
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.List
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.FloatingActionButton
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.toArgb
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.navigation.NavController
import com.example.fypfirebaseapp.ui.ScreenPadding
import com.example.fypfirebaseapp.ui.StateMessage
import com.example.fypfirebaseapp.ui.theme.StatusWarning
import com.github.mikephil.charting.charts.LineChart
import com.github.mikephil.charting.components.XAxis
import com.github.mikephil.charting.data.Entry
import com.github.mikephil.charting.data.LineData
import com.github.mikephil.charting.data.LineDataSet
import com.github.mikephil.charting.formatter.ValueFormatter
import com.github.mikephil.charting.interfaces.datasets.ILineDataSet
import com.google.firebase.firestore.ktx.firestore
import com.google.firebase.ktx.Firebase
import com.google.accompanist.swiperefresh.SwipeRefresh
import com.google.accompanist.swiperefresh.rememberSwipeRefreshState
import com.google.firebase.firestore.ListenerRegistration
import kotlinx.coroutines.delay

@Composable
fun SensorDataGraphScreen(navController: NavController) {
    val db = Firebase.firestore
    var sensorDataList by remember { mutableStateOf(emptyList<SensorData>()) }
    var errorMessage by remember { mutableStateOf<String?>(null) }
    var isRefreshing by remember { mutableStateOf(false) }

    val context = LocalContext.current
    val sharedPref = context.getSharedPreferences("loginSession", Context.MODE_PRIVATE)

    var username = sharedPref.getString("username", "User") ?: "User"

    // Keep one listener at a time: manual refresh replaces it instead of stacking another
    val registrationHolder = remember { arrayOfNulls<ListenerRegistration>(1) }

    fun fetchData() {
        registrationHolder[0]?.remove()
        registrationHolder[0] = db.collection("${username}_sensor_data")
            .orderBy("timestamp", com.google.firebase.firestore.Query.Direction.DESCENDING)
            .limit(50)
            .addSnapshotListener { snapshots, error ->
                if (error != null) {
                    errorMessage = "Error: ${error.message}"
                    isRefreshing = false
                    return@addSnapshotListener
                }

                if (snapshots != null && !snapshots.isEmpty) {
                    sensorDataList = snapshots.documents
                        .mapNotNull { it.toObject(SensorData::class.java) }
                        .reversed() // show oldest first
                    errorMessage = null
                } else {
                    sensorDataList = emptyList()
                    errorMessage = "No data found"
                }

                isRefreshing = false
            }
    }

    fun fetchDataManually() {
        isRefreshing = true
        fetchData()
    }

    // Initial + every 1 minute auto-refresh
    DisposableEffect(username) {
        fetchData()
        onDispose { registrationHolder[0]?.remove() }
    }

    Scaffold(
        containerColor = MaterialTheme.colorScheme.background
    ) { paddingValues ->
        SwipeRefresh(
            state = rememberSwipeRefreshState(isRefreshing),
            onRefresh = { fetchDataManually() },
            modifier = Modifier.padding(paddingValues)
        ) {
            Column(
                modifier = Modifier
                    .fillMaxSize()
                    .verticalScroll(rememberScrollState())
                    .padding(vertical = ScreenPadding),
                verticalArrangement = Arrangement.spacedBy(16.dp)
            ) {
                ChartCard(title = "Heart Rate Trend") {
                    if (errorMessage != null) {
                        ErrorMessage(errorMessage!!)
                    } else if (sensorDataList.isNotEmpty()) {
                        HeartRateLineChart(sensorDataList)
                    } else {
                        LoadingIndicator()
                    }
                }

                ChartCard(title = "Accelerometer Live Data") {
                    if (errorMessage != null) {
                        ErrorMessage(errorMessage!!)
                    } else if (sensorDataList.isNotEmpty()) {
                        AccelerometerLiveChart(sensorDataList)
                    } else {
                        LoadingIndicator()
                    }
                }
            }
        }
    }
}

@Composable
private fun ChartCard(title: String, content: @Composable () -> Unit) {
    Card(
        modifier = Modifier.fillMaxWidth(),
        shape = MaterialTheme.shapes.large,
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
        border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant)
    ) {
        Column(modifier = Modifier.padding(ScreenPadding)) {
            Text(title, style = MaterialTheme.typography.titleMedium, color = MaterialTheme.colorScheme.onSurface)
            Spacer(modifier = Modifier.height(12.dp))
            content()
        }
    }
}

@Composable
fun ErrorMessage(message: String) {
    // "No data found" is an empty state, anything else is a real error
    StateMessage(
        title = message,
        detail = if (message.startsWith("Error")) "Pull down to try again." else "Readings from the watch will appear here.",
        isError = message.startsWith("Error")
    )
}

@Composable
fun LoadingIndicator() {
    Box(
        modifier = Modifier
            .fillMaxWidth()
            .height(100.dp),
        contentAlignment = Alignment.Center
    ) {
        CircularProgressIndicator()
    }
}

/** Shared look for the MPAndroidChart axes so every chart matches the theme. */
private fun LineChart.applyThemeStyle(textColor: Int, gridColor: Int) {
    description.isEnabled = false
    legend.isEnabled = false
    axisRight.isEnabled = false
    setNoDataText("No readings yet")
    setNoDataTextColor(textColor)
    xAxis.apply {
        position = XAxis.XAxisPosition.BOTTOM
        setDrawGridLines(false)
        this.textColor = textColor
        axisLineColor = gridColor
        textSize = 12f
        granularity = 1f
        isGranularityEnabled = true
        valueFormatter = object : ValueFormatter() {
            override fun getFormattedValue(value: Float): String = value.toInt().toString()
        }
    }
    axisLeft.apply {
        setDrawGridLines(true)
        this.textColor = textColor
        this.gridColor = gridColor
        axisLineColor = gridColor
        textSize = 12f
    }
}

@Composable
fun HeartRateLineChart(sensorDataList: List<SensorData>) {
    val textColor = MaterialTheme.colorScheme.onSurfaceVariant.toArgb()
    val gridColor = MaterialTheme.colorScheme.outlineVariant.toArgb()
    val lineColor = MaterialTheme.colorScheme.primary.toArgb()
    AndroidView(
        modifier = Modifier
            .fillMaxWidth()
            .height(250.dp),
        factory = { context ->
            LineChart(context).apply {
                setTouchEnabled(true)
                setPinchZoom(true)
                isDragEnabled = true
                setScaleEnabled(true)
                applyThemeStyle(textColor, gridColor)
            }
        },
        update = { chart ->
            if (sensorDataList.isNotEmpty()) {
                val entries = sensorDataList.mapIndexed { index, data ->
                    Entry(index.toFloat(), data.heartRate?.toFloat() ?: 0f) // Handle null safety
                }

                val dataSet = LineDataSet(entries, "Heart Rate (bpm)").apply {
                    color = lineColor
                    valueTextSize = 12f
                    setDrawCircles(false)
                    setDrawValues(false)
                    lineWidth = 2f
                    setDrawFilled(true)
                    mode = LineDataSet.Mode.CUBIC_BEZIER // Smooth curved lines
                    fillColor = lineColor
                    fillAlpha = 50
                }

                chart.data = LineData(dataSet)
                chart.invalidate() // Refresh chart
            }
        }
    )
}

@Composable
fun AccelerometerLiveChart(sensorDataList: List<SensorData>) {
    Column(modifier = Modifier.fillMaxWidth()) {

        Row(
            modifier = Modifier
                .fillMaxWidth()
                .height(480.dp)
        ) {
            Column(
                modifier = Modifier
                    .width(56.dp)
                    .fillMaxHeight(),
                verticalArrangement = Arrangement.SpaceEvenly,
                horizontalAlignment = Alignment.CenterHorizontally
            ) {
                listOf("X-Axis", "Y-Axis", "Z-Axis").forEach { label ->
                    Text(
                        text = label,
                        style = MaterialTheme.typography.labelMedium,
                        color = MaterialTheme.colorScheme.onSurfaceVariant
                    )
                }
            }

            Column(
                modifier = Modifier
                    .weight(1f)
                    .fillMaxHeight()
            ) {
                SensorLineChart(sensorDataList, colorX = MaterialTheme.colorScheme.primary, showX = true)
                SensorLineChart(sensorDataList, colorY = StatusWarning, showY = true)
                SensorLineChart(sensorDataList, colorZ = MaterialTheme.colorScheme.onSurfaceVariant, showZ = true)
            }
        }
    }
}


@Composable
fun SensorLineChart(
    sensorDataList: List<SensorData>,
    colorX: Color = Color.Transparent,
    colorY: Color = Color.Transparent,
    colorZ: Color = Color.Transparent,
    showX: Boolean = false,
    showY: Boolean = false,
    showZ: Boolean = false
) {
    val textColor = MaterialTheme.colorScheme.onSurfaceVariant.toArgb()
    val gridColor = MaterialTheme.colorScheme.outlineVariant.toArgb()
    AndroidView(
        modifier = Modifier
            .fillMaxWidth()
            .height(160.dp),
        factory = { context ->
            LineChart(context).apply {
                setTouchEnabled(true)
                setPinchZoom(true)
                setDrawGridBackground(false)
                applyThemeStyle(textColor, gridColor)
                axisLeft.apply {
                    axisMinimum = -50f
                    axisMaximum = 150f
                }
            }
        },
        update = { chart ->
            if (sensorDataList.isEmpty()) return@AndroidView

            val maxTime = sensorDataList.size.toFloat()
            val minTime = if (maxTime > 100) maxTime - 100 else 0f
            val adjustedMaxTime = maxTime + 10f // Extra space on the right

            val entriesX = mutableListOf<Entry>()
            val entriesY = mutableListOf<Entry>()
            val entriesZ = mutableListOf<Entry>()

            sensorDataList.forEachIndexed { index, data ->
                data.accelerometer.getOrNull(0)?.toFloat()?.let { entriesX.add(Entry(index.toFloat(), it)) }
                data.accelerometer.getOrNull(1)?.toFloat()?.let { entriesY.add(Entry(index.toFloat(), it)) }
                data.accelerometer.getOrNull(2)?.toFloat()?.let { entriesZ.add(Entry(index.toFloat(), it)) }
            }

            val dataSets = mutableListOf<ILineDataSet>()

            if (showX && entriesX.isNotEmpty()) {
                dataSets.add(LineDataSet(entriesX, "X-Axis").apply {
                    color = colorX.toArgb()
                    setDrawCircles(false)
                    lineWidth = 2f
                    valueTextSize = 0f
                    mode = LineDataSet.Mode.CUBIC_BEZIER
                })
            }
            if (showY && entriesY.isNotEmpty()) {
                dataSets.add(LineDataSet(entriesY, "Y-Axis").apply {
                    color = colorY.toArgb()
                    setDrawCircles(false)
                    lineWidth = 2f
                    valueTextSize = 0f
                    mode = LineDataSet.Mode.CUBIC_BEZIER
                })
            }
            if (showZ && entriesZ.isNotEmpty()) {
                dataSets.add(LineDataSet(entriesZ, "Z-Axis").apply {
                    color = colorZ.toArgb()
                    setDrawCircles(false)
                    lineWidth = 2f
                    valueTextSize = 0f
                    mode = LineDataSet.Mode.CUBIC_BEZIER
                })
            }

            chart.data = LineData(dataSets)
            chart.xAxis.axisMinimum = minTime
            chart.xAxis.axisMaximum = adjustedMaxTime
            chart.invalidate() // Refresh the chart
        }
    )
}