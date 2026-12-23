package com.example.fypfirebaseapp
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.AccountCircle
import androidx.compose.material.icons.filled.ArrowBack
import androidx.compose.material.icons.filled.Menu
import androidx.compose.material.icons.filled.Notifications
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.tooling.preview.Preview
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun TopBarWithProfileCard() {
    var showProfileCard by remember { mutableStateOf(false) }

    Box(
        modifier = Modifier
            .fillMaxSize()
            .clickable(enabled = showProfileCard) { showProfileCard = false } // Click anywhere to dismiss
    ) {
        TopAppBar(
            title = { Text(text = "ACMS", fontSize = 20.sp) },
            navigationIcon = {
                IconButton(onClick = { /* Handle menu click */ }) {
                    Icon(imageVector = Icons.Default.ArrowBack, contentDescription = "Back Icon")
                }
            },
            actions = {
                IconButton(onClick = { /* Handle profile click */ }) {
                    Icon(imageVector = Icons.Default.Notifications, contentDescription = "Profile Icon")
                }
                IconButton(onClick = { showProfileCard = !showProfileCard }) {
                    Icon(imageVector = Icons.Default.AccountCircle, contentDescription = "Profile Icon")
                }
            }
        )

        // 🔹 Floating Profile Card (Visible only when showProfileCard is true)
        if (showProfileCard) {
            Card(
                modifier = Modifier
                    .align(Alignment.TopEnd)
                    .padding(top = 60.dp, end = 16.dp) // Position below profile icon
                    .width(250.dp)
                    .clickable { /* Prevent dismissal when clicking inside the card */ },
                shape = RoundedCornerShape(16.dp),
                elevation = CardDefaults.cardElevation(defaultElevation = 8.dp),
                colors = CardDefaults.cardColors(
                    containerColor = MaterialTheme.colorScheme.surface
                )
            ) {
                Column(
                    modifier = Modifier.padding(16.dp),
                    horizontalAlignment = Alignment.CenterHorizontally
                ) {
                    // 🔹 Profile Image
                    Image(
                        painter = painterResource(id = com.example.fypfirebaseapp.R.drawable.profile), // Replace with actual image resource
                        contentDescription = "Profile Image",
                        modifier = Modifier
                            .size(80.dp)
                            .clip(RoundedCornerShape(50))
                            .background(MaterialTheme.colorScheme.outlineVariant),
                        contentScale = ContentScale.Crop
                    )

                    Spacer(modifier = Modifier.height(8.dp))

                    // 🔹 Name & Email
                    Text(
                        text = "John Doe",
                        fontSize = 18.sp,
                        fontWeight = androidx.compose.ui.text.font.FontWeight.Bold,
                        color = MaterialTheme.colorScheme.onSurface
                    )
                    Text(
                        text = "john.doe@example.com",
                        fontSize = 14.sp,
                        color = MaterialTheme.colorScheme.onSurfaceVariant
                    )

                    Spacer(modifier = Modifier.height(12.dp))

                    // 🔹 Logout Button
                    Button(
                        onClick = { /* Handle Logout */ showProfileCard = false },
                        modifier = Modifier.fillMaxWidth(),
                        colors = ButtonDefaults.buttonColors(containerColor = MaterialTheme.colorScheme.error)
                    ) {
                        Text(text = "Logout", color = MaterialTheme.colorScheme.onError)
                    }
                }
            }
        }
    }
}

@Preview(showBackground = true)
@Composable
fun TopBarWithProfilePreview() {
    TopBarWithProfileCard()
}