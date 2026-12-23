# ACMS Caregiver App

Android app for caregivers in the **Autistic Child Monitoring System (ACMS)**. It shows
the child's live heart rate from the smartwatch, keeps a history with graphs, and
delivers **push notifications** when the backend detects a possible meltdown.

## 👤 Author

| | |
|---|---|
| **Name** | Haris Ahmed |
| **CMS ID** | 023-21-0082 |
| **Email** | harisahmed.bscsf21@iba-suk.edu.pk |

---

## 🚀 Features

- **Sign up / Login / Forgot password** — accounts are handled by the backend (`/auth`)
- **Live dashboard** — current heart rate, watch connected / disconnected status
  (shows *Disconnected* if no data arrives for 5 seconds)
- **Sensor data** — list of readings from `{username}_sensor_data`
- **Graphs** — heart-rate charts using MPAndroidChart
- **Analysis screen** — analyze and raw-data views
- **Notifications** — alert history from `{username}_alerts` (written by the backend)
- **Push alerts** — Firebase Cloud Messaging; the device token is sent to the backend
  (`/save_fcm_token`) after login
- Modern UI built with **Jetpack Compose** + Material 3 and Navigation Compose

### Screens

`SplashScreen` → `LoginScreen` / `SignupScreen` / `ForgetScreen` → `Dashboard` →
`SensorDataScreen`, `SensorDataGraphScreen`, `AnalysisScreen`, `NotificationScreen`, `ProfileCard`

---

## 📦 Requirements

- Android Studio (Hedgehog or later recommended)
- JDK 17
- Android Gradle Plugin 8.4.0, Kotlin 1.9.22
- compileSdk 35 · targetSdk 34 · **minSdk 26 (Android 8.0)**
- A Firebase project with Firestore and Cloud Messaging enabled

---

## 🛠️ Build & Run

### 1. Add the Firebase config (required)

`google-services.json` is **not** included in this folder for security.
Copy it into the `app/` folder:

```
ACMS_Caregiver_App/app/google-services.json
```

Get it from the author, or download it from
**Firebase Console → Project settings → Your apps → Android app
(`com.example.fypfirebaseapp`)**.
Without it the build fails with `File google-services.json is missing`.

### 2. Open in Android Studio

- **File → Open** → select the `ACMS_Caregiver_App` folder
- Wait for **Gradle Sync** to finish (Android Studio creates `local.properties` automatically)

### 3. Run

- Connect an Android phone (USB debugging on) or start an emulator
- Click **Run ▶** (`Shift + F10`)

### 4. Build an APK (optional)

**Build → Build Bundle(s) / APK(s) → Build APK(s)**, then click **Locate**.

---

## 🔗 Backend

The app calls the ACMS backend at:

```
https://your-backend.example.com/save_fcm_token
```

Login and sign-up call the backend `/auth/login` and `/auth/signup`.
The backend URL comes from the Gradle property `backendUrl`. Default: `http://10.0.2.2:5000` (emulator).
Set it in one of two ways:

- Build flag: `./gradlew assembleDebug -PbackendUrl=http://<LAN-IP>:5000`
- Line `backendUrl=http://<LAN-IP>:5000` in `local.properties` (git-ignored)

Debug builds allow plain HTTP (`src/debug/res/xml`). Release builds do not.
See `../docs/LOCAL_SETUP.md`.
