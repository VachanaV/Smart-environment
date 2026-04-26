import { useState } from "react";
import { useNavigate } from "react-router-dom";
import API from "../services/api";

export default function WorkerRegister() {
  const navigate = useNavigate();
  const [formData, setFormData] = useState({
    name: "",
    phone: "",
    password: "",
    confirmPassword: "",
    assignedArea: "",
    workerLatitude: "",
    workerLongitude: ""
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
      setError("Worker name is required");
      return false;
    }

    const phoneDigits = formData.phone.replace(/\D/g, "");
    if (!/^[0-9]{10}$/.test(phoneDigits)) {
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

    if (formData.confirmPassword !== formData.password) {
      setError("Password and confirm password do not match");
      return false;
    }

    if (!formData.assignedArea.trim()) {
      setError("Assigned area is required");
      return false;
    }

    if (formData.workerLatitude && Number.isNaN(Number(formData.workerLatitude))) {
      setError("Worker latitude must be a valid number");
      return false;
    }

    if (formData.workerLongitude && Number.isNaN(Number(formData.workerLongitude))) {
      setError("Worker longitude must be a valid number");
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
        phone: formData.phone.replace(/\D/g, ""),
        password: formData.password.trim(),
        assigned_area: formData.assignedArea.trim(),
        worker_latitude: formData.workerLatitude ? Number(formData.workerLatitude) : null,
        worker_longitude: formData.workerLongitude ? Number(formData.workerLongitude) : null,
        role: "worker"
      };

      const response = await API.post("/register", payload);

      alert(`✅ ${response.data.message} Worker ${response.data.name} created.`);
      navigate("/");
    } catch (err) {
      if (err.response?.data?.error) {
        setError(err.response.data.error);
      } else {
        setError("Worker registration failed. Please try again.");
      }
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

      <div className="relative z-10 w-full max-w-lg rounded-3xl border border-white/70 bg-gradient-to-br from-white/95 to-emerald-50/95 p-6 shadow-[0_22px_55px_rgba(3,28,18,0.45)] sm:p-8">
        <div className="flex justify-center mb-4">
          <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-emerald-700/85 text-3xl shadow-lg shadow-emerald-900/40">
            🛠️
          </div>
        </div>

        <h1 className="text-2xl sm:text-3xl font-bold text-center text-emerald-900 mb-1">
          Worker Registration
        </h1>
        <p className="text-center text-emerald-700 text-sm mb-5">
          Add worker with assigned operational area
        </p>

        {error && (
          <div className="mb-4 p-3 rounded-xl bg-red-50 border border-red-200">
            <p className="text-sm text-red-700">{error}</p>
          </div>
        )}

        <form onSubmit={handleSubmit}>
          <input
            type="text"
            name="name"
            placeholder="Worker Name"
            value={formData.name}
            onChange={handleChange}
            className="w-full border border-white/40 bg-white/70 px-4 py-3 rounded-2xl mb-3 text-sm text-emerald-950 placeholder:text-emerald-800/60 focus:outline-none focus:ring-2 focus:ring-emerald-400/90"
          />

          <input
            type="tel"
            name="phone"
            placeholder="Phone Number (10 digits)"
            value={formData.phone}
            onChange={handleChange}
            className="w-full border border-white/40 bg-white/70 px-4 py-3 rounded-2xl mb-3 text-sm text-emerald-950 placeholder:text-emerald-800/60 focus:outline-none focus:ring-2 focus:ring-emerald-400/90"
          />

          <input
            type="password"
            name="password"
            placeholder="Password"
            value={formData.password}
            onChange={handleChange}
            className="w-full border border-white/40 bg-white/70 px-4 py-3 rounded-2xl mb-3 text-sm text-emerald-950 placeholder:text-emerald-800/60 focus:outline-none focus:ring-2 focus:ring-emerald-400/90"
          />

          <input
            type="password"
            name="confirmPassword"
            placeholder="Confirm Password"
            value={formData.confirmPassword}
            onChange={handleChange}
            className="w-full border border-white/40 bg-white/70 px-4 py-3 rounded-2xl mb-3 text-sm text-emerald-950 placeholder:text-emerald-800/60 focus:outline-none focus:ring-2 focus:ring-emerald-400/90"
          />

          <input
            type="text"
            name="assignedArea"
            placeholder="Assigned Area / Ward name"
            value={formData.assignedArea}
            onChange={handleChange}
            className="w-full border border-white/40 bg-white/70 px-4 py-3 rounded-2xl mb-4 text-sm text-emerald-950 placeholder:text-emerald-800/60 focus:outline-none focus:ring-2 focus:ring-emerald-400/90"
          />

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 mb-4">
            <input
              type="text"
              name="workerLatitude"
              placeholder="Worker Latitude (optional, auto-derived from area if blank)"
              value={formData.workerLatitude}
              onChange={handleChange}
              className="w-full border border-white/40 bg-white/70 px-4 py-3 rounded-2xl text-sm text-emerald-950 placeholder:text-emerald-800/60 focus:outline-none focus:ring-2 focus:ring-emerald-400/90"
            />

            <input
              type="text"
              name="workerLongitude"
              placeholder="Worker Longitude (optional, auto-derived from area if blank)"
              value={formData.workerLongitude}
              onChange={handleChange}
              className="w-full border border-white/40 bg-white/70 px-4 py-3 rounded-2xl text-sm text-emerald-950 placeholder:text-emerald-800/60 focus:outline-none focus:ring-2 focus:ring-emerald-400/90"
            />
          </div>

          <p className="mb-4 rounded-2xl border border-amber-200 bg-amber-50 px-4 py-3 text-xs text-amber-900">
            Enter the area/ward name and the system will try to derive your GPS automatically for nearest-job assignment.
          </p>

          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-2xl bg-emerald-700 text-white py-3 font-semibold tracking-wide shadow-lg shadow-emerald-900/35 transition-all duration-300 hover:bg-emerald-800 disabled:opacity-50"
          >
            {loading ? "Creating Worker..." : "Create Worker Account"}
          </button>
        </form>
      </div>
    </div>
  );
}
