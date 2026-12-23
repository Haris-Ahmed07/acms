package com.example.fypfirebaseapp
    import android.content.Context
import android.os.Handler
import android.os.Looper
    import android.util.Log
    import androidx.compose.foundation.Image
    import androidx.compose.foundation.background
    import androidx.compose.foundation.border
    import androidx.compose.foundation.layout.Column
    import androidx.compose.foundation.layout.Row
    import androidx.compose.foundation.layout.Spacer
    import androidx.compose.foundation.layout.fillMaxSize
    import androidx.compose.foundation.layout.fillMaxWidth
    import androidx.compose.foundation.layout.height
    import androidx.compose.foundation.layout.padding
    import androidx.compose.foundation.layout.width
    import androidx.compose.material3.Text
    import androidx.compose.runtime.Composable
    import androidx.compose.runtime.LaunchedEffect
    import androidx.compose.runtime.getValue
    import androidx.compose.runtime.mutableStateOf
    import androidx.compose.runtime.remember
    import androidx.compose.runtime.setValue
    import androidx.compose.ui.Alignment
    import androidx.compose.ui.Modifier
    import androidx.compose.ui.graphics.Color
    import androidx.compose.ui.res.painterResource
    import androidx.compose.ui.unit.dp
    import androidx.navigation.NavController
    import androidx.compose.foundation.layout.*
    import androidx.compose.foundation.shape.RoundedCornerShape
    import androidx.compose.material.icons.Icons
    import androidx.compose.material.icons.filled.AccountCircle
    import androidx.compose.material.icons.filled.Menu
    import androidx.compose.material.icons.filled.Notifications
    import androidx.compose.material3.Button
    import androidx.compose.material3.ButtonDefaults
    import androidx.compose.material3.Card
    import androidx.compose.material3.CardDefaults
    import androidx.compose.material3.ExperimentalMaterial3Api
    import androidx.compose.material3.FloatingActionButton
    import androidx.compose.material3.Icon
    import androidx.compose.material3.IconButton
    import androidx.compose.material3.MaterialTheme
    import androidx.compose.material3.Scaffold
    import androidx.compose.material3.TopAppBar
    import androidx.compose.ui.layout.ContentScale
    import androidx.compose.ui.platform.LocalContext
    import androidx.compose.ui.text.font.FontWeight
    import androidx.compose.ui.tooling.preview.Preview
    import androidx.compose.ui.unit.sp
    import com.google.firebase.firestore.firestore
    import kotlinx.coroutines.delay
    import androidx.compose.animation.core.*
    import androidx.compose.foundation.background
    import androidx.compose.foundation.shape.CircleShape
    import androidx.compose.runtime.derivedStateOf
