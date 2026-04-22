import { useEffect, useState } from "react";
import API from "../services/api";

export default function Alerts() {
  const [reports, setReports] = useState([]);

  useEffect(() => {
    API.get("/reports").then(res => setReports(res.data));
  }, []);

  const pending = reports.filter(r => r.status === "Pending");

  return (
    <div className="p-4">
      <h1 className="text-xl font-bold">Alerts</h1>

      {pending.map(r => (
        <div key={r.id} className="border p-2 mt-2">
          ⚠️ {r.issue_type} pending
        </div>
      ))}
    </div>
  );
}