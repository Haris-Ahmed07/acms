# ACMS Connect App

Small Android launcher app for the **Autistic Child Monitoring System (ACMS)**.
It opens the ACMS web app in a
**Chrome Custom Tab** so the phone can connect to the **Bangle.js 2** smartwatch over
**Web Bluetooth** and stream heart-rate and accelerometer data to the backend.

## 👤 Author

| | |
|---|---|
| **Name** | Haris Ahmed |
| **CMS ID** | 023-21-0082 |
| **Email** | harisahmed.bscsf21@iba-suk.edu.pk |

---

## 🚀 What it does

1. Opens the web app URL `BuildConfig.WEB_APP_URL` (default `http://10.0.2.2:5173/`, the laptop web app seen from the emulator; the ACMS web app, see `../Frontend`)
   in Chrome. If Chrome is not installed, it falls back to the default browser.
2. Closes itself. The rest happens in the web app (watch connection, live charts,
   sending data to the backend).

Chrome is needed because Android's in-app WebView does **not** support Web Bluetooth.
The app needs no Bluetooth or location permission. Chrome asks for Web Bluetooth access itself.
If Chrome does not open, the app shows a screen with an **Open ACMS Dashboard** button.

---

## 📦 Requirements

- Android Studio (Hedgehog or later recommended)
- JDK 17
- compileSdk 35 · targetSdk 34 · **minSdk 24 (Android 7.0)**
- **A real Android phone** with Google Chrome (emulators don't support Bluetooth)
- No Firebase config needed

---

## 🛠️ Build & Run

1. **File → Open** in Android Studio → select the `ACMS_Connect_App` folder
2. Wait for **Gradle Sync** to finish
3. Connect a phone with **USB debugging** enabled
4. Click **Run ▶** (`Shift + F10`)
5. Optional APK: **Build → Build Bundle(s) / APK(s) → Build APK(s)** → **Locate**

To point the app at a different web address, set the Gradle property `webAppUrl`:

```bash
./gradlew assembleDebug -PwebAppUrl=http://10.0.2.2:5173   # emulator -> laptop dev server
```

Default: `http://10.0.2.2:5173/` (the web app on the laptop, seen from the emulator). See `../docs/LOCAL_SETUP.md`.
