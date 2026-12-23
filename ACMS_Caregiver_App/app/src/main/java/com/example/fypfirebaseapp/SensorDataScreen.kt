package com.example.fypfirebaseapp
import android.content.Context
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Image
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.Card
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FloatingActionButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import com.example.fypfirebaseapp.ui.ScreenPadding
import com.example.fypfirebaseapp.ui.StateMessage
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.unit.dp
import androidx.navigation.NavController
import com.google.firebase.firestore.ListenerRegistration
import com.google.firebase.firestore.ktx.firestore
import com.google.firebase.ktx.Firebase
import androidx.compose.foundation.layout.*
import androidx.compose.material.ExperimentalMaterialApi
import androidx.compose.material.pullrefresh.PullRefreshIndicator
import androidx.compose.material.pullrefresh.pullRefresh
import androidx.compose.material.pullrefresh.rememberPullRefreshState
import androidx.compose.material3.CardDefaults
import androidx.compose.ui.platform.LocalContext

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun SensorDataScreen(navController: NavController) {
    var sensorDataList by remember { mutableStateOf(listOf<SensorData>()) }
    var isLoading by remember { mutableStateOf(true) }
    var errorMessage by remember { mutableStateOf<String?>(null) }

    val context = LocalContext.current
    val sharedPref = context.getSharedPreferences("loginSession", Context.MODE_PRIVATE)
    val username = sharedPref.getString("username", "User") ?: "User"

    val db = Firebase.firestore

    fun observeSensorData(): ListenerRegistration {
        return db.collection("${username}_sensor_data")
            .orderBy("timestamp", com.google.firebase.firestore.Query.Direction.DESCENDING)
            .limit(50)
            .addSnapshotListener { snapshots, error ->
                if (error != null) {
                    errorMessage = "Error: ${error.message}"
                    isLoading = false
                    return@addSnapshotListener
                }

                if (snapshots != null && !snapshots.isEmpty) {
                    sensorDataList = snapshots.documents
                        .mapNotNull { it.toObject(SensorData::class.java) }
                    errorMessage = null
                } else {
                    sensorDataList = emptyList()
                    errorMessage = "No data found"
                }

                isLoading = false
            }
    }

    // Remove the listener when leaving the screen so it does not keep running
    DisposableEffect(username) {
        val registration = observeSensorData()
        onDispose { registration.remove() }
    }

    Scaffold(
        containerColor = MaterialTheme.colorScheme.background,
        content = { paddingValues ->
            Box(
                modifier = Modifier
                    .fillMaxSize()
                    .padding(paddingValues)
            ) {
                when {
                    isLoading -> CircularProgressIndicator(modifier = Modifier.align(Alignment.Center))
                    sensorDataList.isEmpty() -> StateMessage(
                        title = errorMessage ?: "No data found",
                        detail = "Readings from the watch will appear here.",
                        isError = errorMessage?.startsWith("Error") == true,
                        modifier = Modifier.align(Alignment.Center)
                    )
                    else -> LazyColumn(
                        contentPadding = PaddingValues(vertical = ScreenPadding),
                        verticalArrangement = Arrangement.spacedBy(12.dp)
                    ) {
                        items(sensorDataList) { sensorData -> SensorReadingCard(sensorData) }
                    }
                }
            }
        }
    )
}

@Composable
private fun SensorReadingCard(sensorData: SensorData) {
    Card(
        modifier = Modifier.fillMaxWidth(),
        shape = MaterialTheme.shapes.large,
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
        border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant)
    ) {
        Column(modifier = Modifier.padding(ScreenPadding)) {
            Row(verticalAlignment = Alignment.Bottom) {
                Text(
                    text = "${sensorData.heartRate}",
                    style = MaterialTheme.typography.headlineMedium,
                    color = MaterialTheme.colorScheme.onSurface
                )
                Spacer(modifier = Modifier.width(4.dp))
                Text(
                    text = "bpm",
                    style = MaterialTheme.typography.bodyMedium,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    modifier = Modifier.padding(bottom = 4.dp)
                )
            }

            Spacer(modifier = Modifier.height(12.dp))

            if (sensorData.accelerometer.size >= 3) {
                Row(modifier = Modifier.fillMaxWidth()) {
                    listOf("X-axis", "Y-axis", "Z-axis").forEachIndexed { index, axis ->
                        Column(modifier = Modifier.weight(1f)) {
                            Text(axis, style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
                            Text("%.2f g".format(sensorData.accelerometer[index]), style = MaterialTheme.typography.bodyLarge)
                        }
                    }
                }
            } else {
                Text(
                    text = "Accelerometer: ${sensorData.accelerometer}",
                    style = MaterialTheme.typography.bodyMedium,
                    color = MaterialTheme.colorScheme.onSurfaceVariant
                )
            }

            HorizontalDivider(
                modifier = Modifier.padding(vertical = 12.dp),
                color = MaterialTheme.colorScheme.outlineVariant
            )

            Text(
                text = "Recorded: ${sensorData.timestamp}",
                style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.onSurfaceVariant
            )
            Text(
                text = "User ID: ${sensorData.userId}",
                style = MaterialTheme.typography.labelMedium,
                color = MaterialTheme.colorScheme.onSurfaceVariant
            )
        }
    }
}
