import { useEffect, useState } from "react";
import API, { FILE_BASE_URL } from "../services/api";

export default function AdminDashboard() {
  const [reports, setReports] = useState([]);

  const fetchReports = () => {
    API.get("/reports").then(res => setReports(res.data));
  };

  useEffect(() => {
    fetchReports();
  }, []);

  const updateStatus = async (id, status) => {
    await API.put(`/report/${id}`, { status });
    fetchReports();
  };

  const deleteReport = async (id) => {
    await API.delete(`/report/${id}`);
    fetchReports();
  };

  return (
    <div className="p-4">
      <h1 className="text-2xl font-bold mb-4">Admin Dashboard</h1>

      {reports.map(r => (
        <div key={r.id} className="border p-3 mb-3 rounded shadow">
          <img src={`${FILE_BASE_URL}/${r.image}`} className="w-32 mb-2" />
          <p><b>Type:</b> {r.issue_type}</p>
          <p><b>Description:</b> {r.description}</p>
          <p><b>Status:</b> {r.status}</p>

          <div className="flex gap-2 mt-2">
            <button
              onClick={() => updateStatus(r.id, "In Progress")}
              className="bg-yellow-500 text-white px-2 py-1 rounded"
            >
              In Progress
            </button>

            <button
              onClick={() => updateStatus(r.id, "Resolved")}
              className="bg-green-500 text-white px-2 py-1 rounded"
            >
              Resolved
            </button>

            <button
              onClick={() => deleteReport(r.id)}
              className="bg-red-500 text-white px-2 py-1 rounded"
            >
              Delete
            </button>
          </div>
        </div>
      ))}
    </div>
  );
}