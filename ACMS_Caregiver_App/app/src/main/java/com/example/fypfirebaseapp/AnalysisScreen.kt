package com.example.fypfirebaseapp

import android.content.Context
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.AccountCircle
import androidx.compose.material.icons.filled.ArrowBack
import androidx.compose.material.icons.filled.Menu
import androidx.compose.material.icons.filled.Notifications
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.zIndex
import com.example.fypfirebaseapp.ui.AcmsTopBar
import com.example.fypfirebaseapp.ui.ProfileMenuCard
import com.example.fypfirebaseapp.ui.ScreenPadding
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalConfiguration
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.navigation.NavController
import androidx.navigation.NavHostController
import androidx.navigation.compose.*


@Composable
fun AnalysisScreen(navController: NavController) {
    val appNavController = rememberNavController()
    val currentBackStackEntry by appNavController.currentBackStackEntryAsState()
    val currentDestination = currentBackStackEntry?.destination?.route ?: ""

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(MaterialTheme.colorScheme.background)
    ) {
        // Optional: Hide header on login too, if desired
        if (currentDestination != "login" && currentDestination != "dashboard") {
            Header(navController)
        }

        Box(
            modifier = Modifier
                .fillMaxSize()
                .weight(1f)
        ) {
            NavHost(
                navController = appNavController,
                startDestination = "analyze",
                modifier = Modifier.padding(horizontal = ScreenPadding)
            ) {
                composable("analyze") {
                    SensorDataGraphScreen(navController)
                }
                composable("rawData") {
                    SensorDataScreen(navController)
                }
                composable("login") {
                    LoginScreen(navController)
                }
            }
        }

        // Only show Footer if we're not on the login screen
        if (currentDestination != "login" && currentDestination != "dashboard") {
            Footer(appNavController, currentDestination)
        }
    }
}


@Composable
fun Header(navController: NavController) {
    var showProfileCard by remember { mutableStateOf(false) }
    val context = LocalContext.current
    val sharedPref = context.getSharedPreferences("loginSession", Context.MODE_PRIVATE)
    val email = remember { mutableStateOf("") }
    val username = remember { mutableStateOf("") }

    LaunchedEffect(Unit) {
        email.value = sharedPref.getString("email", "unknown@example.com") ?: "unknown@example.com"
        username.value = sharedPref.getString("username", "User") ?: "User"
    }

    Box(modifier = Modifier.fillMaxWidth()) {
        AcmsTopBar(
            title = "ACMS",
            onBack = { navController.popBackStack() },
            actions = {
                IconButton(onClick = { /* Notifications action */ }) {
                    Icon(Icons.Default.Notifications, contentDescription = "Notifications")
                }
                IconButton(onClick = { showProfileCard = !showProfileCard }) {
                    Icon(Icons.Default.AccountCircle, contentDescription = "Profile")
                }
            }
        )

        if (showProfileCard) {
            ProfileMenuCard(
                username = username.value,
                email = email.value,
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
                    .padding(top = 64.dp, end = ScreenPadding)
                    .width(250.dp)
                    .zIndex(1000f)
            )
        }
    }
}

@Composable
fun Footer(navController: NavHostController, currentScreen: String) {
    NavigationBar(
        containerColor = MaterialTheme.colorScheme.surface,
        contentColor = MaterialTheme.colorScheme.onSurface
    ) {
        val itemColors = NavigationBarItemDefaults.colors(
            selectedIconColor = MaterialTheme.colorScheme.primary,
            selectedTextColor = MaterialTheme.colorScheme.primary,
            indicatorColor = MaterialTheme.colorScheme.primaryContainer,
            unselectedIconColor = MaterialTheme.colorScheme.onSurfaceVariant,
            unselectedTextColor = MaterialTheme.colorScheme.onSurfaceVariant
        )
        NavigationBarItem(
            selected = currentScreen == "analyze",
            onClick = { navController.navigate("analyze") },
            icon = {
                Image(
                    painter = painterResource(id = R.drawable.analyze1),
                    contentDescription = null,
                    modifier = Modifier.size(24.dp),
                    contentScale = ContentScale.Fit
                )
            },
            label = { Text("Analysis", style = MaterialTheme.typography.labelMedium) },
            colors = itemColors
        )
        NavigationBarItem(
            selected = currentScreen == "rawData",
            onClick = { navController.navigate("rawData") },
            icon = { Icon(Icons.Filled.Menu, contentDescription = null, modifier = Modifier.size(24.dp)) },
            label = { Text("Raw Data", style = MaterialTheme.typography.labelMedium) },
            colors = itemColors
        )
    }
}
