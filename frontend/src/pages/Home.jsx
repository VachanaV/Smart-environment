import { MapContainer, TileLayer, Marker, Popup, useMap } from "react-leaflet";
import { useEffect, useState } from "react";
import API, { FILE_BASE_URL } from "../services/api";
import { getIcon } from "../components/MarkerIcon";
import "leaflet.heat";

// 🔥 Heatmap Layer Component
function HeatmapLayer({ reports }) {
  const map = useMap();

  useEffect(() => {
    if (!reports.length) return;

    const points = reports
      .map(r => {
        const lat = Number(r.lat);
        const lng = Number(r.lng);

        if (isNaN(lat) || isNaN(lng)) return null;

        return [lat, lng, 0.5]; // intensity
      })
      .filter(Boolean);

    const heat = window.L.heatLayer(points, {
      radius: 25,
      blur: 15
    }).addTo(map);

    return () => {
      map.removeLayer(heat);
    };
  }, [reports, map]);

  return null;
}

export default function Home() {
  const [reports, setReports] = useState([]);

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

      {/* 🔥 HEATMAP */}
      <HeatmapLayer reports={reports} />

      {/* 📍 MARKERS */}
      {reports.map((r) => {
        const lat = Number(r.lat);
        const lng = Number(r.lng);

        if (isNaN(lat) || isNaN(lng)) return null;

        return (
          <Marker
            key={r.id}
            position={[lat, lng]}
            icon={getIcon(r.status)}
          >
            <Popup>
              <img
  src={r.image.startsWith("http") ? r.image : `http://localhost:5000/${r.image}`}
  className="w-32"
/>
              <h3 className="font-bold">{r.issue_type}</h3>
              <p className="text-sm">{r.description}</p>
              <p className="text-xs mt-1">
                Status: <b>{r.status}</b>
              </p>
            </Popup>
          </Marker>
        );
      })}
    </MapContainer>
  );
}