package com.example.fypfirebaseapp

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
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import androidx.navigation.NavController
import com.example.fypfirebaseapp.ui.AcmsTextField
import com.example.fypfirebaseapp.ui.AuthScreen
import com.example.fypfirebaseapp.ui.FormError
import com.example.fypfirebaseapp.ui.PrimaryButton
import kotlinx.coroutines.launch

@Composable
fun SignUpScreen(navController: NavController) {
    var username by remember { mutableStateOf("") }
    var email by remember { mutableStateOf("") }
    var password by remember { mutableStateOf("") }
    var confirmPassword by remember { mutableStateOf("") }
    var errorMessage by remember { mutableStateOf("") }
    var isLoading by remember { mutableStateOf(false) }
    val context = LocalContext.current
    val scope = rememberCoroutineScope()

    AuthScreen(
        title = "Create account",
        subtitle = "Sign up to continue",
        footer = {
            Text("Already have an account?", style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
            TextButton(onClick = { navController.navigate("login") }, modifier = Modifier.heightIn(min = 48.dp)) {
                Text("Login here", style = MaterialTheme.typography.labelLarge)
            }
        }
    ) {
        AcmsTextField(value = username, onValueChange = { username = it }, label = "Username", enabled = !isLoading)
        Spacer(modifier = Modifier.height(16.dp))
        AcmsTextField(value = email, onValueChange = { email = it }, label = "Email", keyboardType = KeyboardType.Email, enabled = !isLoading)
        Spacer(modifier = Modifier.height(16.dp))
        AcmsTextField(value = password, onValueChange = { password = it }, label = "Password", keyboardType = KeyboardType.Password, isPassword = true, enabled = !isLoading)
        Spacer(modifier = Modifier.height(16.dp))
        AcmsTextField(
            value = confirmPassword,
            onValueChange = { confirmPassword = it },
            label = "Confirm password",
            keyboardType = KeyboardType.Password,
            imeAction = ImeAction.Done,
            isPassword = true,
            enabled = !isLoading
        )
        FormError(errorMessage)
        Spacer(modifier = Modifier.height(24.dp))
        PrimaryButton(
            text = "Sign Up",
            loading = isLoading,
            onClick = {
                if (username.isEmpty() || email.isEmpty() || password.isEmpty() || confirmPassword.isEmpty()) {
                    errorMessage = "All fields are required!"
                } else if (password.length < 8) {
                    errorMessage = "Password must be at least 8 characters!"
                } else if (password != confirmPassword) {
                    errorMessage = "Passwords do not match!"
                } else {
                    errorMessage = ""
                    isLoading = true

                    scope.launch {
                        when (val result = AuthApi.signup(username.trim(), email.trim(), password)) {
                            is AuthResult.Success -> {
                                isLoading = false
                                Toast.makeText(context, "Account created. Please log in.", Toast.LENGTH_SHORT).show()
                                navController.navigate("login")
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
    }
}
