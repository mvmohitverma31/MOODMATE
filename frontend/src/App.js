import React, { useState, useEffect } from "react";
import { BrowserRouter as Router, Routes, Route, Navigate } from "react-router-dom";
import Onboarding from "./components/Onboarding";
import ChatView from "./components/ChatView";
import Insights from "./components/Insights";
import Journey from "./components/Journey";
import "./App.css";

function App() {
  const [userId, setUserId] = useState(null);
  const [userName, setUserName] = useState('');

  useEffect(() => {
    // Load from local storage on mount
    const savedUserId = localStorage.getItem('moodmate_user_id');
    const savedUserName = localStorage.getItem('moodmate_user_name');
    if (savedUserId) {
      setUserId(parseInt(savedUserId, 10));
    }
    if (savedUserName) {
      setUserName(savedUserName);
    }
  }, []);

  const handleLogin = (id, name) => {
    setUserId(id);
    setUserName(name);
    localStorage.setItem('moodmate_user_id', id);
    localStorage.setItem('moodmate_user_name', name);
  };

  return (
    <Router>
      <Routes>
        <Route 
          path="/" 
          element={
            userId ? <Navigate to="/chat" replace /> : <Onboarding onLogin={handleLogin} />
          } 
        />
        <Route 
          path="/chat" 
          element={
            userId ? <ChatView userId={userId} userName={userName} /> : <Navigate to="/" replace />
          } 
        />
        <Route 
          path="/insights" 
          element={
            userId ? <Insights userId={userId} /> : <Navigate to="/" replace />
          } 
        />
        <Route 
          path="/journey" 
          element={
            userId ? <Journey userId={userId} /> : <Navigate to="/" replace />
          } 
        />
      </Routes>
    </Router>
  );
}

export default App;
