# ACMS Frontend (Web App)

React web app for the **Autistic Child Monitoring System (ACMS)**. It connects to the
**Bangle.js 2** smartwatch over **Web Bluetooth**, shows live heart-rate and
accelerometer charts, and sends the readings to the ACMS backend. On the phone it is
opened by the **ACMS Connect App**. It is deployed on Vercel.

## 👤 Author

| | |
|---|---|
| **Name** | Haris Ahmed |
| **CMS ID** | 023-21-0082 |
| **Email** | harisahmed.bscsf21@iba-suk.edu.pk |

---

## 🚀 Features

- **Login / Sign up** (`/`, `/signup`) — the backend stores the accounts (`/auth/signup`, `/auth/login`)
- **Home** (`/home`) — connect to the watch through **Puck.js** (Web Bluetooth)
- **Live charts** of heart rate and accelerometer (CanvasJS)
- **Sends data** to the backend: `POST <VITE_BACKEND_URL>/receive`, once per second

## 🛠️ Tech stack

React 19 · Vite 6 · Tailwind CSS 4 · React Router 7 · 
Axios · CanvasJS · Puck.js

---

## 📦 Requirements

- Node.js 20 or later and npm
- **Google Chrome** (desktop or Android) — Web Bluetooth does not work in Firefox or Safari
- A Bangle.js 2 watch to stream real data

---

## 🔐 Environment variables

The app reads the backend URL from a `.env` file. The file is not in the repository.
Copy the template and set the URL:

```bash
cp .env.example .env
```

```
VITE_BACKEND_URL=http://localhost:5000
```

---

## 💻 Run locally

```bash
cd Frontend
npm install
npm run dev
```

Open [http://localhost:5173](http://localhost:5173) in Chrome.
The dev server also listens on the LAN. Set `VITE_BACKEND_URL` in `.env` to the backend URL.
See `../docs/LOCAL_SETUP.md`.

## 📜 Scripts

| Command | Description |
|---|---|
| `npm run dev` | Start the development server |
| `npm run build` | Build for production into `dist/` |
| `npm run preview` | Preview the production build |
| `npm run lint` | Run ESLint |

---

## ☁️ Deploy on Vercel

1. Push this folder to a GitHub repository
2. On [vercel.com](https://vercel.com): **Add New → Project** → import the repo
   (Framework: **Vite**)
3. **Settings → Environment Variables** → add `VITE_BACKEND_URL` (the URL of your backend, for example `https://your-backend.example.com`)
4. Click **Deploy** (redeploy after changing variables, because Vite builds them in)

If the deployed URL changes, update `webAppUrl` in the ACMS Connect App.
