package com.example.fypfirebaseapp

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
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.tooling.preview.Preview
import androidx.compose.ui.unit.dp
import androidx.navigation.NavController
import androidx.navigation.compose.rememberNavController
import com.example.fypfirebaseapp.ui.AcmsTextField
import com.example.fypfirebaseapp.ui.AuthScreen
import com.example.fypfirebaseapp.ui.PrimaryButton
import com.example.fypfirebaseapp.ui.theme.FYPFirebaseAppTheme
import com.example.fypfirebaseapp.ui.theme.StatusNormal

@Composable
fun ForgotPasswordScreen(navController: NavController) {
    var email by remember { mutableStateOf("") }
    var isEmailSent by remember { mutableStateOf(false) }

    AuthScreen(
        title = "Forgot password",
        subtitle = "Enter your email to get a reset link",
        footer = {
            TextButton(onClick = { navController.popBackStack() }, modifier = Modifier.heightIn(min = 48.dp)) {
                Text("Back to login", style = MaterialTheme.typography.labelLarge)
            }
        }
    ) {
        AcmsTextField(
            value = email,
            onValueChange = { email = it },
            label = "Email",
            keyboardType = KeyboardType.Email,
            imeAction = ImeAction.Done
        )
        Spacer(modifier = Modifier.height(24.dp))
        PrimaryButton(text = "Reset Password", onClick = { isEmailSent = true })

        if (isEmailSent) {
            Spacer(modifier = Modifier.height(16.dp))
            Text(
                "Password reset link sent!",
                color = StatusNormal,
                style = MaterialTheme.typography.bodyMedium,
                modifier = Modifier.semantics { liveRegion = LiveRegionMode.Polite }
            )
        }
    }
}

@Preview(showBackground = true)
@Composable
fun ForgotPasswordPreview() {
    val navController = rememberNavController()
    FYPFirebaseAppTheme { ForgotPasswordScreen(navController) }
}
