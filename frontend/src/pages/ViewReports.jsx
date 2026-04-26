import { useEffect, useState } from "react";
import API, { FILE_BASE_URL } from "../services/api";

export default function ViewReports() {
  const [reports, setReports] = useState([]);
  const [filter, setFilter] = useState("");
  const [failedImages, setFailedImages] = useState({});
  const [areaNames, setAreaNames] = useState({});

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

  useEffect(() => {
    let cancelled = false;

    const resolveAreas = async () => {
      for (const report of reports) {
        if (cancelled) return;

        if (areaNames[report.id]) continue;

        if (
          report.lat === null ||
          report.lng === null ||
          report.lat === undefined ||
          report.lng === undefined
        ) {
          continue;
        }

        try {
          const url = `https://nominatim.openstreetmap.org/reverse?format=jsonv2&lat=${report.lat}&lon=${report.lng}`;
          const response = await fetch(url);
          const payload = await response.json();
          const address = payload?.address || {};

          const label =
            address.suburb ||
            address.neighbourhood ||
            address.city_district ||
            address.village ||
            address.town ||
            address.city ||
            payload?.display_name ||
            null;

          if (!cancelled && label) {
            setAreaNames((current) => ({
              ...current,
              [report.id]: label
            }));
          }
        } catch {
          // Keep fallback label when reverse geocoding fails.
        }
      }
    };

    if (reports.length > 0) {
      resolveAreas();
    }

    return () => {
      cancelled = true;
    };
  }, [reports]);

  const filtered = reports.filter((r) =>
    filter ? r.issue_type === filter : true
  );

  const getImageUrl = (value) => {
    if (!value) return "";
    if (value.startsWith("http://") || value.startsWith("https://")) {
      return value;
    }

    const normalizedPath = value.startsWith("/") ? value : `/${value}`;
    return `${FILE_BASE_URL}${normalizedPath}`;
  };

  const fallbackImageUrl = `${FILE_BASE_URL}/uploads/garbage.jpg`;

  const getReportCode = (report) => {
    const value = (report?.report_code || "").toString().trim().toUpperCase();
    return /^[A-Z0-9]{4}$/.test(value) ? value : "----";
  };

  const getAreaLabel = (report) => {
    if (areaNames[report.id]) {
      return areaNames[report.id];
    }

    if (
      report.lat !== null &&
      report.lng !== null &&
      report.lat !== undefined &&
      report.lng !== undefined
    ) {
      return `${Number(report.lat).toFixed(4)}, ${Number(report.lng).toFixed(4)}`;
    }

    return "Area unavailable";
  };

  const handleImageError = (reportId) => {
    setFailedImages((current) => ({
      ...current,
      [reportId]: true
    }));
  };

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

            {r.image && !failedImages[r.id] ? (
              <img
                src={getImageUrl(r.image)}
                className="w-full h-32 object-cover"
                alt={r.issue_type || "report image"}
                onError={() => handleImageError(r.id)}
              />
            ) : (
              <img
                src={fallbackImageUrl}
                className="w-full h-32 object-cover"
                alt="fallback report"
              />
            )}

            <p className="font-semibold">{r.issue_type}</p>
            <p className="text-sm">{r.status}</p>
            <p className="text-xs font-semibold text-indigo-700">
              Report Code: {getReportCode(r)}
            </p>
            <p className="text-xs text-gray-600">Area: {getAreaLabel(r)}</p>
          </div>
        ))}
      </div>
    </div>
  );
}