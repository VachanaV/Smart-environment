import { useState } from "react";
import { useNavigate } from "react-router-dom";
import API from "../services/api";

export default function Register() {
  const navigate = useNavigate();
  const [formData, setFormData] = useState({
    name: "",
    phone: "",
    password: "",
    address: ""
  });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData({ ...formData, [name]: value });
    setError("");
  };

  const validateForm = () => {
    if (!formData.name.trim()) {
      setError("Name is required");
      return false;
    }
    if (!formData.phone.trim()) {
      setError("Phone number is required");
      return false;
    }
    if (!/^[0-9]{10}$/.test(formData.phone.replace(/[- ]/g, ""))) {
      setError("Phone number must be 10 digits");
      return false;
    }
    if (!formData.password.trim()) {
      setError("Password is required");
      return false;
    }
    if (formData.password.length < 6) {
      setError("Password must be at least 6 characters");
      return false;
    }
    if (!formData.address.trim()) {
      setError("Address is required");
      return false;
    }
    return true;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();

    if (!validateForm()) {
      return;
    }

    setLoading(true);

    try {
      const payload = {
        name: formData.name.trim(),
        phone: formData.phone.trim(),
        password: formData.password.trim(),
        address: formData.address.trim(),
        role: "citizen"
      };

      console.log("Registration payload:", payload);

      // Send to backend API
      const response = await API.post("/register", payload);

      console.log("Registration response:", response.data);

      // Show success message
      alert(`✅ ${response.data.message} Welcome, ${response.data.name}!`);

      // Reset form and redirect to login
      setFormData({ name: "", phone: "", password: "", address: "" });
      setError("");
      navigate("/");
    } catch (err) {
      console.error("Registration error:", err);

      // Handle different error responses from backend
      if (err.response?.data?.error) {
        setError(err.response.data.error);
      } else if (err.response?.status === 409) {
        setError("Phone number already registered");
      } else {
        setError("Registration failed. Please try again.");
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
        style={{ backgroundImage: "url('https://c8.alamy.com/comp/TWNC4B/bangalore-karnataka-india-june-04-2019-building-of-the-bruhat-bengaluru-mahanagara-palike-or-bbmp-or-greater-bangalore-metropolitan-of-karnataka-TWNC4B.jpg')" }}
      />

      {/* Dark overlay */}
      <div className="absolute inset-0 bg-emerald-950/35" />

      {/* Register card */}
      <div className="relative z-10 w-full max-w-lg rounded-3xl border border-white/70 bg-gradient-to-br from-white/95 to-emerald-50/95 p-6 shadow-[0_22px_55px_rgba(3,28,18,0.45)] sm:p-8">
        {/* Logo/Icon */}
        <div className="flex justify-center mb-4">
          <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-emerald-700/85 text-3xl shadow-lg shadow-emerald-900/40">
            📝
          </div>
        </div>

        {/* Title */}
        <h1 className="text-2xl sm:text-3xl font-bold text-center text-emerald-900 mb-1">
          Create Your Account
        </h1>
        <p className="text-center text-emerald-700 text-sm mb-5">
          Join our environmental monitoring community
        </p>

        {/* Error message */}
        {error && (
          <div className="mb-4 p-3 rounded-xl bg-red-50 border border-red-200">
            <p className="text-sm text-red-700">{error}</p>
          </div>
        )}

        <form onSubmit={handleSubmit}>
          {/* Name */}
          <input
            type="text"
            name="name"
            placeholder="Full Name"
            value={formData.name}
            onChange={handleChange}
            className="w-full border border-white/40 bg-white/70 px-4 py-3 rounded-2xl mb-3 text-sm text-emerald-950 placeholder:text-emerald-800/60 focus:outline-none focus:ring-2 focus:ring-emerald-400/90 focus:border-emerald-300 transition duration-200"
          />

          {/* Phone Number */}
          <input
            type="tel"
            name="phone"
            placeholder="Phone Number (10 digits)"
            value={formData.phone}
            onChange={handleChange}
            className="w-full border border-white/40 bg-white/70 px-4 py-3 rounded-2xl mb-3 text-sm text-emerald-950 placeholder:text-emerald-800/60 focus:outline-none focus:ring-2 focus:ring-emerald-400/90 focus:border-emerald-300 transition duration-200"
          />

          {/* Password */}
          <input
            type="password"
            name="password"
            placeholder="Password (minimum 6 characters)"
            value={formData.password}
            onChange={handleChange}
            className="w-full border border-white/40 bg-white/70 px-4 py-3 rounded-2xl mb-3 text-sm text-emerald-950 placeholder:text-emerald-800/60 focus:outline-none focus:ring-2 focus:ring-emerald-400/90 focus:border-emerald-300 transition duration-200"
          />

          {/* Address */}
          <textarea
            name="address"
            placeholder="Address"
            value={formData.address}
            onChange={handleChange}
            className="w-full border border-white/40 bg-white/70 px-4 py-3 rounded-2xl mb-4 text-sm text-emerald-950 placeholder:text-emerald-800/60 focus:outline-none focus:ring-2 focus:ring-emerald-400/90 focus:border-emerald-300 transition duration-200 resize-none h-20"
          />

          {/* Submit Button */}
          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-2xl bg-emerald-700 text-white py-3 font-semibold tracking-wide shadow-lg shadow-emerald-900/35 transition-all duration-300 hover:-translate-y-0.5 hover:scale-[1.01] hover:bg-emerald-800 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {loading ? "Creating Account..." : "Register"}
          </button>
        </form>

        {/* Back to Login */}
        <div className="mt-4 text-center">
          <p className="text-sm text-emerald-700">
            Already have an account?{" "}
            <button
              onClick={() => navigate("/")}
              className="font-semibold text-emerald-700 hover:text-emerald-800 transition"
            >
              Login here
            </button>
          </p>
        </div>
      </div>
    </div>
  );
}
