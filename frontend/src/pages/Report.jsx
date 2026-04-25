import { MapContainer, TileLayer, Marker, useMapEvents, useMap } from "react-leaflet";
import { useState, useEffect } from "react";
import API from "../services/api";

function LocationPicker({ setCoords }) {
  useMapEvents({
    click(e) {
      if (
        e &&
        e.latlng &&
        typeof e.latlng.lat === "number" &&
        typeof e.latlng.lng === "number"
      ) {
        setCoords({
          lat: e.latlng.lat,
          lng: e.latlng.lng
        });
      }
    }
  });
  return null;
}

function MapController({ coords }) {
  const map = useMap();

  useEffect(() => {
    if (
      coords &&
      typeof coords.lat === "number" &&
      typeof coords.lng === "number"
    ) {
      map.flyTo([coords.lat, coords.lng], 16, {
        duration: 1.5
      });
    }
  }, [coords, map]);

  return null;
}

export default function Report() {
  const [form, setForm] = useState({
    image: null,
    issue_type: "Garbage",
    description: ""
  });

  const [coords, setCoords] = useState(null);
  const [locationInput, setLocationInput] = useState("");
  const [suggestions, setSuggestions] = useState([]);
  const [loading, setLoading] = useState(false);
  const [aiData, setAiData] = useState(null);

  const handleSearch = async (value) => {
    setLocationInput(value);

    if (value.length < 3) {
      setSuggestions([]);
      return;
    }

    try {
      const res = await fetch(
        `https://photon.komoot.io/api/?q=${value}&limit=5&lat=12.9716&lon=77.5946`
      );
      const data = await res.json();

      const filtered = data.features.filter(
        (place) =>
          place?.properties?.country === "India" &&
          place?.geometry?.coordinates
      );

      setSuggestions(filtered);
    } catch {
      console.log("Error fetching suggestions");
    }
  };

  const selectLocation = (place) => {
    if (!place || !place.geometry || !place.geometry.coordinates) return;

    const [lon, lat] = place.geometry.coordinates;

    if (typeof lat !== "number" || typeof lon !== "number") return;

    setCoords({ lat, lng: lon });

    setLocationInput(
      `${place.properties?.name || ""}, ${place.properties?.district || ""}`
    );

    setSuggestions([]);
  };

  const submit = async () => {
    if (
      !form.image ||
      !coords ||
      typeof coords.lat !== "number" ||
      typeof coords.lng !== "number" ||
      !form.description
    ) {
      alert("Please fill all fields and select location");
      return;
    }

    const data = new FormData();
    data.append("image", form.image);
    data.append("issue_type", form.issue_type);
    data.append("description", form.description);
    data.append("latitude", coords.lat);
    data.append("longitude", coords.lng);

    try {
      setLoading(true);

      const res = await API.post("/report", data);
      setAiData(res.data);

      setForm({ image: null, issue_type: "Garbage", description: "" });
      setCoords(null);
      setLocationInput("");
      setSuggestions([]);
    } catch (err) {
      console.error(err);

      if (err.response?.data) {
        setAiData(err.response.data);
      }

      const backendError = err.response?.data?.error;
      const backendInsight = err.response?.data?.insight;
      const errorMessage = backendError || backendInsight || "Error submitting report";
      alert(`❌ ${errorMessage}`);
    } finally {
      setLoading(false);
    }
  };

  const confidence = aiData?.confidence || aiData?.ai_confidence;

  return (
    <div className="p-6 max-w-xl mx-auto bg-white shadow rounded-xl">
      <h1 className="text-2xl font-bold mb-4 text-center">
        Report an Issue
      </h1>

      <input
        type="file"
        onChange={(e) =>
          setForm({ ...form, image: e.target.files[0] })
        }
        className="mb-3"
      />

      <select
        value={form.issue_type}
        onChange={(e) =>
          setForm({ ...form, issue_type: e.target.value })
        }
        className="w-full border p-2 mb-3 rounded"
      >
        <option>Garbage</option>
        <option>Sewage</option>
        <option>Lake Pollution</option>
      </select>

      <textarea
        placeholder="Describe the issue..."
        value={form.description}
        onChange={(e) =>
          setForm({ ...form, description: e.target.value })
        }
        className="w-full border p-2 mb-3 rounded"
      />

      <div className="relative mb-3">
        <input
          type="text"
          placeholder="Search Bengaluru location..."
          value={locationInput}
          onChange={(e) => handleSearch(e.target.value)}
          className="w-full border p-2 rounded"
        />

        {suggestions.length > 0 && (
          <div className="absolute bg-white border w-full max-h-40 overflow-y-auto z-10 shadow">
            {suggestions.map((place, index) => (
              <div
                key={index}
                onClick={() => selectLocation(place)}
                className="p-2 hover:bg-gray-200 cursor-pointer"
              >
                {place.properties?.name}, {place.properties?.district || ""}
              </div>
            ))}
          </div>
        )}
      </div>

      <p className="mb-1 text-sm text-gray-600">
        👉 Search → click map to fine-tune exact street location
      </p>

      <MapContainer
        center={[12.9716, 77.5946]}
        zoom={13}
        style={{ height: "300px", width: "100%" }}
      >
        <TileLayer url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />

        <LocationPicker setCoords={setCoords} />

        {coords &&
          typeof coords.lat === "number" &&
          typeof coords.lng === "number" && (
            <>
              <MapController coords={coords} />
              <Marker position={[coords.lat, coords.lng]} />
            </>
          )}
      </MapContainer>

      {coords && (
        <p className="text-sm text-gray-600 mb-3">
          📍 Lat: {coords.lat.toFixed(5)}, Lng: {coords.lng.toFixed(5)}
        </p>
      )}

      <button
        onClick={submit}
        disabled={loading}
        className="w-full bg-blue-500 text-white p-2 rounded hover:bg-blue-600"
      >
        {loading ? "Analyzing & Submitting..." : "Submit Report"}
      </button>

      {aiData && (
        <div className="mt-6 p-5 rounded-xl border bg-white shadow-lg">
          <h2 className="text-lg font-semibold mb-3 text-gray-800">
            🧠 AI Verdict
          </h2>

          {aiData.ai_result === "Garbage" && (
            <p className="text-green-600 font-medium mb-2">
              ✅ Waste issue verified
            </p>
          )}

          {aiData.ai_result && (
            <p className="text-md font-medium">
              AI Detected:{" "}
              <span className="text-blue-600 font-semibold">
                {aiData.ai_result}
              </span>
            </p>
          )}

          {confidence && (
            <p className="text-sm mt-1">
              📊 Confidence: {confidence}%
            </p>
          )}

          {aiData.severity && (
            <p className="mt-2 font-medium">
              {aiData.severity === "High" && "🔴"}
              {aiData.severity === "Medium" && "🟡"}
              {aiData.severity === "Low" && "🟢"} Severity: {aiData.severity}
            </p>
          )}

          {aiData.recommendation && (
            <>
              <p className="mt-3 text-sm">
                🚛 {aiData.recommendation}
              </p>

              <p className="text-xs text-gray-500">
                ⏱ Estimated response: {aiData.estimated_time}
              </p>
            </>
          )}

          {aiData.error && (
            <p className="mt-3 text-red-600 font-semibold">
              ⚠️ {aiData.error}
            </p>
          )}
        </div>
      )}
    </div>
  );
}