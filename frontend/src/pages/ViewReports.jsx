import { useEffect, useState } from "react";
import API, { FILE_BASE_URL } from "../services/api";

export default function ViewReports() {
  const [reports, setReports] = useState([]);
  const [filter, setFilter] = useState("");

  // ✅ Correct useEffect
  useEffect(() => {
    API.get("/reports")
      .then((res) => {
        setReports(res.data);
      })
      .catch((err) => {
        console.log("Error fetching reports", err);
      });
  }, []); // ✅ IMPORTANT

  const filtered = reports.filter((r) =>
    filter ? r.issue_type === filter : true
  );

  return (
    <div className="p-4">
      <h1 className="text-xl font-bold mb-4">All Reports</h1>

      {/* Filter */}
      <select
        onChange={(e) => setFilter(e.target.value)}
        className="mb-4 border p-2 rounded"
      >
        <option value="">All</option>
        <option>Garbage</option>
        <option>Sewage</option>
        <option>Lake Pollution</option>
      </select>

      {/* Reports */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {filtered.map((r) => (
          <div key={r.id} className="border p-2 rounded shadow">

            {/* ✅ FIXED IMAGE PATH */}
            <img
  src={r.image.startsWith("http") ? r.image : `http://localhost:5000/${r.image}`}
  className="w-full h-32 object-cover"
/>

            <p className="font-semibold">{r.issue_type}</p>
            <p className="text-sm">{r.status}</p>
          </div>
        ))}
      </div>
    </div>
  );
}