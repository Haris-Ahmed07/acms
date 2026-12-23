<div align="center">

<img src="docs/logo.png" alt="ACMS logo" width="96" height="96" />

# ACMS — Autistic Child Monitoring System

**A smartwatch, web app, backend and Android apps that warn a caregiver when a child may be close to a meltdown.**

[![CI](https://github.com/Haris-Ahmed07/acms/actions/workflows/ci.yml/badge.svg)](https://github.com/Haris-Ahmed07/acms/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Flask](https://img.shields.io/badge/Flask-Python-000000?logo=flask&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)
![Kotlin](https://img.shields.io/badge/Kotlin-Jetpack%20Compose-7F52FF?logo=kotlin&logoColor=white)
![Firebase](https://img.shields.io/badge/Firebase-Firestore%20%7C%20FCM-FFCA28?logo=firebase&logoColor=black)

[How it works](#how-it-works) · [Features](#features) · [Screenshots](#screenshots) · [Download](#download) · [Quick start](#quick-start) · [Configuration](#configuration) · [Guides](#guides)

</div>

---

ACMS reads a child's heart rate and movement from a Bangle.js 2 smartwatch. The backend checks every reading, and when the heart rate is high it sends a push alert to the caregiver's phone. Caregivers see live readings, alerts, history and graphs in the Android app.

It started as my Final Year Project at Sukkur IBA University. It is now a cleaned-up, documented monorepo that runs fully on one laptop.

![ACMS web dashboard](docs/screenshots/web-dashboard.png)

## How it works

```mermaid
flowchart LR
    W[Bangle.js 2 watch] -- Web Bluetooth --> F[Web app]
    C[Connect app] -- opens --> F
    F -- POST /receive --> B[Flask backend]
    B --> S[(Firestore)]
    B -- FCM push alert --> G[Caregiver app]
    G -- /auth/login --> B
    G -- live readings --> S
```

1. The watch streams heart rate and accelerometer data to the web app over Web Bluetooth.
2. The web app sends each reading to the Flask backend.
3. The backend saves it in Firestore and checks it with the threshold or the LSTM detector.
4. When the detector flags it, the backend sends a Firebase Cloud Messaging alert to the caregiver.
5. The Caregiver app shows the live status, alerts, raw data and graphs.

## Features

**Monitoring**
- Live heart rate, movement and connection status from a Bangle.js 2 watch
- Status levels: Normal, Warning and Hyperactive
- Heart-rate history chart, accelerometer bars and a 3D orientation view

**Detection**
- Two detectors: a heart-rate threshold (default) or an LSTM model
- Switch with `DETECTION_MODE=threshold` or `DETECTION_MODE=lstm`
- The LSTM reads the last 30 seconds of heart rate and movement
- The model runs in numpy, so the backend needs no TensorFlow or PyTorch
- Any model problem falls back to the threshold, so the server keeps running

**Alerts**
- Push alerts through Firebase Cloud Messaging
- Per-user cooldown, so one episode sends one alert, not one every few seconds
- Alert list with time, heart rate and severity

**Caregiver app (Android)**
- Login and signup through the backend
- Dashboard that shows Connected or Disconnected within seconds
- Notifications, raw data and graph screens

**Security**
- Passwords hashed with scrypt; old plain-text passwords are upgraded on first login
- Login rate limiting (10 tries in 5 minutes)
- Signed login tokens for `/receive` and `/save_fcm_token`
- No keys in the repo: every secret lives in `.env` files or GitHub secrets
- Ready-made Firestore rules (`firestore.rules`) that block client access to user records

**Developer experience**
- One repo for all four parts, with every URL in one config place
- GitHub Actions: tests and builds on every push, APKs on every release tag
- Step-by-step guides for local setup, Firebase and deployment

## Screenshots

**Web app**

| Login | Dashboard | Phone |
|:---:|:---:|:---:|
| <img src="docs/screenshots/web-login.png" alt="Web app login" width="300"> | <img src="docs/screenshots/web-dashboard.png" alt="Web app dashboard" width="300"> | <img src="docs/screenshots/web-dashboard-mobile.png" alt="Web app on a phone" width="150"> |

**Caregiver app**

| Login | Dashboard | Alerts |
|:---:|:---:|:---:|
| <img src="docs/screenshots/caregiver-login.png" alt="Caregiver app login" width="220"> | <img src="docs/screenshots/caregiver-dashboard.png" alt="Caregiver app dashboard" width="220"> | <img src="docs/screenshots/caregiver-alerts.png" alt="Caregiver app alerts" width="220"> |

Screenshots use a test account and simulated watch data.

## Download

Get the latest APKs from the [Releases](https://github.com/Haris-Ahmed07/acms/releases) page:

- `ACMS-Caregiver-<version>.apk`: the caregiver app
- `ACMS-Connect-<version>.apk`: opens the web app to connect the watch

To publish a new release, push a version tag:

```bash
git tag v1.0.0
git push origin v1.0.0
```

The **Release** workflow builds both APKs and attaches them to the release. It needs the repository secret `CAREGIVER_GOOGLE_SERVICES_JSON` (see [DEPLOYMENT.md](docs/DEPLOYMENT.md)).

## Quick start

Everything runs on one laptop: the backend, the web app, and both Android apps in the emulator.

**You need:** Python 3.12, Node.js 20+, Android Studio (SDK and an emulator with Google Play), JDK 17 and a Firebase project.

1. Set up Firebase and get the key files. Follow [FIREBASE_SETUP.md](docs/FIREBASE_SETUP.md).

2. Start the backend:

   ```bash
   cd Backend
   python -m venv .venv
   .venv/bin/pip install -r requirements-dev.txt
   cp .env.example .env        # then fill in FIREBASE_CREDENTIALS
   .venv/bin/python app.py     # http://localhost:5000
   ```

3. Start the web app:

   ```bash
   cd Frontend
   npm install
   cp .env.example .env
   npm run dev                 # http://localhost:5173
   ```

4. Build and install the Android apps in the running emulator:

   ```bash
   cd ACMS_Caregiver_App && ./gradlew assembleDebug
   adb install -r app/build/outputs/apk/debug/app-debug.apk

   cd ../ACMS_Connect_App && ./gradlew assembleDebug
   adb install -r app/build/outputs/apk/debug/app-debug.apk
   ```

5. Open `http://localhost:5173` in Chrome on the laptop, log in and press **Connect watch**.

The emulator reaches the laptop at `10.0.2.2`, so the apps work with the defaults. For a real phone, see [LOCAL_SETUP.md](docs/LOCAL_SETUP.md).

## Configuration

Every URL and setting lives in one place. Change these when you deploy.

| Setting | Where | Default | Change on deploy |
|---|---|---|---|
| `FIREBASE_CREDENTIALS` | `Backend/.env` | empty | Base64 service-account key |
| `HOST`, `PORT` | `Backend/.env` | `0.0.0.0`, `5000` | Usually set by the host |
| `CORS_ORIGINS` | `Backend/.env` | `http://localhost:5173`, `http://127.0.0.1:5173` | Your web app URL. `*` allows all origins |
| `TRUSTED_PROXY_HOPS` | `Backend/.env` | `0` | `1` on Railway, Render or behind one reverse proxy |
| `ALERT_COOLDOWN_SECONDS` | `Backend/.env` | `120` | Optional |
| `AUTH_SECRET_KEY` | `Backend/.env` | random per start | Long random value, for example `python -c "import secrets; print(secrets.token_urlsafe(48))"` |
| `AUTH_TOKEN_MAX_AGE_SECONDS` | `Backend/.env` | `2592000` (30 days) | Optional |
| `DETECTION_MODE` | `Backend/.env` | `threshold` | `lstm` to use the model |
| `HR_THRESHOLD_BPM` | `Backend/.env` | `110` | Optional |
| `LSTM_THRESHOLD` | `Backend/.env` | `0.5` | Optional |
| `VITE_BACKEND_URL` | `Frontend/.env` | `http://localhost:5000` | Your public backend URL |
| `backendUrl` | `-PbackendUrl=…` or `ACMS_Caregiver_App/local.properties` | `http://10.0.2.2:5000` | Your public backend URL |
| `webAppUrl` | `-PwebAppUrl=…` or `ACMS_Connect_App/gradle.properties` | `http://10.0.2.2:5173/` | Your public web app URL |
| `google-services.json` | `ACMS_Caregiver_App/app/` | not in repo | From Firebase; CI reads it from a secret |
| `BACKEND_URL`, `WEB_APP_URL` | GitHub repository variables | unset | Used by the release build |

## Detection model

The LSTM detector sees the last 30 readings of each child. Each reading has two numbers: heart rate and movement magnitude. The magnitude is the length of the accelerometer vector in g.

The model is one LSTM layer with 16 units and one output. It is about 8 KB. Training uses PyTorch. The backend runs the same maths in numpy. A test checks that both give the same output.

No accelerometer recordings exist, so the training data is synthetic. The heart-rate level of calm children comes from the real normal recording.

- Calm: heart rate near the real normal range, wrist still.
- Activity: short movement bursts with a small, fading heart-rate rise. The model must not alert on these.
- Meltdown: movement turns erratic first. Heart rate then climbs over 10 to 30 seconds to 112-142 BPM.

Test-set results (108 sequences the model never saw, threshold 0.5):

| Accuracy | Precision | Recall | F1 | Confusion matrix (tn / fp / fn / tp) |
|---|---|---|---|---|
| 98.1% | 98.1% | 98.1% | 98.1% | 53 / 1 / 1 / 53 |

The data is synthetic and made by the same script that shaped the meltdown pattern. These numbers show that the pipeline works. They do not show clinical accuracy. Test the model on real recordings before you rely on it. See [ml/README.md](ml/README.md) to retrain.

## Tech stack

| Part | Tech |
|---|---|
| Backend | Python, Flask, firebase-admin, Gunicorn, numpy |
| Model | LSTM trained with PyTorch, run in numpy |
| Web app | React 19, Vite 6, Tailwind CSS 4, Web Bluetooth, CanvasJS, three.js |
| Android | Kotlin, Jetpack Compose, OkHttp, Firebase Cloud Messaging |
| Data | Cloud Firestore |
| CI/CD | GitHub Actions |

## Project structure

```
acms/
├── Backend/              Flask API: /receive, /auth, alerts, detectors, tests
├── Frontend/             React web app that connects to the watch
├── ACMS_Caregiver_App/   Android app for the caregiver
├── ACMS_Connect_App/     Android app that opens the web app
├── ml/                   Synthetic data, LSTM training and export
├── tools/                Watch simulator for manual tests
├── docs/                 Guides and screenshots
├── firestore.rules       Firestore security rules
└── .github/workflows/    CI and release pipelines
```

## Guides

- [Local setup](docs/LOCAL_SETUP.md): run everything on one laptop, or with a real phone
- [Firebase setup](docs/FIREBASE_SETUP.md): create the Firebase project from zero
- [Deployment](docs/DEPLOYMENT.md): what to change, and where, when you go online

## Testing

```bash
cd Backend && .venv/bin/python -m pytest          # backend tests
cd Frontend && npm run lint && npm run build      # web app
./gradlew assembleDebug                           # in each Android app folder
```

To test alerts without a watch, send fake readings with the simulator:

```bash
ACMS_PASSWORD=<password> python tools/simulate_watch.py --username <name> --user-id <id> --scenario meltdown --seconds 90
```

Scenarios are `calm`, `activity` and `meltdown`. See [LOCAL_SETUP.md](docs/LOCAL_SETUP.md).

## Security note

- This project is a final-year demo.
- The `/receive` and `/save_fcm_token` endpoints need a login token from `/auth/login`.
- Firestore reads of sensor data are still open (demo-level rules). The `*_alerts` collections are also readable by any client.
- Do not deploy it with real children's data.

## Contributing

Issues and pull requests are welcome. Run the tests above before you open a pull request, and never commit `.env` files or `google-services.json`.

## License

[MIT](LICENSE) © Haris Ahmed
