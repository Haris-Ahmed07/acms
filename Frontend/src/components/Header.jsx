import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { FaUserCircle } from 'react-icons/fa';
import { FaHeartPulse } from 'react-icons/fa6';
import { clearSession } from '../js/auth';

/**
 * Header Component
 * 
 * A navigation header component that displays the application title and user profile controls.
 * Handles user authentication state and provides logout functionality.
 * 
 * @param {Object} props - Component props
 * @param {Function} props.setIsLoggedIn - Function to update authentication state
 * @param {Object} props.connectionRef - Reference to the Web Bluetooth connection
 * @param {Function} props.setIsConnected - Function to update connection status
 * @returns {JSX.Element} A header element with navigation and user controls
 */
const Header = ({ setIsLoggedIn, connectionRef, setIsConnected }) => {
  // State for storing the current user's username
  const [username, setUsername] = useState("");
  
  // State to control the visibility of the user dropdown menu
  const [showDropdown, setShowDropdown] = useState(false);
  
  // Hook for programmatic navigation
  const navigate = useNavigate();

  /**
   * Handles the logout process:
   * - Clears authentication data from localStorage
   * - Closes Web Bluetooth connection if it exists
   * - Updates application state
   * - Redirects to login page
   */
  const handleLogout = () => {
    // Clear authentication data from localStorage
    clearSession();

    // Close Web Bluetooth connection if it exists
    if (connectionRef && connectionRef.current) {
      connectionRef.current.close();
      connectionRef.current = undefined;
      setIsConnected(false);
    }

    // Update auth state and redirect to login page
    setIsLoggedIn(false);
    navigate("/");
  };

  /**
   * Effect hook to check authentication status and load user data on component mount
   * - Retrieves login status from localStorage
   * - Loads and parses user data if authenticated
   * - Sets the username in component state
   */
  useEffect(() => {
    const loginStatus = localStorage.getItem("isLoggedIn");
    if (loginStatus === "true") {
      const savedUser = localStorage.getItem('user');
      if (savedUser) {
        try {
          const parsedUser = JSON.parse(savedUser);
          setUsername(parsedUser.username || "");
        } catch (e) {
          console.error("Error parsing user from localStorage:", e);
        }
      }
    }
  }, []); // Empty dependency array ensures this runs only once on mount

  return (
    <header className="sticky top-0 z-40 w-full border-b border-line bg-white">
      <div className="mx-auto flex h-16 max-w-5xl items-center justify-between px-4">
        <div className="flex items-center gap-3">
          <span
            className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-tint text-brand"
            aria-hidden="true"
          >
            <FaHeartPulse size={20} />
          </span>
          <h1 className="text-lg font-bold">ACMS Dashboard</h1>
        </div>

        <div className="relative">
          <button
            type="button"
            className="flex h-11 items-center gap-2 rounded-xl border border-line bg-white px-3 text-ink hover:bg-brand-tint"
            onClick={() => setShowDropdown(!showDropdown)}
            aria-label="User menu"
            aria-expanded={showDropdown}
            aria-haspopup="menu"
          >
            <FaUserCircle size={24} className="text-brand" />
            <span className="hidden max-w-[8rem] truncate text-sm font-medium sm:inline">{username}</span>
          </button>

          {showDropdown && (
            <div
              className="absolute right-0 top-14 z-50 w-48 rounded-2xl border border-line bg-white p-3 shadow-lg"
              role="menu"
            >
              <p className="label mb-1">Signed in as</p>
              <p className="mb-3 truncate text-sm font-medium">{username}</p>
              <button
                type="button"
                onClick={handleLogout}
                className="btn btn-secondary w-full !min-h-10 !text-status-hyper"
                role="menuitem"
              >
                Logout
              </button>
            </div>
          )}
        </div>
      </div>
    </header>
  );
};

export default Header;
