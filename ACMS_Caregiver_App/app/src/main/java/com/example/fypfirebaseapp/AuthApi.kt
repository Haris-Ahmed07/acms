package com.example.fypfirebaseapp

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONException
import org.json.JSONObject
import java.io.IOException
import java.util.concurrent.TimeUnit

data class AuthUser(
    val userId: String,
    val username: String,
    val email: String,
    val token: String
)

sealed class AuthResult {
    data class Success(val user: AuthUser) : AuthResult()
    data class Failure(val message: String) : AuthResult()
}

/** Calls the backend /auth routes. Passwords are sent over the wire only and never stored. */
object AuthApi {
    private const val TIMEOUT_SECONDS = 15L
    private const val STATUS_OK = 200
    private const val STATUS_CREATED = 201
    private const val STATUS_BAD_REQUEST = 400
    private const val STATUS_UNAUTHORIZED = 401
    private const val STATUS_CONFLICT = 409
    private const val STATUS_TOO_MANY_REQUESTS = 429

    private val jsonType = "application/json".toMediaType()
    private val client = OkHttpClient.Builder()
        .connectTimeout(TIMEOUT_SECONDS, TimeUnit.SECONDS)
        .readTimeout(TIMEOUT_SECONDS, TimeUnit.SECONDS)
        .build()

    suspend fun login(username: String, password: String): AuthResult =
        post(
            "/auth/login",
            JSONObject().put("username", username).put("password", password),
            STATUS_OK
        ).let { result ->
            if (result is AuthResult.Success && result.user.token.isEmpty()) {
                AuthResult.Failure("Unexpected response from the server.")
            } else {
                result
            }
        }

    suspend fun signup(username: String, email: String, password: String): AuthResult =
        post(
            "/auth/signup",
            JSONObject().put("username", username).put("email", email).put("password", password),
            STATUS_CREATED
        )

    private suspend fun post(path: String, body: JSONObject, successCode: Int): AuthResult =
        withContext(Dispatchers.IO) {
            val request = Request.Builder()
                .url(BuildConfig.BACKEND_URL + path)
                .post(body.toString().toRequestBody(jsonType))
                .build()
            try {
                client.newCall(request).execute().use { response ->
                    val payload = response.body?.string().orEmpty()
                    if (response.code == successCode) parseUser(payload) else failureFor(response.code, payload)
                }
            } catch (e: IOException) {
                AuthResult.Failure("Cannot reach the server. Check your network and the backend address.")
            }
        }

    private fun parseUser(payload: String): AuthResult = try {
        val json = JSONObject(payload)
        AuthResult.Success(
            AuthUser(
                userId = json.optString("userId"),
                username = json.getString("username"),
                email = json.optString("email"),
                token = json.optString("token")
            )
        )
    } catch (e: JSONException) {
        AuthResult.Failure("Unexpected response from the server.")
    }

    private fun failureFor(code: Int, payload: String): AuthResult {
        val serverMessage = try {
            JSONObject(payload).optString("error")
        } catch (e: JSONException) {
            ""
        }
        val message = when (code) {
            STATUS_BAD_REQUEST -> serverMessage.ifEmpty { "Invalid input." }
            STATUS_UNAUTHORIZED -> "Incorrect username or password."
            STATUS_CONFLICT -> serverMessage.ifEmpty { "Username or email already exists." }
            STATUS_TOO_MANY_REQUESTS -> "Too many login attempts. Try again in a few minutes."
            else -> "Server error ($code). Try again later."
        }
        return AuthResult.Failure(message)
    }
}
