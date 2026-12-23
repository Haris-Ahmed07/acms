# ACMS Backend

Python / Flask API for the **Autistic Child Monitoring System (ACMS)**. It receives
heart-rate and accelerometer data from the web app, stores it in **Firestore**, checks
for hyper / meltdown conditions, and sends **push notifications** to the caregiver app
through **Firebase Cloud Messaging**. It runs on any Python host that supports Gunicorn.

## 👤 Author

| | |
|---|---|
| **Name** | Haris Ahmed |
| **CMS ID** | 023-21-0082 |
| **Email** | harisahmed.bscsf21@iba-suk.edu.pk |

---

## 📡 API endpoints

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/receive` | Needs a login token. Receives sensor data, saves it to Firestore, runs detection, sends an alert if needed |
| `POST` | `/save_fcm_token` | Needs a login token. Saves a caregiver device's FCM token (`fcm_tokens/{username}`) |
| `POST` | `/auth/signup` | Creates an account. The password is hashed on the server. Returns a login `token` |
| `POST` | `/auth/login` | Checks the username and password. Rate limited. Returns a login `token` |
| `GET` | `/test` | Health check |

**Login token**

`/receive` and `/save_fcm_token` need the header `Authorization: Bearer <token>`. Get the token from the `token` field of the `/auth/login` response. The server returns 401 for a missing, bad or expired token. It returns 403 if the token belongs to another user than the `userId` (for `/receive`) or `username` (for `/save_fcm_token`) in the body.

**`/receive` request body**

```json
{
  "userId": "string",
  "heartRate": 95,
  "accelerometer": [0.1, -0.2, 0.98]
}
```

`heartRate` is a number from 0 to 300. `accelerometer` is `[x, y, z]` in g (or an object with `x`, `y`, `z`). The server returns 400 for bad input and 404 for an unknown `userId`.

**`/save_fcm_token` request body**

```json
{ "username": "string", "token": "string" }
```

### Detection

`DETECTION_MODE` picks the detector. The default is `threshold`.

- `threshold`: `utils/hyper_detection.py` flags a hyper condition when the heart rate is above `HR_THRESHOLD_BPM` (default 110).
- `lstm`: `utils/detectors.py` and `utils/lstm_model.py` run the model in `models/` on a sliding window of 30 readings at 1 Hz.

When a reading is hyper, `utils/notifier.py` looks up the user's FCM token. It sends a push notification to the ACMS Caregiver App. It also writes the alert to the `{username}_alerts` collection.

---

## 📁 Project structure

```
Backend/
├── app.py                    Flask app entry point (loads .env, starts Firebase, registers routes)
├── routes/routes.py          API endpoints
├── routes/auth.py            /auth/signup and /auth/login
├── firebase/firebase_config.py   Firebase Admin initialization from FIREBASE_CREDENTIALS
├── firestore_service/        Firestore read/write helpers
├── utils/hyper_detection.py  Threshold detection
├── utils/detectors.py        Detector selection (threshold or LSTM)
├── utils/lstm_model.py       LSTM model, run in numpy
├── utils/notifier.py         FCM push notifications and alert history
├── data/data_model.py        Sensor data model
├── models/                   Trained LSTM weights
├── tests/                    pytest tests
├── requirements.txt
├── requirements-dev.txt      Adds pytest
├── Procfile                  Gunicorn start command
└── .env.example              Template for the environment variables
```

---

## 🔐 Environment variables

See `.env.example` for all variables: `FIREBASE_CREDENTIALS`, `HOST`, `PORT`, `CORS_ORIGINS`, `ALERT_COOLDOWN_SECONDS`, `AUTH_SECRET_KEY`, `AUTH_TOKEN_MAX_AGE_SECONDS`, `TRUSTED_PROXY_HOPS`, `DETECTION_MODE`, `HR_THRESHOLD_BPM`, `LSTM_THRESHOLD`.

`AUTH_SECRET_KEY` signs the login tokens. In production, set a long random value, for example `python -c "import secrets; print(secrets.token_urlsafe(48))"`. If it is unset, the server makes a random key at start and logs a warning. All tokens stop working at each restart. `AUTH_TOKEN_MAX_AGE_SECONDS` is the token lifetime. The default is 30 days.

`TRUSTED_PROXY_HOPS` is the number of reverse proxies in front of the API. The default is 0. Set it to 1 on Railway, Render or behind one reverse proxy. Without it, the login rate limit sees the proxy address for every user.

`CORS_ORIGINS` is a comma separated list. If it is unset, the API allows only `http://localhost:5173` and `http://127.0.0.1:5173`. Set `CORS_ORIGINS=*` to allow every origin.
Full guides: `../docs/LOCAL_SETUP.md`, `../docs/DEPLOYMENT.md`.

### Firebase key

| Key | Value |
|---|---|
| `FIREBASE_CREDENTIALS` | Firebase service-account JSON key, **base64-encoded on one line** |

The credentials are **not** included in this folder for security. Get them from the
author, or create a key in **Firebase Console → Project settings → Service accounts →
Generate new private key** and encode it:

```bash
base64 -w 0 service-account.json        # Linux
base64 -i service-account.json          # macOS
```

---

## 💻 Run locally

```bash
cd Backend
cp .env.example .env              # then paste the base64 value after FIREBASE_CREDENTIALS=
python -m venv .venv
source .venv/bin/activate         # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
python app.py                     # http://localhost:5000
```

Run the tests:

```bash
python -m pytest -q
```

Test it:

```bash
curl http://localhost:5000/test
```

---

## ☁️ Deploy

1. Push the repository to GitHub.
2. Create a service on a Python host. Set the root directory to `Backend`.
3. Add the variable `FIREBASE_CREDENTIALS` with the base64 value. Set `CORS_ORIGINS` to your web app URL.
4. Set the build command: `pip install -r requirements.txt`.
5. Set the start command: `gunicorn -w 1 --threads 8 -b 0.0.0.0:$PORT app:app` (also in `Procfile`).
6. Generate a public domain, for example `https://your-backend.example.com`.

Use one worker. The detector and the alert cooldown keep their state in memory. More workers split that state.

To use the new URL, set `VITE_BACKEND_URL` in the Frontend. In the Caregiver App, set the `backendUrl` Gradle property.
