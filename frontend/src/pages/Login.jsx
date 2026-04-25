import { useState } from "react";
import { useNavigate } from "react-router-dom";
import API from "../services/api";

export default function Login() {
  const navigate = useNavigate();
  const [step, setStep] = useState(1); // Step 1: Phone | Step 2: OTP + Password
  const [phone, setPhone] = useState("");
  const [otp, setOtp] = useState("");
  const [password, setPassword] = useState("");
  const [devOtp, setDevOtp] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [selectedRole, setSelectedRole] = useState("local_user");

  const roleMap = {
    local_user: "citizen",
    worker_team: "worker"
  };

  const roles = [
    { id: "local_user", label: "Local User", icon: "👤" },
    { id: "worker_team", label: "Worker Team", icon: "🛠️" },
    { id: "admin", label: "Admin", icon: "🔐" }
  ];

  const handleSendOTP = async (e) => {
    e.preventDefault();
    setError("");

    if (!phone.trim()) {
      setError("Phone number is required");
      return;
    }

    const phoneDigits = phone.replace(/[- ]/g, "");
    if (!/^[0-9]{10}$/.test(phoneDigits)) {
      setError("Phone number must be 10 digits");
      return;
    }

    setLoading(true);

    try {
      const response = await API.post("/send-otp", { phone: phoneDigits });

      console.log("OTP sent:", response.data);
      console.log("📱 DEV: OTP is", response.data.otp_dev); // Development mode

      if (response.data?.otp_dev) {
        setDevOtp(response.data.otp_dev);
      } else {
        setDevOtp("");
      }

      setStep(2);
      setError("");
    } catch (err) {
      console.error("Send OTP error:", err);

      if (err.response?.data?.error) {
        setError(err.response.data.error);
      } else {
        setError("Failed to send OTP. Please try again.");
      }
    } finally {
      setLoading(false);
    }
  };

  const handleVerifyOTP = async (e) => {
    e.preventDefault();
    setError("");

    if (!otp.trim() || !password.trim()) {
      setError("OTP and password are required");
      return;
    }

    if (otp.length !== 6) {
      setError("OTP must be 6 digits");
      return;
    }

    setLoading(true);

    try {
      const response = await API.post("/verify-otp", {
        phone: phone.replace(/[- ]/g, ""),
        otp: otp.trim(),
        password: password.trim(),
        role: roleMap[selectedRole]
      });

      console.log("Login successful:", response.data);

      // Save token and user data
      localStorage.setItem("token", response.data.token);
      localStorage.setItem("role", response.data.role);
      localStorage.setItem("user_id", response.data.user_id);
      localStorage.setItem("user_name", response.data.name);
      localStorage.setItem("user_phone", response.data.phone);

      // Show success
      alert(`✅ Welcome back, ${response.data.name}!`);

      // Redirect based on role
      if (response.data.role === "admin") {
        navigate("/admin/dashboard");
      } else if (response.data.role === "worker") {
        navigate("/worker/dashboard");
      } else {
        navigate("/home");
      }
    } catch (err) {
      console.error("Verify OTP error:", err);

      if (err.response?.data?.error) {
        setError(err.response.data.error);
      } else {
        setError("Login failed. Please check OTP and password.");
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen relative flex items-center justify-center overflow-hidden px-4 py-8">
      {/* Background image */}
      <div
        className="absolute inset-0 bg-cover bg-center"
        style={{
          backgroundImage:
            "url('https://c8.alamy.com/comp/TWNC4B/bangalore-karnataka-india-june-04-2019-building-of-the-bruhat-bengaluru-mahanagara-palike-or-bbmp-or-greater-bangalore-metropolitan-of-karnataka-TWNC4B.jpg')"
        }}
      />

      {/* Dark overlay */}
      <div className="absolute inset-0 bg-emerald-950/35" />

      {/* Login card */}
      <div className="relative z-10 w-full max-w-lg rounded-3xl border border-white/70 bg-gradient-to-br from-white/95 to-emerald-50/95 p-6 shadow-[0_22px_55px_rgba(3,28,18,0.45)] sm:p-8">
        {/* Logo/Icon */}
        <div className="flex justify-center mb-4">
          <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-emerald-700/85 text-3xl shadow-lg shadow-emerald-900/40">
            🌿
          </div>
        </div>

        {/* Title */}
        <h1 className="text-2xl sm:text-3xl font-bold text-center text-emerald-900 mb-1">
          Smart Environmental <br />
          Monitoring System
        </h1>
        <p className="text-center text-emerald-700 text-sm mb-5">
          {step === 1 ? "Select your role to continue" : "Complete your login"}
        </p>

        {/* Step 1: Phone & Role Selection */}
        {step === 1 && (
          <>
            {/* Role selection */}
            <div className="grid grid-cols-3 gap-2 mb-5">
              {roles.map((role) => {
                const isActive = selectedRole === role.id;

                return (
                  <button
                    key={role.id}
                    type="button"
                    onClick={() => {
                      if (role.id === "admin") {
                        navigate("/admin/login");
                        return;
                      }
                      setSelectedRole(role.id);
                    }}
                    className={`rounded-2xl border px-2 py-3 text-center transition-all duration-200 ${
                      isActive
                        ? "border-emerald-400 bg-emerald-50/90 shadow-[0_0_20px_rgba(16,185,129,0.45)] scale-[1.03]"
                        : "border-white/45 bg-white/25 hover:-translate-y-0.5 hover:scale-[1.02] hover:bg-white/35"
                    }`}
                  >
                    <div className="text-xl leading-none mb-1">{role.icon}</div>
                    <div className="text-[11px] sm:text-xs font-semibold text-emerald-950 leading-tight">
                      {role.label}
                    </div>
                  </button>
                );
              })}
            </div>

            {/* Error message */}
            {error && (
              <div className="mb-4 p-3 rounded-xl bg-red-50 border border-red-200">
                <p className="text-sm text-red-700">{error}</p>
              </div>
            )}

            <form onSubmit={handleSendOTP}>
              {/* Phone */}
              <input
                type="tel"
                placeholder="Enter Phone Number (10 digits)"
                value={phone}
                onChange={(e) => {
                  setPhone(e.target.value);
                  setError("");
                }}
                className="w-full border border-white/40 bg-white/70 px-4 py-3 rounded-2xl mb-4 text-sm text-emerald-950 placeholder:text-emerald-800/60 focus:outline-none focus:ring-2 focus:ring-emerald-400/90 focus:border-emerald-300 transition duration-200"
              />

              {/* Send OTP Button */}
              <button
                type="submit"
                disabled={loading}
                className="w-full rounded-2xl bg-emerald-700 text-white py-3 font-semibold tracking-wide shadow-lg shadow-emerald-900/35 transition-all duration-300 hover:-translate-y-0.5 hover:scale-[1.01] hover:bg-emerald-800 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {loading ? "Sending OTP..." : "Send OTP"}
              </button>
            </form>
          </>
        )}

        {/* Step 2: OTP & Password */}
        {step === 2 && (
          <>
            {/* Error message */}
            {error && (
              <div className="mb-4 p-3 rounded-xl bg-red-50 border border-red-200">
                <p className="text-sm text-red-700">{error}</p>
              </div>
            )}

            <div className="mb-4 p-3 rounded-xl bg-blue-50 border border-blue-200">
              <p className="text-xs text-blue-700">
                📱 OTP sent to {phone}
              </p>
              {devOtp && (
                <p className="text-xs text-blue-800 mt-1 font-semibold">
                  Dev OTP: {devOtp}
                </p>
              )}
            </div>

            <form onSubmit={handleVerifyOTP}>
              {/* OTP */}
              <input
                type="text"
                placeholder="Enter 6-digit OTP"
                value={otp}
                onChange={(e) => {
                  setOtp(e.target.value.replace(/\D/g, "").slice(0, 6));
                  setError("");
                }}
                maxLength="6"
                className="w-full border border-white/40 bg-white/70 px-4 py-3 rounded-2xl mb-3 text-sm text-emerald-950 placeholder:text-emerald-800/60 focus:outline-none focus:ring-2 focus:ring-emerald-400/90 focus:border-emerald-300 transition duration-200"
              />

              {/* Password */}
              <input
                type="password"
                placeholder="Enter Your Password"
                value={password}
                onChange={(e) => {
                  setPassword(e.target.value);
                  setError("");
                }}
                className="w-full border border-white/40 bg-white/70 px-4 py-3 rounded-2xl mb-4 text-sm text-emerald-950 placeholder:text-emerald-800/60 focus:outline-none focus:ring-2 focus:ring-emerald-400/90 focus:border-emerald-300 transition duration-200"
              />

              {/* Login Button */}
              <button
                type="submit"
                disabled={loading}
                className="w-full rounded-2xl bg-emerald-700 text-white py-3 font-semibold tracking-wide shadow-lg shadow-emerald-900/35 transition-all duration-300 hover:-translate-y-0.5 hover:scale-[1.01] hover:bg-emerald-800 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {loading ? "Logging in..." : "Login"}
              </button>

              {/* Back button */}
              <button
                type="button"
                onClick={() => {
                  setStep(1);
                  setOtp("");
                  setPassword("");
                  setDevOtp("");
                  setError("");
                }}
                className="w-full mt-3 rounded-2xl border border-emerald-600 text-emerald-700 py-2 font-semibold tracking-wide transition-all duration-300 hover:bg-emerald-50"
              >
                ← Back to Phone
              </button>
            </form>
          </>
        )}

        {/* Register Link */}
        <div className="mt-4 text-center">
          <p className="text-sm text-emerald-700">
            Don't have an account?{" "}
            <button
              onClick={() => navigate(selectedRole === "worker_team" ? "/worker/register" : "/register")}
              className="font-semibold text-emerald-700 hover:text-emerald-800 transition"
            >
              {selectedRole === "worker_team" ? "Register worker" : "Register here"}
            </button>
          </p>
        </div>
      </div>
    </div>
  );
}