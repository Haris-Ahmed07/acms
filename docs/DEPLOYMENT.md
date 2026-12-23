# Deployment

This guide lists what to change when you move from local to a public host.

## Backend

1. Choose any Python host. The `Backend/Procfile` runs Gunicorn.
2. Set the root directory to `Backend`.
3. Set the build command: `pip install -r requirements.txt`.
4. Set these environment variables:
   - `FIREBASE_CREDENTIALS`: base64 of the service-account key.
   - `CORS_ORIGINS`: the web app URL, for example `https://your-app.example.com`.
   - `PORT`: most hosts set it for you.
   - `AUTH_SECRET_KEY`: a long random value. Make one with `python -c "import secrets; print(secrets.token_urlsafe(48))"`. Without it, all login tokens reset at each restart.
   - `AUTH_TOKEN_MAX_AGE_SECONDS`: optional. The default is 30 days.
   - `TRUSTED_PROXY_HOPS`: set it to `1` on Railway, Render or behind one reverse proxy. The default is `0`.
   - `ALERT_COOLDOWN_SECONDS`: optional.
   - `DETECTION_MODE`: `threshold` (default) or `lstm`.
   - `HR_THRESHOLD_BPM` and `LSTM_THRESHOLD`: optional.
5. Deploy. Open `https://<backend-host>/test` to check it.

The LSTM detector keeps each child's last readings in memory, in each Gunicorn worker. The `Procfile` starts one worker with eight threads, so one child's readings stay in one window. Keep one worker. More workers split the readings and the alert cooldown.

## Frontend

1. Use Vercel or any static host.
2. Set the root directory to `Frontend`. Set the build command to `npm run build`. Set the output to `dist`.
3. Set `VITE_BACKEND_URL` to the public backend URL.
4. Add an SPA rewrite: send every path to `/index.html`. On Vercel, add `vercel.json` with a rewrite from `/(.*)` to `/`.
5. Redeploy after each variable change. Vite builds the values into the files.

## Android

1. Open the repository **Settings**, then **Secrets and variables**, then **Actions**.
2. Add the secret `CAREGIVER_GOOGLE_SERVICES_JSON` (base64 of `google-services.json`).
3. Add the variable `BACKEND_URL` with the public backend URL.
4. Add the variable `WEB_APP_URL` with the public web app URL.
5. Run `git tag v1.0.0 && git push origin v1.0.0`.
6. Download the APKs from the GitHub Release.

The release workflow builds debug APKs. Add a signing config for Play Store builds.

## GitHub secrets and variables

| Name | Type | Used by |
|---|---|---|
| `CAREGIVER_GOOGLE_SERVICES_JSON` | Secret | CI and release. |
| `BACKEND_URL` | Variable | Release. Sets `-PbackendUrl`. |
| `WEB_APP_URL` | Variable | Release. Sets `-PwebAppUrl`. |

CI needs no backend or Firebase secret. The tests use mocks.

## Checklist

| What to change | Where |
|---|---|
| Public backend URL (web app) | `VITE_BACKEND_URL` on the frontend host. |
| Public backend URL (Caregiver app) | Repository variable `BACKEND_URL`, or `-PbackendUrl`. |
| Public web app URL (Connect app) | Repository variable `WEB_APP_URL`, or `-PwebAppUrl`. |
| Allowed web origin | `CORS_ORIGINS` on the backend host. |
| Firebase key | `FIREBASE_CREDENTIALS` on the backend host. |
| Android Firebase config | Secret `CAREGIVER_GOOGLE_SERVICES_JSON`. |
| Firestore rules | Manual deploy. See [FIREBASE_SETUP.md](FIREBASE_SETUP.md). |
