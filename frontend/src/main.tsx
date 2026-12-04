import React from "react";
import ReactDOM from "react-dom/client";
import { Dashboard } from "./Dashboard";
import { AuthProvider, useAuth } from "./AuthContext";
import { LoginPage } from "./LoginPage";

function App() {
  const { user, api, logout } = useAuth();
  return user && api ? <Dashboard user={user} deviceService={api} logout={logout} /> : <LoginPage />;
}

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <AuthProvider><App /></AuthProvider>
  </React.StrictMode>
);
