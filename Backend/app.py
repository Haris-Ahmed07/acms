"""
Main application module for the FYP Backend.

This module initializes the Flask application, configures CORS,
sets up Firebase, and registers all API routes.
"""

from flask import Flask
from dotenv import load_dotenv
from flask_cors import CORS
from werkzeug.middleware.proxy_fix import ProxyFix
import os

# Load variables from a local .env file (no-op on a host where env vars are set in its dashboard)
load_dotenv()

# Import routes and Firebase configuration
from routes.routes import routes
from routes.auth import auth
from firebase.firebase_config import initialize_firebase

# Initialize Flask application
app = Flask(__name__)

DEFAULT_HOST = "0.0.0.0"
DEFAULT_PORT = 5000


# The local Vite dev server. Used when CORS_ORIGINS is not set.
DEFAULT_CORS_ORIGINS = ["http://localhost:5173", "http://127.0.0.1:5173"]


def parse_cors_origins(raw):
    """Turns a comma separated string into a list of origins.

    Unset or empty gives the local dev origins. Only an explicit "*" allows every origin.
    """
    origins = [origin.strip() for origin in (raw or "").split(",") if origin.strip()]
    if "*" in origins:
        return "*"
    return origins or list(DEFAULT_CORS_ORIGINS)


def read_trusted_proxy_hops():
    """Read TRUSTED_PROXY_HOPS from the environment; a bad or negative value gives 0."""
    raw = os.getenv("TRUSTED_PROXY_HOPS")
    if raw is None or not raw.strip():
        return 0
    try:
        hops = int(raw)
    except ValueError:
        hops = -1
    if hops < 0:
        print(f"Invalid TRUSTED_PROXY_HOPS={raw!r}, using 0")
        return 0
    return hops


# Behind a proxy (Railway, Render, nginx) request.remote_addr is the proxy. Trust that many hops
# of X-Forwarded-For so the login rate limiter sees the real client address. With no proxy the
# header comes from the client, so it must not be trusted: the default is 0.
TRUSTED_PROXY_HOPS = read_trusted_proxy_hops()
if TRUSTED_PROXY_HOPS > 0:
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=TRUSTED_PROXY_HOPS)

# Enable CORS for all routes. CORS_ORIGINS sets the allowed origins (comma separated).
CORS(app, origins=parse_cors_origins(os.getenv("CORS_ORIGINS")))

# Initialize Firebase before registering routes to ensure Firebase is ready
initialize_firebase()

# Register all API routes defined in the routes module
app.register_blueprint(routes)
app.register_blueprint(auth)

if __name__ == "__main__":
    host = os.getenv("HOST", DEFAULT_HOST)
    port = int(os.getenv("PORT", DEFAULT_PORT))
    # Start the Flask development server
    app.run(host=host, port=port, debug=False)