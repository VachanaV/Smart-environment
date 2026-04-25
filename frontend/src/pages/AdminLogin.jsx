import { useState } from "react";
import { useNavigate } from "react-router-dom";

export default function AdminLogin() {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const navigate = useNavigate();

  // ✅ UPDATED LOGIN (accepts any non-empty input)
  const login = () => {
    if (username.trim() && password.trim()) {
      localStorage.setItem("admin", "true");
      navigate("/dashboard");
    } else {
      alert("Please enter username and password");
    }
  };

  return (
    <div className="min-h-screen flex flex-col bg-gray-100">

      {/* 🔷 TOP GOV HEADER */}
      <div className="bg-blue-900 text-white text-center py-4 shadow">
        <h1 className="text-xl font-bold">
          Bruhat Bengaluru Mahanagara Palike
        </h1>
        <p className="text-sm">Smart Environmental Monitoring System</p>
      </div>

      {/* 🏙️ CENTER LOGIN */}
      <div className="flex flex-1 items-center justify-center">

        <div className="bg-white shadow-xl rounded-xl w-[380px] p-6 border">

          {/* 🔐 TITLE */}
          <h2 className="text-xl font-semibold mb-4 text-center text-gray-700">
            🔑 Admin Sign In
          </h2>

          {/* USERNAME */}
          <div className="mb-3">
            <label className="text-sm text-gray-600">Username</label>
            <input
              type="text"
              placeholder="Enter username"
              className="w-full border p-2 rounded mt-1 focus:outline-none focus:ring-2 focus:ring-blue-400"
              onChange={(e) => setUsername(e.target.value)}
            />
          </div>

          {/* PASSWORD */}
          <div className="mb-3">
            <label className="text-sm text-gray-600">Password</label>
            <input
              type="password"
              placeholder="Enter password"
              className="w-full border p-2 rounded mt-1 focus:outline-none focus:ring-2 focus:ring-blue-400"
              onChange={(e) => setPassword(e.target.value)}
            />
          </div>

          {/* REMEMBER */}
          <div className="flex items-center mb-4">
            <input type="checkbox" className="mr-2" />
            <span className="text-sm text-gray-600">Remember me</span>
          </div>

          {/* BUTTON */}
          <button
            onClick={login}
            className="w-full bg-blue-700 text-white py-2 rounded hover:bg-blue-800 transition"
          >
            Sign In
          </button>

          {/* FOOTER */}
          <p className="text-center text-xs text-gray-500 mt-4">
            © 2026 Smart Env • Government Dashboard
          </p>

        </div>
      </div>

    </div>
  );
}