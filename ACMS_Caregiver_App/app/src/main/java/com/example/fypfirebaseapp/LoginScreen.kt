package com.example.fypfirebaseapp

import android.content.Context
import android.util.Log
import android.widget.Toast
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import androidx.navigation.NavController
import com.example.fypfirebaseapp.AuthApi
import com.example.fypfirebaseapp.AuthResult
import com.example.fypfirebaseapp.MyFirebaseMessagingService
import com.example.fypfirebaseapp.ui.AcmsTextField
import com.example.fypfirebaseapp.ui.AuthScreen
import com.example.fypfirebaseapp.ui.FormError
import com.example.fypfirebaseapp.ui.PrimaryButton
import com.google.firebase.messaging.FirebaseMessaging
import kotlinx.coroutines.launch

@Composable
fun LoginScreen(navController: NavController) {
    var username by remember { mutableStateOf("") }
    var password by remember { mutableStateOf("") }
    var errorMessage by remember { mutableStateOf("") }
    var isLoading by remember { mutableStateOf(false) }
    val context = LocalContext.current
    val scope = rememberCoroutineScope()

    AuthScreen(
        title = "Welcome back",
        subtitle = "Sign in to continue",
        footer = {
            Text("Not yet registered?", style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
            TextButton(onClick = { navController.navigate("signUp") }, modifier = Modifier.heightIn(min = 48.dp)) {
                Text("Sign up here", style = MaterialTheme.typography.labelLarge)
            }
        }
    ) {
        AcmsTextField(value = username, onValueChange = { username = it }, label = "Username", enabled = !isLoading)
        Spacer(modifier = Modifier.height(16.dp))
        AcmsTextField(
            value = password,
            onValueChange = { password = it },
            label = "Password",
            keyboardType = KeyboardType.Password,
            imeAction = ImeAction.Done,
            isPassword = true,
            enabled = !isLoading
        )
        FormError(errorMessage)
        Spacer(modifier = Modifier.height(24.dp))
        PrimaryButton(
            text = "Login",
            loading = isLoading,
            onClick = {
                if (username.isEmpty() || password.isEmpty()) {
                    errorMessage = "Please enter all fields!"
                } else {
                    errorMessage = ""
                    isLoading = true
                    scope.launch {
                        when (val result = AuthApi.login(username.trim(), password)) {
                            is AuthResult.Success -> {
                                isLoading = false
                                Toast.makeText(context, "Login Successful", Toast.LENGTH_SHORT).show()
                                navController.navigate("dashboard")

                                // Save user info in SharedPreferences (never the password)
                                val sharedPref = context.getSharedPreferences("loginSession", Context.MODE_PRIVATE)
                                with(sharedPref.edit()) {
                                    putBoolean("isLoggedIn", true)
                                    putString("username", result.user.username)
                                    putString("email", result.user.email)
                                    putString("authToken", result.user.token)
                                    apply()
                                }

                                // Fetch FCM token and send it to the backend
                                FirebaseMessaging.getInstance().token.addOnCompleteListener { task ->
                                    if (task.isSuccessful) {
                                        Log.d("FCM", "Fetched token after login")
                                        MyFirebaseMessagingService.sendTokenToBackend(context, result.user.username, task.result)
                                    } else {
                                        Log.e("FCM", "Failed to get FCM token", task.exception)
                                    }
                                }
                            }
                            is AuthResult.Failure -> {
                                isLoading = false
                                errorMessage = result.message
                            }
                        }
                    }
                }
            }
        )
        TextButton(
            onClick = { navController.navigate("forget") },
            modifier = Modifier.align(Alignment.CenterHorizontally).heightIn(min = 48.dp)
        ) {
            Text("Forgot password?", style = MaterialTheme.typography.labelLarge)
        }
    }
}
