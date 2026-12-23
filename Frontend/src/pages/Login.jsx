/**
 * Login Component
 * 
 * Handles user authentication by verifying credentials with the backend.
 * Manages login state and redirects to the home page upon successful authentication.
 * 
 * @module Login
 */

import React, { useState, useEffect } from "react";
import { loginUser, saveSession } from "../js/auth";
import { useNavigate } from 'react-router-dom';
import AuthLayout from '../components/AuthLayout';
import PasswordInput from '../components/PasswordInput';
import Spinner from '../components/Spinner';

/**
 * Login Component
 * 
 * @param {Object} props - Component props
 * @param {Function} props.setIsLoggedIn - Function to update the authentication state
 * @returns {JSX.Element} The login form component
 */
function Login({ setIsLoggedIn }) {
  // State for form inputs and UI feedback
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [isShaking, setIsShaking] = useState(false);

  // Hook for programmatic navigation
  const navigate = useNavigate();

  /**
   * Effect hook to check for existing login session
   * - Checks for saved user data in localStorage
   * - Redirects to home if valid session exists
   * - Clears invalid session data if found
   */
  useEffect(() => {
    const savedUser = localStorage.getItem("user");
    if (localStorage.getItem("isLoggedIn") === "true" && savedUser && savedUser !== "undefined") {
      try {
        JSON.parse(savedUser);
        setIsLoggedIn(true);
        navigate("/home");
      } catch {
        // Clear invalid session data
        localStorage.removeItem("user");
        localStorage.removeItem("isLoggedIn");
      }
    }
  }, [setIsLoggedIn, navigate]);

  /**
   * Handles the form submission for user login
   * - Prevents default form submission
   - Validates credentials with the backend
   - Updates authentication state on success
   - Shows error feedback on failure
   * 
   * @param {Event} e - Form submission event
   */
  const handleSubmit = async (e) => {
    e.preventDefault();
    setIsLoading(true);

    try {
      // The server checks the password: the browser never sees other users' data.
      const user = await loginUser(username, password);
      saveSession(user);
      setIsLoggedIn(true);
      navigate("/home");
    } catch (err) {
      if (err.status === 401) {
        // Generic message from the server: do not reveal which part was wrong
        setError("Invalid username or password.");
        setIsShaking(true);
        setTimeout(() => setIsShaking(false), 500);
      } else {
        setError(err.message);
      }
      setTimeout(() => setError(""), 3000);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <AuthLayout title="Welcome back" subtitle="Sign in to the ACMS Dashboard" shaking={isShaking}>
      <form onSubmit={handleSubmit} className="space-y-4">
        <div>
          <label htmlFor="username" className="field-label">Username</label>
          <input
            id="username"
            type="text"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            required
            autoComplete="username"
            aria-invalid={Boolean(error)}
            className="field-input"
          />
        </div>

        <PasswordInput
          id="password"
          label="Password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          autoComplete="current-password"
        />

        <div role="alert" aria-live="assertive">
          {error && <p className="field-error">{error}</p>}
        </div>

        <button type="submit" disabled={isLoading} className="btn btn-primary w-full">
          {isLoading && <Spinner />}
          {isLoading ? "Signing in..." : "Login"}
        </button>
      </form>

      <p className="mt-6 text-center text-sm text-muted">
        New here?{" "}
        <button
          type="button"
          onClick={() => navigate("/signup")}
          className="rounded font-semibold text-brand-dark underline-offset-2 hover:underline"
        >
          Create an account
        </button>
      </p>
    </AuthLayout>
  );
}

export default Login;
