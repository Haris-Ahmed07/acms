# Local setup

This guide runs the full system on one laptop. The Android apps run in the Android emulator.

## 1. Prerequisites

- Python 3.12 or newer.
- Node.js 20 or newer.
- JDK 17.
- Android SDK with `adb` and the emulator.
- Google Chrome on the laptop.
- A Firebase project. See [FIREBASE_SETUP.md](FIREBASE_SETUP.md).

## 2. Find the laptop LAN IP

Skip this step if you use only the emulator. A real phone needs it.

1. Run `hostname -I`.
2. Or run `ip -4 addr`.
3. Write down the address that looks like `192.168.x.x`.

## 3. Set up the backend

1. Run `cd Backend`.
2. Run `cp .env.example .env`.
3. Open `Backend/.env`.
4. Set `FIREBASE_CREDENTIALS` to the base64 of the service-account key. The Firebase guide shows how.
5. Keep `HOST=0.0.0.0` and `PORT=5000`.
6. Set `CORS_ORIGINS` to the web app origins, or leave it empty. Empty allows only `http://localhost:5173` and `http://127.0.0.1:5173`.
7. Run `python -m venv .venv && .venv/bin/pip install -r requirements-dev.txt`.
8. Run `.venv/bin/python app.py`.
9. Run `curl http://localhost:5000/test`. The backend answers.

## 4. Set up the web app

1. Run `cd Frontend`.
2. Run `cp .env.example .env`.
3. Keep `VITE_BACKEND_URL=http://localhost:5000` for the emulator setup.
4. Run `npm install`.
5. Run `npm run dev`. Vite listens on all interfaces, port 5173.

## 5. Emulator setup (default)

The emulator has no real Bluetooth. The watch connects from Chrome on the laptop.
The laptop `localhost` is a secure context, so Web Bluetooth works there.
The emulator reaches the laptop at `10.0.2.2`.

1. Open Android Studio, then Device Manager.
2. Create an AVD with a **Google Play** system image. FCM needs Google Play services.
3. Start the AVD.
4. Sign in to a Google account in the emulator if the Play Store asks.
5. Put the `google-services.json` file in `ACMS_Caregiver_App/app/`.
6. Set the Java environment:
   `export ANDROID_HOME=~/Android/Sdk JAVA_HOME=$(echo ~/.jdks/jdk-17*) PATH=$JAVA_HOME/bin:$PATH`.
7. Run `cd ACMS_Caregiver_App && ./gradlew assembleDebug`. The default `backendUrl` is `http://10.0.2.2:5000`.
8. Run `cd ../ACMS_Connect_App && ./gradlew assembleDebug -PwebAppUrl=http://10.0.2.2:5173`.
9. Install both apps:
   `adb install -r ACMS_Caregiver_App/app/build/outputs/apk/debug/app-debug.apk`.
   `adb install -r ACMS_Connect_App/app/build/outputs/apk/debug/app-debug.apk`.
10. Open the Caregiver app in the emulator. Sign up, then log in.
11. Open `http://localhost:5173` in Chrome on the laptop. Log in and connect the watch.
12. Watch the live data and the FCM alerts in the Caregiver app.

The Connect app is optional in this setup. It needs a real Bluetooth device.

## 6. Real phone (optional)

Use the real phone only if you want the Connect app on a real device.
Web Bluetooth needs HTTPS or `localhost`. A page at `http://192.168.x.x:5173` gets no Web Bluetooth.
Use option A. Use option B if you cannot use a USB cable.

### Option A: USB with adb reverse (preferred)

1. Connect the phone with USB. Turn on USB debugging.
2. Run `adb reverse tcp:5173 tcp:5173`.
3. Run `adb reverse tcp:5000 tcp:5000`.
4. Build the Caregiver app: `./gradlew assembleDebug -PbackendUrl=http://localhost:5000`.
5. Build the Connect app: `./gradlew assembleDebug -PwebAppUrl=http://localhost:5173`.
6. Install the APKs with `adb install -r`.
7. Run the web app in the phone Chrome at `http://localhost:5173`.

### Option B: same Wi-Fi with a Chrome flag

1. Set `CORS_ORIGINS=http://<LAN-IP>:5173` in `Backend/.env`. Restart the backend.
2. Set `VITE_BACKEND_URL=http://<LAN-IP>:5000` in `Frontend/.env`. Restart `npm run dev`.
3. Build the Caregiver app: `./gradlew assembleDebug -PbackendUrl=http://<LAN-IP>:5000`.
4. Build the Connect app: `./gradlew assembleDebug -PwebAppUrl=http://<LAN-IP>:5173`.
5. Open `chrome://flags/#unsafely-treat-insecure-origin-as-secure` in the phone Chrome.
6. Add `http://<LAN-IP>:5173` to the list. Enable the flag. Restart Chrome.

Debug builds of the Caregiver app allow plain HTTP. Release builds do not.

## 7. Set the backend URL without a Gradle flag

1. Open `ACMS_Caregiver_App/local.properties`. The file is git-ignored.
2. Add the line `backendUrl=http://<LAN-IP>:5000`.
3. Build again. The `-PbackendUrl` flag wins over this file.

## 8. Firewall

1. Allow inbound TCP ports 5000 and 5173 on the laptop.
2. Ubuntu with ufw: `sudo ufw allow 5000/tcp` and `sudo ufw allow 5173/tcp`.

## 9. Test the detector without a watch

The backend has two detectors. The default is the heart-rate threshold. The other is the LSTM model.

1. Open `Backend/.env`.
2. Set `DETECTION_MODE=lstm`.
3. Restart the backend. The model file `Backend/models/lstm_meltdown.npz` is in the repo.
4. Find a user id. It is the `userId` field of the user document in Firestore.
5. Set your password in the shell: `export ACMS_PASSWORD=<password>`.
6. Run `python tools/simulate_watch.py --username <name> --user-id <id> --scenario meltdown --seconds 90`. The script logs in first. The user id must belong to the username.
7. Watch the backend log. The caregiver gets one alert after about 30 seconds.
8. Run the scenarios `calm` and `activity`. They must send no alert.
9. Set `DETECTION_MODE=threshold` to go back to the heart-rate check.

The first 30 readings of each child fill the model window. During that time the backend uses the threshold check. A gap of more than 60 seconds clears the window.

The simulator reads no keys and no database. Use `--backend-url` or `BACKEND_URL` for a backend that is not on `http://localhost:5000`. Use `--interval 0.1` for a fast run.

## 10. Troubleshooting

| Problem | Fix |
|---|---|
| App shows "Cannot reach the server". | Check that the backend runs. Check `backendUrl`. Use `10.0.2.2` in the emulator. |
| Plain HTTP is blocked. | Install a debug build. Release builds block cleartext. |
| Web Bluetooth is missing. | Use `http://localhost:5173` in Chrome. |
| Build fails with `google-services.json is missing`. | Put the file in `ACMS_Caregiver_App/app/`. |
| No FCM alert arrives. | Use an AVD with Google Play. Check the backend log for the token. |
| Login gives "Too many login attempts". | Wait 5 minutes or restart the backend. |
| Browser shows a CORS error. | Add the web app origin to `CORS_ORIGINS`. |
| The log says the LSTM model cannot load. | Check that `Backend/models/lstm_meltdown.npz` exists. The backend uses the threshold meanwhile. |
| The phone cannot open the LAN URL. | Check the firewall and that both devices use the same Wi-Fi. |
