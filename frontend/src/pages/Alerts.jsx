import { useEffect, useState } from "react";
import API from "../services/api";

export default function Alerts() {
  const [reports, setReports] = useState([]);

  const getReportCode = (report) => {
    const value = (report?.report_code || "").toString().trim().toUpperCase();
    return /^[A-Z0-9]{4}$/.test(value) ? value : "----";
  };

  const getAreaLabel = (report) => {
    const lat = Number(report?.lat);
    const lng = Number(report?.lng);
    if (!Number.isNaN(lat) && !Number.isNaN(lng)) {
      return `${lat.toFixed(4)}, ${lng.toFixed(4)}`;
    }
    return "Area unavailable";
  };

  useEffect(() => {
    API.get("/reports").then(res => setReports(res.data));
  }, []);

  const pending = reports.filter(r => r.status === "Pending");

  return (
    <div className="p-4">
      <h1 className="text-xl font-bold">Alerts</h1>

      {pending.map(r => (
        <div key={r.id} className="border p-2 mt-2">
          <p className="font-semibold">⚠️ {r.issue_type} pending</p>
          <p className="text-xs font-semibold text-indigo-700">
            Report Code: {getReportCode(r)}
          </p>
          <p className="text-xs text-gray-600">Area: {getAreaLabel(r)}</p>
        </div>
      ))}
    </div>
  );
}