import { MapContainer, TileLayer, Marker, Popup, useMap } from "react-leaflet";
import { useEffect, useState } from "react";
import API from "../services/api";
import { getIcon } from "../components/MarkerIcon";
import L from "leaflet";
import "leaflet.heat";

function HeatmapLayer({ reports }) {
  const map = useMap();

  useEffect(() => {
    if (!map || !reports.length) return;

    const points = reports
      .map(r => {
        const lat = Number(r.lat);
        const lng = Number(r.lng);

        if (isNaN(lat) || isNaN(lng)) return null;

        const intensity = r.priority ? r.priority / 100 : 0.4;
        return [lat, lng, intensity];
      })
      .filter(Boolean);

    const heatLayer = L.heatLayer(points, {
      radius: 25,
      blur: 18,
      maxZoom: 17
    });

    heatLayer.addTo(map);

    return () => {
      map.removeLayer(heatLayer);
    };
  }, [reports, map]);

  return null;
}

export default function Home() {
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
    API.get("/reports")
      .then(res => setReports(res.data))
      .catch(err => console.error(err));
  }, []);

  return (
    <MapContainer
      center={[12.9716, 77.5946]}
      zoom={12}
      style={{ height: "100vh", width: "100%" }}
    >
      <TileLayer url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />

      <HeatmapLayer reports={reports} />

      {reports.map((r) => {
        const lat = Number(r.lat);
        const lng = Number(r.lng);

        if (isNaN(lat) || isNaN(lng)) return null;

        return (
          <Marker
            key={r.id}
            position={[lat, lng]}
            icon={getIcon(r.severity, r.status)}
          >
            <Popup>
              <img
                src={
                  r.image?.startsWith("http")
                    ? r.image
                    : `http://localhost:5000/${r.image}`
                }
                className="w-32 h-24 object-cover rounded mb-2"
                alt="report"
              />

              <h3 className="font-bold text-lg">{r.issue_type}</h3>
              <p className="text-sm">{r.description}</p>

              <p className="text-xs mt-1 font-semibold text-indigo-700">
                Report Code: {getReportCode(r)}
              </p>

              <p className="text-xs text-gray-700">
                Area: {getAreaLabel(r)}
              </p>

              <p className={`text-xs mt-1 ${
                r.status === "Resolved"
                  ? "text-green-600"
                  : r.status === "In Progress"
                  ? "text-blue-600"
                  : "text-yellow-600"
              }`}>
                Status: <b>{r.status}</b>
              </p>

              {r.status === "In Progress" && (
                <div className="mt-2 bg-blue-100 p-2 rounded text-xs text-blue-700 font-medium">
                  👷 Assigned: BBMP Team A
                </div>
              )}

              {r.priority && (
                <p className="text-xs text-red-500 mt-1">
                  Priority: {r.priority.toFixed(1)}
                </p>
              )}

              {r.ai_result && (
                <p className="mt-2 text-sm">
                  🤖 AI: <b>{r.ai_result}</b>
                </p>
              )}

              {r.ai_confidence && (
                <div className="mt-1">
                  <p className="text-xs">
                    Confidence: {r.ai_confidence}%
                  </p>

                  <div className="w-full bg-gray-200 h-2 rounded mt-1">
                    <div
                      className="bg-blue-600 h-2 rounded"
                      style={{ width: `${r.ai_confidence}%` }}
                    />
                  </div>
                </div>
              )}

              {r.severity && (
                <p className={`mt-2 px-2 py-1 text-white rounded text-xs inline-block ${
                  r.severity === "High"
                    ? "bg-red-500"
                    : r.severity === "Medium"
                    ? "bg-yellow-500"
                    : "bg-green-500"
                }`}>
                  🔥 {r.severity} Severity
                </p>
              )}

              {r.status !== "Resolved" && r.severity && (
                <div className="mt-2 bg-gray-100 p-2 rounded text-xs">
                  💡 <b>AI Suggests:</b>
                  <br />
                  {r.severity === "High" && "Immediate cleanup (2-4 hrs)"}
                  {r.severity === "Medium" && "Schedule cleanup (6-12 hrs)"}
                  {r.severity === "Low" && "Routine cleaning (1-2 days)"}
                </div>
              )}

              {r.status === "Resolved" && (
                <div className="mt-2 bg-green-100 p-2 rounded text-xs text-green-700 font-medium">
                  ✅ Issue resolved successfully
                </div>
              )}
            </Popup>
          </Marker>
        );
      })}
    </MapContainer>
  );
}