/**
 * Main Application Component
 * 
 * This is the root component of the ACMS Dashboard application.
 * It manages the application's routing, authentication state, and Web Bluetooth connections.
 * 
 * @module App
 */

import { useState, useEffect, useRef } from 'react';
import { BrowserRouter as Router } from 'react-router-dom';
import './index.css';
import Header from './components/Header';
import Footer from './components/Footer';
import MainScreen from './pages/MainScreen';

/**
 * Main App Component
 * 
 * @returns {JSX.Element} The root application component with routing and layout
 */
function App() {
  // State for managing user authentication status
  const [isLoggedIn, setIsLoggedIn] = useState(false);
  
  // State for tracking Web Bluetooth connection status
  const [, setIsConnected] = useState(false);
  
  // Ref to maintain Web Bluetooth connection instance
  const connectionRef = useRef(null);

  /**
   * Effect hook to check and set initial authentication state
   * - Runs once on component mount
   * - Retrieves login status from localStorage
   * - Updates isLoggedIn state based on stored value
   */
  useEffect(() => {
    const loginStatus = localStorage.getItem("isLoggedIn");
    setIsLoggedIn(loginStatus === "true");
  }, []);

  return (
    <Router>
      {/* Main application container with flex layout */}
      <div className="flex flex-col min-h-screen w-full bg-canvas">
        {/* Conditionally render Header when user is logged in */}
        {isLoggedIn && (
          <Header 
            setIsLoggedIn={setIsLoggedIn} 
            connectionRef={connectionRef} 
            setIsConnected={setIsConnected} 
          />
        )}
        
        {/* Main content area that grows to fill available space */}
        <main className="flex-grow">
          <MainScreen 
            isLoggedIn={isLoggedIn} 
            setIsLoggedIn={setIsLoggedIn} 
            connectionRef={connectionRef}
            setIsConnected={setIsConnected}
          />
        </main>
        
        {/* Conditionally render Footer when user is logged in */}
        {isLoggedIn && <Footer />}
      </div>
    </Router>
  );
}

export default App;