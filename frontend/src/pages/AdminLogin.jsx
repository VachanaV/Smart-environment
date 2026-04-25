import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import API from "../services/api";

export default function AdminLogin() {
  const navigate = useNavigate();
  const [step, setStep] = useState(1);
  const [phone, setPhone] = useState("");
  const [otp, setOtp] = useState("");
  const [password, setPassword] = useState("");
  const [devOtp, setDevOtp] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (localStorage.getItem("role") === "admin" && localStorage.getItem("token")) {
      navigate("/admin/dashboard");
    }
  }, [navigate]);

  const handleSendOTP = async (e) => {
    e.preventDefault();
    setError("");

    const phoneDigits = phone.replace(/\D/g, "");
    if (!/^[0-9]{10}$/.test(phoneDigits)) {
      setError("Phone number must be 10 digits");
      return;
    }

    setLoading(true);
    try {
      const response = await API.post("/admin/send-otp", { phone: phoneDigits });
      setDevOtp(response.data?.otp_dev || "");
      setStep(2);
    } catch (err) {
      setError(err.response?.data?.error || "Failed to send OTP");
    } finally {
      setLoading(false);
    }
  };

  const handleVerifyOTP = async (e) => {
    e.preventDefault();
    setError("");

    const phoneDigits = phone.replace(/\D/g, "");
    if (!otp.trim() || !password.trim()) {
      setError("OTP and password are required");
      return;
    }

    setLoading(true);
    try {
      const response = await API.post("/admin/verify-otp", {
        phone: phoneDigits,
        otp: otp.trim(),
        password: password.trim()
      });

      localStorage.setItem("token", response.data.token);
      localStorage.setItem("role", response.data.role);
      localStorage.setItem("user_id", response.data.admin_id);
      localStorage.setItem("user_name", response.data.name);
      localStorage.setItem("user_phone", response.data.phone);

      alert(`✅ Welcome back, ${response.data.name}!`);
      navigate("/admin/dashboard");
    } catch (err) {
      setError(err.response?.data?.error || "Admin login failed. Please check OTP and password.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen relative flex items-center justify-center overflow-hidden px-4 py-8">
      <div
        className="absolute inset-0 bg-cover bg-center"
        style={{
          backgroundImage:
            "url('https://c8.alamy.com/comp/TWNC4B/bangalore-karnataka-india-june-04-2019-building-of-the-bruhat-bengaluru-mahanagara-palike-or-bbmp-or-greater-bangalore-metropolitan-of-karnataka-TWNC4B.jpg')"
        }}
      />
      <div className="absolute inset-0 bg-emerald-950/35" />

      <div className="relative z-10 w-full max-w-md rounded-3xl border border-white/70 bg-gradient-to-br from-white/95 to-emerald-50/95 p-6 shadow-[0_22px_55px_rgba(3,28,18,0.45)] sm:p-8">
        <div className="text-center mb-6">
          <h1 className="text-2xl font-bold text-[#0f766e]">Admin Login</h1>
          <p className="text-sm text-[#5b6777] mt-2">Phone + OTP + Password</p>
        </div>

        {error && (
          <div className="mb-4 rounded-xl bg-red-50 border border-red-200 p-3 text-sm text-red-700">
            {error}
          </div>
        )}

        {step === 1 && (
          <form onSubmit={handleSendOTP} className="grid gap-4">
            <input
              type="tel"
              placeholder="Enter phone number"
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
              className="w-full rounded-xl border border-[#e3e8ef] px-4 py-3 outline-none focus:border-[#0f766e] focus:ring-2 focus:ring-[#0f766e]/10"
            />
            <button
              type="submit"
              disabled={loading}
              className="rounded-xl bg-[#0f766e] px-4 py-3 text-white font-semibold hover:bg-[#0c5d57] transition disabled:opacity-60"
            >
              {loading ? "Sending OTP..." : "Send OTP"}
            </button>
          </form>
        )}

        {step === 2 && (
          <form onSubmit={handleVerifyOTP} className="grid gap-4">
            <div className="rounded-xl bg-blue-50 border border-blue-200 px-4 py-3 text-sm text-blue-800">
              OTP sent to {phone}
              {devOtp && <div className="font-semibold mt-1">Dev OTP: {devOtp}</div>}
            </div>

            <input
              type="text"
              placeholder="Enter 6-digit OTP"
              value={otp}
              onChange={(e) => setOtp(e.target.value.replace(/\D/g, "").slice(0, 6))}
              maxLength={6}
              className="w-full rounded-xl border border-[#e3e8ef] px-4 py-3 outline-none focus:border-[#0f766e] focus:ring-2 focus:ring-[#0f766e]/10"
            />

            <input
              type="password"
              placeholder="Enter password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full rounded-xl border border-[#e3e8ef] px-4 py-3 outline-none focus:border-[#0f766e] focus:ring-2 focus:ring-[#0f766e]/10"
            />

            <button
              type="submit"
              disabled={loading}
              className="rounded-xl bg-[#0f766e] px-4 py-3 text-white font-semibold hover:bg-[#0c5d57] transition disabled:opacity-60"
            >
              {loading ? "Logging in..." : "Login"}
            </button>

            <button
              type="button"
              onClick={() => {
                setStep(1);
                setOtp("");
                setPassword("");
                setDevOtp("");
              }}
              className="rounded-xl border border-[#0f766e] px-4 py-3 text-[#0f766e] font-semibold hover:bg-[#e6fcf5] transition"
            >
              Back
            </button>
          </form>
        )}

        <div className="mt-6 flex items-center justify-between text-sm">
          <button className="text-[#0f766e] font-semibold" onClick={() => navigate("/admin/register")}>
            Register Admin
          </button>
          <button className="text-[#0f766e] font-semibold" onClick={() => navigate("/")}>
            Main Login
          </button>
        </div>
      </div>
    </div>
  );
}