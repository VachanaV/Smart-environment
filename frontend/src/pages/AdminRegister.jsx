import { useState } from "react";
import { useNavigate } from "react-router-dom";
import API from "../services/api";

export default function AdminRegister() {
  const navigate = useNavigate();
  const [formData, setFormData] = useState({
    name: "",
    email: "",
    phone: "",
    password: ""
  });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData((prev) => ({ ...prev, [name]: value }));
    setError("");
  };

  const validate = () => {
    if (!formData.name.trim()) {
      setError("Admin name is required");
      return false;
    }

    const email = formData.email.trim().toLowerCase();
    if (!email || !email.endsWith("@bbmp.com")) {
      setError("Official email must end with @bbmp.com");
      return false;
    }

    const phoneDigits = formData.phone.replace(/\D/g, "");
    if (!/^[0-9]{10}$/.test(phoneDigits)) {
      setError("Phone number must be 10 digits");
      return false;
    }

    if (!formData.password.trim() || formData.password.length < 6) {
      setError("Password must be at least 6 characters");
      return false;
    }

    return true;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!validate()) return;

    setLoading(true);
    try {
      const response = await API.post("/admin/register", {
        name: formData.name.trim(),
        email: formData.email.trim().toLowerCase(),
        phone: formData.phone.replace(/\D/g, ""),
        password: formData.password.trim()
      });

      alert(`✅ ${response.data.message}`);
      navigate("/admin/login");
    } catch (err) {
      setError(err.response?.data?.error || "Admin registration failed. Please try again.");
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
        <h1 className="text-2xl font-bold text-center text-[#0f766e]">Admin Registration</h1>
        <p className="text-center text-sm text-[#5b6777] mt-2 mb-6">Official BBMP admin account creation</p>

        {error && <div className="mb-4 rounded-xl bg-red-50 border border-red-200 p-3 text-sm text-red-700">{error}</div>}

        <form onSubmit={handleSubmit} className="grid gap-4">
          <div>
            <label className="block text-sm font-medium text-[#334155] mb-1">Admin Name</label>
            <input
              name="name"
              value={formData.name}
              onChange={handleChange}
              placeholder="Enter admin name"
              className="w-full rounded-xl border border-[#e3e8ef] px-4 py-3 outline-none focus:border-[#0f766e] focus:ring-2 focus:ring-[#0f766e]/10"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-[#334155] mb-1">Official Email</label>
            <input
              name="email"
              value={formData.email}
              onChange={handleChange}
              placeholder="name@bbmp.com"
              className="w-full rounded-xl border border-[#e3e8ef] px-4 py-3 outline-none focus:border-[#0f766e] focus:ring-2 focus:ring-[#0f766e]/10"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-[#334155] mb-1">Phone Number</label>
            <input
              name="phone"
              value={formData.phone}
              onChange={handleChange}
              placeholder="10-digit phone number"
              className="w-full rounded-xl border border-[#e3e8ef] px-4 py-3 outline-none focus:border-[#0f766e] focus:ring-2 focus:ring-[#0f766e]/10"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-[#334155] mb-1">Password</label>
            <input
              type="password"
              name="password"
              value={formData.password}
              onChange={handleChange}
              placeholder="Minimum 6 characters"
              className="w-full rounded-xl border border-[#e3e8ef] px-4 py-3 outline-none focus:border-[#0f766e] focus:ring-2 focus:ring-[#0f766e]/10"
            />
          </div>

          <button
            type="submit"
            disabled={loading}
            className="rounded-xl bg-[#0f766e] px-4 py-3 text-white font-semibold hover:bg-[#0c5d57] transition disabled:opacity-60"
          >
            {loading ? "Creating..." : "Create Admin Account"}
          </button>
        </form>
      </div>
    </div>
  );
}
