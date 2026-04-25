import { useState } from "react";
import { useNavigate } from "react-router-dom";

export default function Login() {
  const navigate = useNavigate();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");

  const loginUser = () => {
    localStorage.setItem("role", "citizen");
    navigate("/home");
  };

  const loginAdmin = () => {
    localStorage.setItem("role", "admin");
    navigate("/admin/dashboard");
  };

  const submit = () => {
    if (!username || !password) {
      alert("Please enter username and password");
      return;
    }

    localStorage.setItem("role", "citizen");
    navigate("/home");
  };

  return (
    <div className="min-h-screen relative flex items-center justify-center overflow-hidden">

      {/* Background image */}
      <div
  className="absolute inset-0 bg-cover bg-center"
  style={{ backgroundImage: "url('https://c8.alamy.com/comp/TWNC4B/bangalore-karnataka-india-june-04-2019-building-of-the-bruhat-bengaluru-mahanagara-palike-or-bbmp-or-greater-bangalore-metropolitan-of-karnataka-TWNC4B.jpg')" }}
/>

      {/* Dark overlay */}
      <div className="absolute inset-0 bg-black/30" />

      {/* Login card */}
      <div className="relative z-10 bg-white w-[300px] h-[400px] rounded-xl shadow-lg p-6 border">

        {/* Logo/Icon */}
        <div className="flex justify-center mb-3">
          <div className="text-green-800 text-5xl">🏛️</div>
        </div>

        {/* Title */}
        <h1 className="text-2xl font-bold text-center text-green-800 mb-6">
          Smart Environmental <br />
          Monitoring System
        </h1>

        {/* Username */}
        <input
          type="text"
          placeholder="👤  Username"
          value={username}
          onChange={(e) => setUsername(e.target.value)}
          className="w-full border px-4 py-2.5 rounded-lg mb-4 text-sm focus:outline-none focus:ring-2 focus:ring-green-700"
        />

        {/* Password */}
        <input
          type="password"
          placeholder="🔒  Password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          className="w-full border px-4 py-3 rounded-lg mb-4 focus:outline-none focus:ring-2 focus:ring-green-600"
        />

        {/* Submit */}
        <button
          onClick={submit}
          className="w-full bg-green-800 text-white py-2.5 rounded-lg font-semibold tracking-wide hover:bg-green-900 transition"
        >
          SUBMIT
        </button>

        {/* Divider */}
        <div className="flex items-center gap-3 my-5">
  <div className="flex-1 h-[1px] bg-gray-300"></div>
  <span className="text-gray-500 text-sm">OR</span>
  <div className="flex-1 h-[1px] bg-gray-300"></div>
</div>

        {/* Role buttons */}
        <div className="grid grid-cols-2 gap-4">
          <button
            onClick={loginUser}
            className="bg-green-500 text-white py-3 rounded-lg font-bold hover:bg-green-900 transition"
          >
            👤 LOGIN AS USER
          </button>

          <button
            onClick={loginAdmin}
            className="bg-blue-900 text-white py-3 rounded-lg font-bold hover:bg-blue-950 transition"
          >
            🛡️ LOGIN AS ADMIN
          </button>
        </div>
      </div>
    </div>
  );
}