# Firebase setup

This guide sets up Firebase from zero for ACMS. Never commit key files.

## 1. Create the project

1. Open the [Firebase console](https://console.firebase.google.com).
2. Click **Add project**.
3. Enter a name. Finish the wizard.

## 2. Enable Cloud Firestore

1. Open **Build**, then **Firestore Database**.
2. Click **Create database**.
3. Choose **Production mode**.
4. Choose a region near you. You cannot change it later.

## 3. Collections used by the code

Firestore creates collections on the first write. You do not create them by hand.

| Collection | Document | Fields | Written by | Read by |
|---|---|---|---|---|
| `users` | auto ID | `id` string, `username` string, `email` string, `password_hash` string | Backend `/auth` | Backend |
| `{username}_sensor_data` | auto ID | `userId` string, `heartRate` number, `accelerometer` array of 3 numbers, `timestamp` string, `received_at` server timestamp | Backend `/receive` | Caregiver app |
| `{username}_alerts` | auto ID | `title` string, `body` string, `timestamp` number (ms), `unread` boolean, `heartRate` string, `accelerometer` string, `serverTimestamp`, `userId` string | Backend, when it sends an alert | Caregiver app |
| `fcm_tokens` | `{username}` | `token` string | Backend `/save_fcm_token` | Backend |

The `Dashboard` screen sorts by `received_at`. The `{username}_alerts` list sorts by `timestamp`.
Firestore may ask for an index. Open the link in the error message to create it.

## 4. Create the backend key

1. Open **Project settings**, then **Service accounts**.
2. Click **Generate new private key**. Save the JSON file outside the repository.
3. Encode it: `base64 -w 0 service-account.json`.
4. Put the output in `Backend/.env` as `FIREBASE_CREDENTIALS=<value>`.
5. Delete the JSON file when you finish, or store it in a password manager.
6. Never commit the key. The `.gitignore` blocks `.env` and `*firebase-adminsdk*.json`.

## 5. Register the Android apps

1. Open **Project settings**, then **Your apps**, then **Add app**, then Android.
2. Enter the package name `com.example.fypfirebaseapp` (the Caregiver app).
3. Download `google-services.json`.
4. Put it in `ACMS_Caregiver_App/app/`. Git ignores it.
5. For CI, run `base64 -w 0 google-services.json`. Save the output as the GitHub secret `CAREGIVER_GOOGLE_SERVICES_JSON`.

The Connect app (`com.example.acmsconnectapp`) does not use Firebase. Do not register it.

## 6. Cloud Messaging

1. Do nothing to turn on FCM. It is on by default.
2. The backend sends pushes with `firebase-admin`. It uses the service-account key from step 4.
3. The Caregiver app sends its FCM token to `/save_fcm_token` after login.

## 7. Firestore rules

The file `firestore.rules` in the repository root is a starting point.
It blocks all client access to `users` and `fcm_tokens`.
It lets the Caregiver app read `{username}_sensor_data` and read `{username}_alerts`. Only the backend creates alerts.
The backend uses the Admin SDK. Rules do not apply to it.

The Caregiver app does not use Firebase Auth. The rules cannot limit one user to their own data.
Add Firebase Auth later to close this gap.

Deploying the rules is a manual step. Follow these steps:

1. Open the **Rules Playground** in the Firestore console. Test the Caregiver app reads and writes.
2. Run `npm i -g firebase-tools` and `firebase login`.
3. Run `firebase deploy --only firestore:rules` in the repository root.
4. Test the apps again. Roll back in the console if something breaks.
