/**
 * Signup Component
 * 
 * Handles user registration by collecting user details and sending them to the backend.
 * Includes form validation, duplicate checking, and error handling.
 * 
 * @module Signup
 */

import React, { useState, useEffect } from "react";
import { signupUser, saveSession } from "../js/auth";
import { useNavigate } from 'react-router-dom';
import AuthLayout from '../components/AuthLayout';
import PasswordInput from '../components/PasswordInput';
import Spinner from '../components/Spinner';

/**
 * Signup Component
 * 
 * @param {Object} props - Component props
 * @param {Function} props.setIsLoggedIn - Function to update authentication state
 * @returns {JSX.Element} The signup form component
 */
function Signup({ setIsLoggedIn }) {
    // Form state
    const [username, setUsername] = useState("");
    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [confirmPassword, setConfirmPassword] = useState("");
    
    // Error states
    const [error, setError] = useState("");
    const [usernameError, setUsernameError] = useState("");
    const [emailError, setEmailError] = useState("");
    const [isShaking, setIsShaking] = useState(false);
    const [isLoading, setIsLoading] = useState(false);

    // Navigation hook
    const navigate = useNavigate();

    /**
     * Effect hook to validate email format
     * - Runs when email changes
     * - Validates email format using regex
     * - Updates emailError state accordingly
     */
    useEffect(() => {
        const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        if (email && !emailRegex.test(email)) {
            setEmailError("Invalid email format");
        } else {
            setEmailError("");
        }
    }, [email]);

    /**
     * Handles form submission
     * - Validates form inputs
     * - Creates the user through the backend
     * - Handles success/error states
     * 
     * @param {Event} e - Form submission event
     */
    const handleSubmit = async (e) => {
        e.preventDefault();

        // Validate form before submission
        if (emailError || usernameError) {
            setError("Fix the errors above before submitting.");
            triggerShake();
            return;
        }

        // Check password match
        if (password !== confirmPassword) {
            setError("Passwords do not match");
            triggerShake();
            return;
        }

        setIsLoading(true);
        try {
            // The server hashes the password and checks username/email uniqueness
            const user = await signupUser(username, email, password);
            saveSession(user);
            setIsLoggedIn(true);
            navigate("/home");
        } catch (err) {
            console.error("Signup Error:", err);
            // The server is the source of truth for duplicates
            if (err.status === 409 && /username/i.test(err.message)) {
                setUsernameError(err.message);
            } else if (err.status === 409 && /email/i.test(err.message)) {
                setEmailError(err.message);
            } else {
                setError(err.message || "Something went wrong while creating the user.");
            }
            setTimeout(() => setError(""), 3000);
        } finally {
            setIsLoading(false);
        }
    };

    /**
     * Triggers the shake animation and clears error after delay
     */
    const triggerShake = () => {
        setIsShaking(true);
        setTimeout(() => setIsShaking(false), 500);
        setTimeout(() => setError(""), 3000);
    };

    return (
        <AuthLayout title="Create account" subtitle="Join the ACMS Dashboard" shaking={isShaking}>
            <form onSubmit={handleSubmit} className="space-y-4">
                <div>
                    <label htmlFor="su-username" className="field-label">Username</label>
                    <input
                        id="su-username"
                        type="text"
                        value={username}
                        onChange={(e) => { setUsername(e.target.value); setUsernameError(""); }}
                        required
                        autoComplete="username"
                        aria-invalid={Boolean(usernameError)}
                        aria-describedby={usernameError ? "su-username-error" : undefined}
                        className="field-input"
                    />
                    {usernameError && <p id="su-username-error" className="field-error">{usernameError}</p>}
                </div>

                <div>
                    <label htmlFor="su-email" className="field-label">Email</label>
                    <input
                        id="su-email"
                        type="email"
                        value={email}
                        onChange={(e) => setEmail(e.target.value)}
                        required
                        autoComplete="email"
                        aria-invalid={Boolean(emailError)}
                        aria-describedby={emailError ? "su-email-error" : undefined}
                        className="field-input"
                    />
                    {emailError && <p id="su-email-error" className="field-error">{emailError}</p>}
                </div>

                <PasswordInput
                    id="su-password"
                    label="Password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    autoComplete="new-password"
                />
                <PasswordInput
                    id="su-confirm"
                    label="Confirm password"
                    value={confirmPassword}
                    onChange={(e) => setConfirmPassword(e.target.value)}
                    autoComplete="new-password"
                />

                <div role="alert" aria-live="assertive">
                    {error && <p className="field-error">{error}</p>}
                </div>

                <button type="submit" disabled={isLoading} className="btn btn-primary w-full">
                    {isLoading && <Spinner />}
                    {isLoading ? "Creating account..." : "Sign Up"}
                </button>
            </form>

            <p className="mt-6 text-center text-sm text-muted">
                Already have an account?{" "}
                <button
                    type="button"
                    onClick={() => navigate("/")}
                    className="rounded font-semibold text-brand-dark underline-offset-2 hover:underline"
                >
                    Back to Login
                </button>
            </p>
        </AuthLayout>
    );
}

export default Signup;
