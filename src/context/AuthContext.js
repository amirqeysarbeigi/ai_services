import React, { createContext, useState, useEffect, useContext } from 'react';

const AuthContext = createContext(null);

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null); // null means not logged in, object means logged in
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // Check for stored user data first
    const checkStoredUser = () => {
      try {
        const storedUser = localStorage.getItem('user');
        const storedTimestamp = localStorage.getItem('loginTimestamp');

        if (storedUser && storedTimestamp) {
          const loginTime = parseInt(storedTimestamp);
          const currentTime = Date.now();
          const sessionDuration = 24 * 60 * 60 * 1000; // 24 hours in milliseconds

          // Check if session is still valid (within 24 hours)
          if (currentTime - loginTime < sessionDuration) {
            const userData = JSON.parse(storedUser);
            setUser(userData);
            setLoading(false);
            return true; // User found and session valid
          } else {
            // Session expired, clear storage
            localStorage.removeItem('user');
            localStorage.removeItem('loginTimestamp');
          }
        }
      } catch (error) {
        console.error('Error checking stored user:', error);
        localStorage.removeItem('user');
        localStorage.removeItem('loginTimestamp');
      }
      return false; // No valid stored user
    };

    // Check if we have a valid stored user first
    if (checkStoredUser()) {
      return; // User is logged in from storage, no need to check server
    }

    // If no stored user, check server session
    const checkLoginStatus = async () => {
      try {
        const response = await fetch('http://109.248.160.61/api/current_user', {
          method: 'GET',
          headers: {
            'Content-Type': 'application/json',
            'Access-Control-Allow-Credentials': 'true'
          },
          credentials: 'include',
        });

        if (response.ok) {
          const data = await response.json();
          setUser(data.user); // Set user if logged in
          // Store user data and timestamp
          localStorage.setItem('user', JSON.stringify(data.user));
          localStorage.setItem('loginTimestamp', Date.now().toString());
        } else {
          setUser(null); // Not logged in
        }
      } catch (error) {
        console.error('Error checking login status:', error);
        setUser(null); // Assume not logged in on error
      } finally {
        setLoading(false);
      }
    };

    checkLoginStatus();

    // Set up periodic session validation (every 30 minutes)
    const sessionCheckInterval = setInterval(async () => {
      if (user) {
        const response = await fetch('http://109.248.160.61/api/current_user', {
          method: 'GET',
          headers: {
            'Content-Type': 'application/json',
            'Access-Control-Allow-Credentials': 'true'
          },
          credentials: 'include',
        });

        if (!response.ok) {
          // Session expired on server, clear local storage
          setUser(null);
          localStorage.removeItem('user');
          localStorage.removeItem('loginTimestamp');
        }
      }
    }, 30 * 60 * 1000); // 30 minutes

    // Cleanup interval on unmount
    return () => clearInterval(sessionCheckInterval);
  }, [user]); // Run when user changes

  const login = (userData) => {
    setUser(userData);
    // Store user data and timestamp in localStorage
    localStorage.setItem('user', JSON.stringify(userData));
    localStorage.setItem('loginTimestamp', Date.now().toString());
  };

  const logout = async () => {
    try {
      const response = await fetch('http://109.248.160.61/api/logout', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Access-Control-Allow-Credentials': 'true'
        },
        credentials: 'include',
      });

      if (response.ok) {
        console.log('Logout successful');
      } else {
        console.error('Logout failed');
      }
    } catch (error) {
      console.error('Error during logout:', error);
    } finally {
      // Always clear frontend state and localStorage regardless of server response
      setUser(null);
      localStorage.removeItem('user');
      localStorage.removeItem('loginTimestamp');
    }
  };

  // Function to refresh session if needed
  const refreshSession = async () => {
    try {
      const response = await fetch('http://109.248.160.61/api/current_user', {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
          'Access-Control-Allow-Credentials': 'true'
        },
        credentials: 'include',
      });

      if (response.ok) {
        const data = await response.json();
        setUser(data.user);
        localStorage.setItem('user', JSON.stringify(data.user));
        localStorage.setItem('loginTimestamp', Date.now().toString());
        return true;
      } else {
        // Session expired on server, clear local storage
        setUser(null);
        localStorage.removeItem('user');
        localStorage.removeItem('loginTimestamp');
        return false;
      }
    } catch (error) {
      console.error('Error refreshing session:', error);
      return false;
    }
  };

  return (
    <AuthContext.Provider value={{ user, isAuthenticated: !!user, loading, login, logout, refreshSession }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};