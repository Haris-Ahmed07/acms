package com.example.fypfirebaseapp

import android.content.Context
import android.content.Intent
import android.util.Log
import androidx.localbroadcastmanager.content.LocalBroadcastManager
import com.google.firebase.messaging.FirebaseMessagingService
import com.google.firebase.messaging.RemoteMessage
import okhttp3.*
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONObject
import java.io.IOException

class MyFirebaseMessagingService : FirebaseMessagingService() {

    override fun onNewToken(token: String) {
        super.onNewToken(token)
        Log.d("FCM", "New token received")

        val sharedPref = applicationContext.getSharedPreferences("loginSession", MODE_PRIVATE)
        val username = sharedPref.getString("username", null)

        if (username != null) {
            sendTokenToBackend(applicationContext, username, token)
        }
    }

    override fun onMessageReceived(remoteMessage: RemoteMessage) {
        super.onMessageReceived(remoteMessage)

        // Extract title and body from the notification
        val title = remoteMessage.notification?.title ?: "New Alert"
        val body = remoteMessage.notification?.body ?: "Hyper Activity Alert"

        // The backend writes the alert history, so the app only shows the notification.
        showNotification(title, body)
    }

    private fun showNotification(title: String, message: String) {
        val channelId = "fcm_default_channel"
        val notificationManager = getSystemService(NOTIFICATION_SERVICE) as android.app.NotificationManager

        // Required for Android 8.0+
        if (android.os.Build.VERSION.SDK_INT >= android.os.Build.VERSION_CODES.O) {
            val channel = android.app.NotificationChannel(
                channelId,
                "Default Channel",
                android.app.NotificationManager.IMPORTANCE_DEFAULT
            )
            notificationManager.createNotificationChannel(channel)
        }

        val notificationBuilder = androidx.core.app.NotificationCompat.Builder(this, channelId)
            .setSmallIcon(R.drawable.logo) // Replace with your actual icon
            .setContentTitle(title)
            .setContentText(message)
            .setAutoCancel(true)

        notificationManager.notify(0, notificationBuilder.build())
    }


    companion object {
        private const val STATUS_UNAUTHORIZED = 401

        /**
         * Sends the FCM token with the stored login token. On a 401 the login token is bad or
         * expired: the session is cleared, so the next app start shows the login screen.
         * [onUnauthorized] runs on a background thread after the clear.
         */
        fun sendTokenToBackend(
            context: Context,
            username: String,
            token: String,
            onUnauthorized: (() -> Unit)? = null
        ) {
            val sharedPref = context.getSharedPreferences("loginSession", Context.MODE_PRIVATE)
            val authToken = sharedPref.getString("authToken", null)
            if (authToken.isNullOrEmpty()) {
                Log.w("FCM", "No login token stored, not sending the FCM token")
                return
            }

            val url = "${BuildConfig.BACKEND_URL}/save_fcm_token"
            val json = JSONObject()
                .put("username", username)
                .put("token", token)
                .toString()

            val client = OkHttpClient()
            val request = Request.Builder()
                .url(url)
                .header("Authorization", "Bearer $authToken")
                .post(json.toRequestBody("application/json".toMediaType()))
                .build()

            client.newCall(request).enqueue(object : Callback {
                override fun onFailure(call: Call, e: IOException) {
                    Log.e("FCM", "Failed to send token", e)
                }

                override fun onResponse(call: Call, response: Response) {
                    if (response.isSuccessful) {
                        Log.d("FCM", "Token sent successfully")
                    } else if (response.code == STATUS_UNAUTHORIZED) {
                        Log.w("FCM", "Login token rejected, clearing the session")
                        sharedPref.edit().clear().apply()
                        onUnauthorized?.invoke()
                    } else {
                        Log.e("FCM", "Server error: ${response.code}")
                    }
                }
            })
        }
    }
}
