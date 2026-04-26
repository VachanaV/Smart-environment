import { useEffect, useState } from "react";
import API, { FILE_BASE_URL } from "../services/api";
import { useNavigate } from "react-router-dom";

export default function AdminDashboard() {
  const [reports, setReports] = useState([]);
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState("All");
  const [syncingGps, setSyncingGps] = useState(false);

  const navigate = useNavigate();

  const fetchReports = () => {
    API.get("/reports")
      .then(res => setReports(res.data))
      .catch(err => console.error(err));
  };

  useEffect(() => {
    fetchReports();

    const interval = setInterval(() => {
      fetchReports();
    }, 5000);

    return () => clearInterval(interval);
  }, []);

  const deleteReport = async (id) => {
    await API.delete(`/report/${id}`);
    fetchReports();
  };

  const backfillWorkerGps = async () => {
    try {
      setSyncingGps(true);
      const token = localStorage.getItem("token");
      const response = await API.post(
        "/admin/workers/backfill-gps",
        {},
        { headers: { Authorization: `Bearer ${token}` } }
      );

      const updated = response?.data?.updated_count ?? 0;
      const skipped = response?.data?.skipped_count ?? 0;
      alert(`✅ Worker GPS backfill complete. Updated ${updated}, skipped ${skipped}.`);
      fetchReports();
    } catch (err) {
      alert(err?.response?.data?.error || "Failed to backfill worker GPS");
    } finally {
      setSyncingGps(false);
    }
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
  const workerCompleted = reports.filter(r => r.worker_completed || r.completed_by_worker_at).length;
  const resolutionRate = total ? ((resolved / total) * 100).toFixed(1) : 0;

  const sortedReports = [...reports].sort(
    (a, b) => (b.priority || 0) - (a.priority || 0)
  );

  const filteredReports = sortedReports
    .filter(r => {
      if (filter === "All") return true;
      if (filter === "Work Completed") return Boolean(r.worker_completed || r.completed_by_worker_at);
      return r.severity === filter || r.status === filter;
    })
    .filter(r =>
      `${r.issue_type} ${r.description}`.toLowerCase().includes(search.toLowerCase())
    );

  const getStatusStyle = (status) => {
    if (status === "Pending") return "bg-yellow-100 text-yellow-700";
    if (status === "In Progress") return "bg-blue-100 text-blue-700";
    if (status === "Resolved") return "bg-green-100 text-green-700";
    return "bg-gray-100 text-gray-700";
  };

  const isWorkerCompleted = (report) => Boolean(report.worker_completed || report.completed_by_worker_at);

  const getWorkerCompletionStyle = (report) => {
    if (isWorkerCompleted(report)) return "bg-emerald-100 text-emerald-700";
    return "bg-orange-100 text-orange-700";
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

  const getReportCode = (report) => {
    const value = (report?.report_code || "").toString().trim().toUpperCase();
    return /^[A-Z0-9]{4}$/.test(value) ? value : "----";
  };

  const getAreaLabel = (report) => {
    if (
      report?.lat !== null &&
      report?.lng !== null &&
      report?.lat !== undefined &&
      report?.lng !== undefined
    ) {
      const lat = Number(report.lat);
      const lng = Number(report.lng);

      if (!Number.isNaN(lat) && !Number.isNaN(lng)) {
        return `${lat.toFixed(4)}, ${lng.toFixed(4)}`;
      }
    }

    return "Area unavailable";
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

      <div className="px-6 pt-4 flex justify-end">
        <button
          onClick={backfillWorkerGps}
          disabled={syncingGps}
          className="rounded-lg bg-emerald-600 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-700 disabled:opacity-50"
        >
          {syncingGps ? "Backfilling GPS..." : "Backfill Worker GPS"}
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

          <div className="bg-emerald-100 p-4 rounded-xl shadow text-center">
            <h2 className="text-2xl font-bold">{workerCompleted}</h2>
            <p>Work Completed</p>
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
            <option>Work Completed</option>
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

                <p className="text-xs mt-2 font-semibold text-indigo-700">
                  Report Code: {getReportCode(r)}
                </p>

                <p className="text-sm mt-1">
                  Area: {getAreaLabel(r)}
                </p>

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

                <div className="mt-2">
                  <span className={`px-2 py-1 rounded text-sm ${getWorkerCompletionStyle(r)}`}>
                    Work Completed: {isWorkerCompleted(r) ? "Yes" : "No"}
                  </span>
                </div>

                {r.worker_completion_status && (
                  <p className="mt-2 text-sm text-emerald-700 font-medium">
                    Worker Resolution Status: {r.worker_completion_status}
                  </p>
                )}

                {r.completion_note && (
                  <p className="mt-2 text-sm text-gray-700">
                    Completion Note: {r.completion_note}
                  </p>
                )}

                {(r.completion_image || r.worker_after_image) && (
                  <div className="mt-3">
                    <p className="text-xs font-semibold text-gray-600 mb-2">Worker Proof Image</p>
                    <img
                      src={r.completion_image || r.worker_after_image}
                      className="w-full h-36 object-cover rounded border"
                      alt="worker proof"
                    />
                  </div>
                )}

                {r.completed_by_worker_at && (
                  <p className="mt-2 text-xs text-gray-500">
                    Completed By Worker At: {r.completed_by_worker_at}
                  </p>
                )}

                <p className="mt-3 text-xs text-emerald-700 font-medium">
                  Auto-assigned to the nearest GPS-enabled worker when available.
                </p>

                <div className="flex gap-2 mt-4 flex-wrap">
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