//    import androidx.compose.ui.Alignment
    import androidx.compose.ui.draw.alpha
    import androidx.compose.ui.zIndex
    import androidx.lifecycle.viewmodel.compose.viewModel
    import com.google.firebase.messaging.FirebaseMessaging
    import androidx.compose.foundation.BorderStroke
    import androidx.compose.foundation.rememberScrollState
    import androidx.compose.foundation.verticalScroll
    import androidx.compose.material3.ExtendedFloatingActionButton
    import androidx.compose.material3.TopAppBarDefaults
    import androidx.compose.ui.semantics.clearAndSetSemantics
    import androidx.compose.ui.semantics.semantics
    import com.example.fypfirebaseapp.ui.ProfileMenuCard
    import com.example.fypfirebaseapp.ui.ScreenPadding
    import com.example.fypfirebaseapp.ui.theme.StatusDisconnected
    import com.example.fypfirebaseapp.ui.theme.StatusHyperactive
    import com.example.fypfirebaseapp.ui.theme.StatusNormal
    import com.example.fypfirebaseapp.ui.theme.StatusWarning
    import java.time.Instant
    import java.time.LocalDateTime
    import java.time.ZoneOffset
    import androidx.compose.runtime.DisposableEffect
    import com.google.firebase.Timestamp
    import com.google.firebase.firestore.ListenerRegistration

    // Watch sends every ~3s; 10s tolerates one or two late readings without flicker
    private const val CONNECTION_TIMEOUT_MS = 10_000L
    private const val STATUS_CHECK_INTERVAL_MS = 1_000L
    // Small allowance for phone/server clock drift; anything further ahead is bad or legacy data
    private const val MAX_CLOCK_SKEW_MS = 5_000L

    private fun isFreshReading(readingTime: Long): Boolean {
        val age = System.currentTimeMillis() - readingTime
        return age in -MAX_CLOCK_SKEW_MS..CONNECTION_TIMEOUT_MS
    }

    // Reading timestamps may be ISO strings (with or without offset), Firestore Timestamps or numbers
    private fun parseTimestampMillis(value: Any?): Long? = when (value) {
        is Timestamp -> value.toDate().time
        is Number -> value.toLong()
        is String -> runCatching { Instant.parse(value).toEpochMilli() }
            .recoverCatching { java.time.OffsetDateTime.parse(value).toInstant().toEpochMilli() }
            // No offset means the backend wrote UTC
            .recoverCatching { LocalDateTime.parse(value).toInstant(ZoneOffset.UTC).toEpochMilli() }
            .getOrNull()
        else -> null
    }



    @OptIn(ExperimentalMaterial3Api::class)
    @Composable
    fun DashboardScreen(navController: NavController) {
        val db = com.google.firebase.Firebase.firestore
        var currentHeartRate by remember { mutableStateOf<Int?>(null) }
        var statusText by remember { mutableStateOf("Fetching...") }
        var statusColor by remember { mutableStateOf(StatusDisconnected) }
        var showProfileCard by remember { mutableStateOf(false) }

        val context = LocalContext.current
        val sharedPref = context.getSharedPreferences("loginSession", Context.MODE_PRIVATE)

        var username = sharedPref.getString("username", "User") ?: "User"
        var email = sharedPref.getString("email", "unknown@example.com") ?: "unknown@example.com"


        var watchConnected by remember { mutableStateOf(false) }
        // Time of the latest reading itself (not when the phone received it)
        var lastReadingTime by remember { mutableStateOf(0L) }

        fun markDisconnected() {
            watchConnected = false
            statusText = "Disconnected"
            statusColor = StatusDisconnected
            currentHeartRate = null
        }

        fun fetchLatestHeartRate(): ListenerRegistration {
            // Order by the server-set received_at; the string "timestamp" mixes old local and new UTC values
            return db.collection("${username}_sensor_data")
                .orderBy("received_at", com.google.firebase.firestore.Query.Direction.DESCENDING)
                .limit(1)
                .addSnapshotListener { snapshots, error ->
                    if (error != null || snapshots == null || snapshots.isEmpty) {
                        watchConnected = false
                        currentHeartRate = null
                        statusText = "No connection"
                        statusColor = StatusDisconnected
                        return@addSnapshotListener
                    }

                    val latestDoc = snapshots.documents.firstOrNull()
                    val latestData = latestDoc?.toObject(SensorData::class.java)
                    val hr = latestData?.heartRate
                    val readingTime = parseTimestampMillis(latestDoc?.get("received_at"))

                    // An old stored reading must not count as a live connection
                    if (hr != null && readingTime != null) {
                        lastReadingTime = readingTime
                        if (!isFreshReading(readingTime)) {
                            markDisconnected()
                            return@addSnapshotListener
                        }
                        watchConnected = true
                        currentHeartRate = hr

                        when {
                            hr < 90 -> {
                                statusText = "Normal"
                                statusColor = StatusNormal
                            }
                            hr in 90..110 -> {
                                statusText = "Warning: Monitor Closely"
                                statusColor = StatusWarning
                            }
                            hr > 110 -> {
                                statusText = "Hyperactive"
                                statusColor = StatusHyperactive
                            }
                        }
                    } else {
                        watchConnected = false
                        currentHeartRate = null
                        statusText = "No heart rate data"
                        statusColor = StatusDisconnected
                    }
                }
        }

        // Remove the listener when leaving the screen so it does not keep running
        DisposableEffect(username) {
            val registration = fetchLatestHeartRate()
            onDispose { registration.remove() }
        }

        LaunchedEffect(Unit) {
            FirebaseMessaging.getInstance().token.addOnCompleteListener { task ->
                if (task.isSuccessful) {
                    val token = task.result
                    Log.d("FCM", "Fetched token")
                    val sharedPref = context.getSharedPreferences("loginSession", Context.MODE_PRIVATE)
                    val username = sharedPref.getString("username", null)
                    if (username != null) {
                        MyFirebaseMessagingService.sendTokenToBackend(context, username, token) {
                            // Runs on a background thread: navigate on the main thread.
                            Handler(Looper.getMainLooper()).post {
                                navController.navigate("login") {
                                    popUpTo("login") { inclusive = true }
                                }
                            }
                        }
                    }
                } else {
                    Log.e("FCM", "Fetching FCM registration token failed", task.exception)
                }
            }

            // Re-check the reading's age on a timer so we turn Disconnected when data stops
            while (true) {
                if (!isFreshReading(lastReadingTime)) {
                    markDisconnected()
                }
                delay(STATUS_CHECK_INTERVAL_MS)
            }
        }






        // UI
        val displayColor = if (watchConnected) statusColor else StatusDisconnected
        Scaffold(
            containerColor = MaterialTheme.colorScheme.background,
            topBar = {
                TopAppBar(
                    title = { Text(text = "ACMS", style = MaterialTheme.typography.titleLarge) },
                    navigationIcon = {
                        IconButton(onClick = { /* Optional menu action */ }) {
                            Icon(Icons.Default.Menu, contentDescription = "Menu")
                        }
                    },
                    actions = {
                        Box {
                            IconButton(onClick = {
//                                viewModel.markAllAsRead(username) // Clear red dot
                                navController.navigate("notification")
                            }) {
                                Icon(Icons.Default.Notifications, contentDescription = "Notifications")
                            }

                            if (true
//                                showDot
                                ) {
                                Box(
                                    modifier = Modifier
                                        .size(10.dp)
                                        .background(MaterialTheme.colorScheme.error, shape = CircleShape)
                                        .align(Alignment.TopCenter).padding(top = 5.dp)
                                )
                            }
                        }
                        IconButton(onClick = { showProfileCard = !showProfileCard }) {
                            Icon(Icons.Default.AccountCircle, contentDescription = "Profile")
                        }
                    },
                    colors = TopAppBarDefaults.topAppBarColors(
                        containerColor = MaterialTheme.colorScheme.surface,
                        titleContentColor = MaterialTheme.colorScheme.onSurface,
                        navigationIconContentColor = MaterialTheme.colorScheme.onSurface,
                        actionIconContentColor = MaterialTheme.colorScheme.onSurface
                    )
                )
            },
            floatingActionButton = {
                ExtendedFloatingActionButton(
                    onClick = { navController.navigate("analysis") },
                    containerColor = MaterialTheme.colorScheme.primary,
                    contentColor = MaterialTheme.colorScheme.onPrimary,
                    icon = {
                        Image(
                            painter = painterResource(id = R.drawable.analyze1),
                            contentDescription = null,
                            modifier = Modifier.size(24.dp),
                            contentScale = ContentScale.Fit
                        )
                    },
                    text = { Text("Graphs", style = MaterialTheme.typography.labelLarge) }
                )
            }
        ) { innerPadding ->

            Box(modifier = Modifier.fillMaxSize().padding(innerPadding)) {
                // Pulse only while connected, so a steady grey dot reads as "no signal"
                val infiniteTransition = rememberInfiniteTransition(label = "connectionPulse")
                val pulse by infiniteTransition.animateFloat(
                    initialValue = 0.4f,
                    targetValue = 1f,
                    animationSpec = infiniteRepeatable(
                        animation = tween(durationMillis = 900, easing = LinearEasing),
                        repeatMode = RepeatMode.Reverse
                    ),
                    label = "connectionPulseAlpha"
                )

                Column(
                    modifier = Modifier
                        .fillMaxSize()
                        .verticalScroll(rememberScrollState())
                        .padding(ScreenPadding),
                    verticalArrangement = Arrangement.spacedBy(16.dp)
                ) {
                    // Connection card
                    DashboardCard {
                        Row(
                            modifier = Modifier
                                .fillMaxWidth()
                                .padding(16.dp)
                                .semantics(mergeDescendants = true) {},
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Box(
                                modifier = Modifier
                                    .size(12.dp)
                                    .alpha(if (watchConnected) pulse else 1f)
                                    .background(
                                        color = if (watchConnected) StatusNormal else StatusDisconnected,
                                        shape = CircleShape
                                    )
                            )
                            Spacer(modifier = Modifier.width(12.dp))
                            Column(modifier = Modifier.weight(1f)) {
                                Text(
                                    text = if (watchConnected) "Connected" else "Disconnected",
                                    style = MaterialTheme.typography.titleMedium,
                                    color = MaterialTheme.colorScheme.onSurface
                                )
                                Text(
                                    text = "Smart watch",
                                    style = MaterialTheme.typography.bodyMedium,
                                    color = MaterialTheme.colorScheme.onSurfaceVariant
                                )
                            }
                            Image(
                                painter = painterResource(id = R.drawable.watch),
                                contentDescription = "Watch",
                                modifier = Modifier.size(32.dp),
                                contentScale = ContentScale.Fit
                            )
                        }
                    }

                    // Heart rate card
                    DashboardCard {
                        Column(
                            modifier = Modifier.fillMaxWidth().padding(24.dp),
                            horizontalAlignment = Alignment.CenterHorizontally
                        ) {
                            Text(
                                text = "Heart rate",
                                style = MaterialTheme.typography.labelLarge,
                                color = MaterialTheme.colorScheme.onSurfaceVariant
                            )
                            Spacer(modifier = Modifier.height(8.dp))
                            Row(
                                verticalAlignment = Alignment.CenterVertically,
                                modifier = Modifier.semantics(mergeDescendants = true) {}
                            ) {
                                Image(
                                    painter = painterResource(id = R.drawable.heart),
                                    contentDescription = "Current Heart Rate",
                                    modifier = Modifier.size(56.dp),
                                    contentScale = ContentScale.Fit
                                )
                                Spacer(modifier = Modifier.width(16.dp))
                                Text(
                                    text = if (watchConnected) currentHeartRate?.toString() ?: "--" else "--",
                                    fontSize = 64.sp,
                                    fontWeight = FontWeight.Bold,
                                    color = MaterialTheme.colorScheme.onSurface
                                )
                                Spacer(modifier = Modifier.width(8.dp))
                                Text(
                                    text = "bpm",
                                    style = MaterialTheme.typography.titleMedium,
                                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                                    modifier = Modifier.padding(top = 24.dp)
                                )
                            }
                        }
                    }

                    // Status card, tinted by the current state
                    Card(
                        modifier = Modifier.fillMaxWidth(),
                        shape = MaterialTheme.shapes.large,
                        colors = CardDefaults.cardColors(containerColor = displayColor.copy(alpha = 0.12f)),
                        border = BorderStroke(1.dp, displayColor)
                    ) {
                        Row(
                            modifier = Modifier.fillMaxWidth().padding(16.dp),
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Column(modifier = Modifier.weight(1f)) {
                                Text(
                                    text = "Current status",
                                    style = MaterialTheme.typography.labelLarge,
                                    color = MaterialTheme.colorScheme.onSurfaceVariant
                                )
                                Spacer(modifier = Modifier.height(4.dp))
                                Text(
                                    text = if (watchConnected) statusText else "Watch Disconnected",
                                    style = MaterialTheme.typography.titleLarge,
                                    color = MaterialTheme.colorScheme.onSurface
                                )
                            }
                            Spacer(modifier = Modifier.width(16.dp))
                            HeartRateSignalBar(statusText)
                        }
                    }

                    // Keep clear of the floating button
                    Spacer(modifier = Modifier.height(72.dp))
                }

                if (showProfileCard) {
                    ProfileMenuCard(
                        username = username,
                        email = email,
                        onLogout = {
                            showProfileCard = false
                            with(sharedPref.edit()) {
                                clear()
                                apply()
                            }
                            navController.navigate("login") {
                                popUpTo("login") { inclusive = true }
                            }
                        },
                        modifier = Modifier
                            .align(Alignment.TopEnd)
                            .padding(top = 8.dp, end = ScreenPadding)
                            .width(250.dp)
                            .zIndex(1000f)
                    )
                }
            }
        }
    }

    @Composable
    private fun DashboardCard(content: @Composable ColumnScope.() -> Unit) {
        Card(
            modifier = Modifier.fillMaxWidth(),
            shape = MaterialTheme.shapes.large,
            colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
            border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant),
            content = content
        )
    }

    /** Three bars; the one matching the current state lights up in its status colour. */
    @Composable
    fun HeartRateSignalBar(statusText: String) {
        val inactive = MaterialTheme.colorScheme.outlineVariant
        val greenColor = if (statusText == "Normal") StatusNormal else inactive
        val yellowColor = if (statusText == "Warning: Monitor Closely") StatusWarning else inactive
        val redColor = if (statusText == "Hyperactive") StatusHyperactive else inactive

        Row(
            horizontalArrangement = Arrangement.spacedBy(4.dp),
            verticalAlignment = Alignment.Bottom,
            modifier = Modifier.clearAndSetSemantics {}
        ) {
            listOf(greenColor to 20.dp, yellowColor to 36.dp, redColor to 52.dp).forEach { (color, barHeight) ->
                Box(
                    modifier = Modifier
                        .width(12.dp)
                        .height(barHeight)
                        .background(color, shape = RoundedCornerShape(4.dp))
                )
            }
        }
    }
