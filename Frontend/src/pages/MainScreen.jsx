/**
 * Main Screen Component
 * 
 * This component serves as the main routing container for the application.
 * It handles the routing between different pages and manages the authentication flow.
 * 
 * @module MainScreen
 */

import React, { useEffect } from "react";
import { Routes, Route, useNavigate } from "react-router-dom";
import Login from "./Login";
import Signup from "./Signup";
import Home from "./Home.jsx";

/**
 * MainScreen Component
 * 
 * Handles the main routing logic and authentication state management.
 * 
 * @param {Object} props - Component props
 * @param {boolean} props.isLoggedIn - Current authentication status
 * @param {Function} props.setIsLoggedIn - Function to update authentication status
 * @param {Object} props.connectionRef - Reference to Web Bluetooth connection
 * @param {Function} props.setIsConnected - Function to update connection status
 * @returns {JSX.Element} The main routing container component
 */
function MainScreen({ isLoggedIn, setIsLoggedIn, connectionRef, setIsConnected }) {
  // Hook for programmatic navigation
  const navigate = useNavigate();

  /**
   * Effect hook to check authentication status on component mount
   * - Verifies login status from localStorage
   * - Updates the isLoggedIn state
   * - Redirects to /home if user is logged in
   */
  useEffect(() => {
    const isLogged = localStorage.getItem("isLoggedIn");
    setIsLoggedIn(isLogged === "true");
    if (isLogged === "true") {
      navigate("/home");
    }
  }, [navigate, setIsLoggedIn]);

  return (
    // Main container with responsive background and layout
    <div className="w-full">
      {/* Application routes */}
      <Routes>
        {/* Default route - Login page */}
        <Route 
          path="/" 
          element={
            <Login 
              setIsLoggedIn={setIsLoggedIn} 
            />
          } 
        />
        
        {/* Signup route */}
        <Route 
          path="/signup" 
          element={
            <Signup 
              setIsLoggedIn={setIsLoggedIn} 
            />
          } 
        />
        
        {/* Protected home route - only accessible when logged in */}
        <Route 
          path="/home" 
          element={
            isLoggedIn ? (
              // Render Home component if user is logged in
              <Home 
                setIsLoggedIn={setIsLoggedIn} 
                connectionRef={connectionRef}
                setIsConnected={setIsConnected}
              />
            ) : (
              // Redirect to login if not authenticated
              <Login setIsLoggedIn={setIsLoggedIn} />
            )
          } 
        />
      </Routes>
    </div>
  );
}

export default MainScreen;
