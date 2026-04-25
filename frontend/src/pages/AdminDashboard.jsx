import { useEffect, useState } from "react";
import API, { FILE_BASE_URL } from "../services/api";
import { useNavigate } from "react-router-dom";

export default function AdminDashboard() {
  const [reports, setReports] = useState([]);
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState("All");

  const navigate = useNavigate();

  const fetchReports = () => {
    API.get("/reports")
      .then(res => setReports(res.data))
      .catch(err => console.error(err));
  };

  useEffect(() => {
    fetchReports();
  }, []);

  const updateStatus = async (id, status) => {
    await API.put(`/report/${id}`, { status });
    fetchReports();
  };

  const assignNearestWorker = async (id) => {
    try {
      const response = await API.post(`/report/${id}/assign-worker`, {
        admin_name: localStorage.getItem("user_name") || "Admin"
      });

      const distance = response?.data?.assignment_distance_km;
      if (distance !== null && distance !== undefined) {
        alert(`✅ Task assigned to nearest worker (${distance} km away)`);
      } else {
        alert("✅ Task assigned using fallback worker selection");
      }
      fetchReports();
    } catch (err) {
      alert(err?.response?.data?.error || "Failed to assign worker");
    }
  };

  const deleteReport = async (id) => {
    await API.delete(`/report/${id}`);
    fetchReports();
  };

  const logout = () => {
    localStorage.removeItem("token");
    localStorage.removeItem("role");
    localStorage.removeItem("user_id");
    localStorage.removeItem("user_name");
    localStorage.removeItem("user_phone");
    navigate("/admin/login");
  };

  const total = reports.length;
  const pending = reports.filter(r => r.status === "Pending").length;
  const progress = reports.filter(r => r.status === "In Progress").length;
  const resolved = reports.filter(r => r.status === "Resolved").length;
  const resolutionRate = total ? ((resolved / total) * 100).toFixed(1) : 0;

  const sortedReports = [...reports].sort(
    (a, b) => (b.priority || 0) - (a.priority || 0)
  );

  const filteredReports = sortedReports
    .filter(r => (filter === "All" ? true : r.severity === filter || r.status === filter))
    .filter(r =>
      `${r.issue_type} ${r.description}`.toLowerCase().includes(search.toLowerCase())
    );

  const getStatusStyle = (status) => {
    if (status === "Pending") return "bg-yellow-100 text-yellow-700";
    if (status === "In Progress") return "bg-blue-100 text-blue-700";
    if (status === "Resolved") return "bg-green-100 text-green-700";
    return "bg-gray-100 text-gray-700";
  };

  const getCardStyle = (severity) => {
    if (severity === "High") return "border-l-4 border-red-600 bg-red-50";
    if (severity === "Medium") return "border-l-4 border-yellow-500 bg-yellow-50";
    return "border-l-4 border-green-500 bg-green-50";
  };

  const getInsight = (r) => {
    if (r.insight) return r.insight;
    if (r.severity === "High") return "High-density waste detected in public area";
    if (r.severity === "Medium") return "Moderate waste accumulation";
    return "Minor waste detected";
  };

  return (
    <div className="min-h-screen bg-gray-100">

      <div className="flex justify-between items-center bg-blue-700 text-white px-6 py-4 shadow">
        <div>
          <h1 className="text-xl font-bold">Smart Env • Admin Command Center</h1>
          <p className="text-xs text-blue-100">AI-powered environmental response dashboard</p>
        </div>

        <button
          onClick={logout}
          className="bg-red-500 px-4 py-1 rounded hover:bg-red-600"
        >
          Logout
        </button>
      </div>

      <div className="p-6">

        <div className="grid grid-cols-5 gap-4 mb-6">
          <div className="bg-white p-4 rounded-xl shadow text-center">
            <h2 className="text-2xl font-bold">{total}</h2>
            <p>Total</p>
          </div>

          <div className="bg-yellow-100 p-4 rounded-xl shadow text-center">
            <h2 className="text-2xl font-bold">{pending}</h2>
            <p>Pending</p>
          </div>

          <div className="bg-blue-100 p-4 rounded-xl shadow text-center">
            <h2 className="text-2xl font-bold">{progress}</h2>
            <p>In Progress</p>
          </div>

          <div className="bg-green-100 p-4 rounded-xl shadow text-center">
            <h2 className="text-2xl font-bold">{resolved}</h2>
            <p>Resolved</p>
          </div>

          <div className="bg-white p-4 rounded-xl shadow text-center">
            <h2 className="text-2xl font-bold">{resolutionRate}%</h2>
            <p>Resolution Rate</p>
          </div>
        </div>

        <div className="flex gap-4 mb-6">
          <input
            type="text"
            placeholder="Search issue or description..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="border p-2 rounded w-full"
          />

          <select
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
            className="border p-2 rounded"
          >
            <option>All</option>
            <option>High</option>
            <option>Medium</option>
            <option>Low</option>
            <option>Pending</option>
            <option>In Progress</option>
            <option>Resolved</option>
          </select>
        </div>

        {filteredReports.length === 0 ? (
          <p className="text-center text-gray-500">No reports found</p>
        ) : (
          <div className="grid grid-cols-3 gap-5">
            {filteredReports.map((r) => (
              <div
                key={r.id}
                className={`rounded-xl shadow hover:shadow-lg transition p-4 ${getCardStyle(r.severity)}`}
              >
                <img
                  src={
                    r.image?.startsWith("http")
                      ? r.image
                      : `${FILE_BASE_URL}/${r.image}`
                  }
                  className="w-full h-40 object-cover rounded mb-3"
                  alt="report"
                />

                <h2 className="text-lg font-bold text-red-700">
                  🚨 ALERT: {r.issue_type}
                </h2>

                <p className="text-sm mt-1">
                  📍 Location: {Number(r.lat).toFixed(4)}, {Number(r.lng).toFixed(4)}
                </p>

                <p className="mt-2 font-semibold">
                  🔥 Risk Level: {r.severity?.toUpperCase() || "LOW"}
                </p>

                <p className="text-sm">
                  📊 Confidence: {r.ai_confidence || 0}%
                </p>

                <p className="mt-2 text-sm italic text-gray-700">
                  🧠 AI Insight: "{getInsight(r)}"
                </p>

                <p className="mt-2 font-medium">
                  📈 Impact Score: {(r.impact_score || (r.priority || 0) / 10).toFixed(1)}/10
                </p>

                {r.assigned_worker_phone && (
                  <p className="mt-2 text-sm text-blue-700 font-medium">
                    👷 Assigned Worker: {r.assigned_worker_phone}
                  </p>
                )}

                <p className="text-sm text-gray-600 mt-2">
                  {r.description}
                </p>

                <div className="mt-3">
                  <span className={`px-2 py-1 rounded text-sm ${getStatusStyle(r.status)}`}>
                    {r.status}
                  </span>
                </div>

                <div className="flex gap-2 mt-4 flex-wrap">
                  <button
                    onClick={() => {
                      assignNearestWorker(r.id);
                    }}
                    className="bg-blue-600 text-white px-3 py-1 rounded text-sm hover:bg-blue-700"
                  >
                    Assign Nearest Worker
                  </button>

                  <button
                    onClick={() => updateStatus(r.id, "Resolved")}
                    className="bg-green-600 text-white px-3 py-1 rounded text-sm hover:bg-green-700"
                  >
                    Mark Resolved
                  </button>

                  <button
                    onClick={() => deleteReport(r.id)}
                    className="bg-red-500 text-white px-3 py-1 rounded text-sm hover:bg-red-600"
                  >
                    Delete
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}

      </div>
    </div>
  );
}