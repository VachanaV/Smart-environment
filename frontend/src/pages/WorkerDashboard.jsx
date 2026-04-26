import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { MapContainer, Marker, Popup, TileLayer } from "react-leaflet";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import API from "../services/api";
import "./WorkerDashboard.css";
const FALLBACK_IMAGE_URL = "http://localhost:5000/uploads/garbage.jpg";

const fallbackDashboard = {
  profile: {
    name: localStorage.getItem("user_name") || "Worker One",
    email: "worker.one@smartenv.local",
    phone: localStorage.getItem("user_phone") || "9123456789",
    department: "Waste Collection & Field Ops",
    assignedWard: "Ward 12 - Indiranagar",
    role: "worker"
  },
  summary: {
    workerName: localStorage.getItem("user_name") || "Worker One",
    assignedWard: "Ward 12 - Indiranagar",
    tasksToday: 0,
    completedTasks: 0
  },
  assignedTasks: []
};

function getPriorityClass(priority) {
  if (priority === "high") return "high";
  if (priority === "medium") return "medium";
  return "low";
}

function markerIcon(priority) {
  return L.divIcon({
    className: `priority-marker ${getPriorityClass(priority)}`,
    iconSize: [20, 20]
  });
}

function getReportCode(task) {
  const value = (task?.reportCode || "").toString().trim().toUpperCase();
  return /^[A-Z0-9]{4}$/.test(value) ? value : "----";
}

function getCurrentPosition() {
  return new Promise((resolve, reject) => {
    if (!navigator.geolocation) {
      reject(new Error("Geolocation is not supported in this browser."));
      return;
    }

    navigator.geolocation.getCurrentPosition(resolve, reject, {
      enableHighAccuracy: true,
      timeout: 10000,
      maximumAge: 0
    });
  });
}

export default function WorkerDashboard() {
  const navigate = useNavigate();
  const [dashboard, setDashboard] = useState(fallbackDashboard);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [selectedTaskId, setSelectedTaskId] = useState("");
  const [completionNote, setCompletionNote] = useState("");
  const [proofFile, setProofFile] = useState(null);
  const [proofPreview, setProofPreview] = useState("");
  const [submittingProof, setSubmittingProof] = useState(false);
  const [failedTaskImages, setFailedTaskImages] = useState({});

  const token = localStorage.getItem("token");
  const role = localStorage.getItem("role");

  const assignedTasks = dashboard.assignedTasks || [];
  const profile = dashboard.profile || fallbackDashboard.profile;
  const summary = dashboard.summary || fallbackDashboard.summary;

  useEffect(() => {
    if (!token || role !== "worker") {
      navigate("/");
      return;
    }

    const loadDashboard = async () => {
      setLoading(true);
      setError("");

      try {
        const response = await API.get("/worker/dashboard", {
          headers: { Authorization: `Bearer ${token}` }
        });

        setDashboard(response.data);
        const firstTask = response.data?.assignedTasks?.[0]?.id || "";
        setSelectedTaskId(firstTask);
      } catch (err) {
        console.error("Worker dashboard load error:", err);
        setDashboard(fallbackDashboard);
        setError(err.response?.data?.error || "Failed to load live worker data. Showing fallback view.");
      } finally {
        setLoading(false);
      }
    };

    loadDashboard();
  }, [navigate, role, token]);

  useEffect(() => {
    if (proofPreview) {
      return () => URL.revokeObjectURL(proofPreview);
    }
    return undefined;
  }, [proofPreview]);

  useEffect(() => {
    if (!selectedTaskId && assignedTasks.length > 0) {
      setSelectedTaskId(String(assignedTasks[0].id));
    }
  }, [assignedTasks, selectedTaskId]);

  const handleLogout = () => {
    localStorage.removeItem("token");
    localStorage.removeItem("role");
    localStorage.removeItem("user_id");
    localStorage.removeItem("user_name");
    localStorage.removeItem("user_phone");
    navigate("/");
  };

  const handleProofImageChange = (event) => {
    const file = event.target.files?.[0];
    if (!file) return;

    if (proofPreview) {
      URL.revokeObjectURL(proofPreview);
    }

    setProofFile(file);
    setProofPreview(URL.createObjectURL(file));
  };

  const handleProofSubmit = async (event) => {
    event.preventDefault();

    if (!selectedTaskId || !proofFile || !completionNote.trim()) {
      alert("Please select a task, upload proof image, and add a completion note.");
      return;
    }

    const formData = new FormData();
    formData.append("task_id", selectedTaskId);
    formData.append("note", completionNote.trim());
    formData.append("image", proofFile);

    try {
      setSubmittingProof(true);
      const position = await getCurrentPosition();
      formData.append("latitude", String(position.coords.latitude));
      formData.append("longitude", String(position.coords.longitude));

      await API.post("/worker/proof", formData, {
        headers: {
          Authorization: `Bearer ${token}`,
          "Content-Type": "multipart/form-data"
        }
      });

      alert("Proof submitted successfully.");
      setCompletionNote("");
      setProofFile(null);
      setProofPreview("");

      const refresh = await API.get("/worker/dashboard", {
        headers: { Authorization: `Bearer ${token}` }
      });
      setDashboard(refresh.data);
      setSelectedTaskId(refresh.data?.assignedTasks?.[0]?.id || "");
    } catch (err) {
      console.error("Proof submit error:", err);
      alert(err.response?.data?.error || err.message || "Failed to submit proof.");
    } finally {
      setSubmittingProof(false);
    }
  };

  return (
    <div className="worker-dashboard-page">
      <header className="worker-navbar">
        <div className="brand-wrap">
          <div className="brand-logo">SE</div>
          <div>
            <h1>Smart Environmental Monitoring</h1>
            <p>Worker Dashboard</p>
          </div>
        </div>

        <div className="worker-navbar-right">
          <span className="worker-name">{profile.name}</span>
          <div className="profile-icon" aria-label="Profile">
            <span>WM</span>
          </div>
          <button className="btn btn-logout" onClick={handleLogout}>
            Logout
          </button>
        </div>
      </header>

      <main className="worker-main-grid">
        <section className="panel worker-summary-panel">
          <div className="panel-head">
            <h2>Worker Summary</h2>
            <span className="live-badge">Live from database</span>
          </div>
          {loading && <p className="empty-text">Loading worker data...</p>}
          {error && <p className="error-text">{error}</p>}
          <div className="summary-grid">
            <article className="summary-card">
              <h3>Worker Name</h3>
              <p>{summary.workerName || profile.name}</p>
            </article>
            <article className="summary-card">
              <h3>Assigned Ward/Area</h3>
              <p>{summary.assignedWard || profile.assignedWard}</p>
            </article>
            <article className="summary-card">
              <h3>Tasks Today</h3>
              <p>{summary.tasksToday ?? assignedTasks.length}</p>
            </article>
            <article className="summary-card">
              <h3>Completed Tasks</h3>
              <p>{summary.completedTasks ?? 0}</p>
            </article>
          </div>
        </section>

        <section className="panel map-panel">
          <div className="panel-head">
            <h2>Map View</h2>
            <div className="priority-legend">
              <span><i className="dot high" /> High</span>
              <span><i className="dot medium" /> Medium</span>
              <span><i className="dot low" /> Low</span>
            </div>
          </div>

          <div className="map-wrap">
            <MapContainer center={[12.9716, 77.6412]} zoom={13} scrollWheelZoom>
              <TileLayer
                attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
                url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
              />

              {assignedTasks.map((task) => (
                <Marker
                  key={task.id}
                  position={[task.lat || 12.9716, task.lng || 77.6412]}
                  icon={markerIcon(task.priority)}
                >
                  <Popup>
                    <div className="popup-content">
                      <h4>{task.issueType}</h4>
                      <p><strong>Report Code:</strong> {getReportCode(task)}</p>
                      <p><strong>Area:</strong> {task.locationLabel || "Area unavailable"}</p>
                      {task.image && (
                        <img
                          src={failedTaskImages[`popup-${task.id}`] ? FALLBACK_IMAGE_URL : task.image}
                          alt={task.issueType}
                          onError={() => {
                            setFailedTaskImages((current) => ({
                              ...current,
                              [`popup-${task.id}`]: true
                            }));
                          }}
                        />
                      )}
                      <p><strong>Description:</strong> {task.description}</p>
                      <p><strong>Location:</strong> {task.locationLabel}</p>
                      <p><strong>Priority:</strong> {task.priority}</p>
                      <p><strong>Status:</strong> {task.status}</p>
                    </div>
                  </Popup>
                </Marker>
              ))}
            </MapContainer>
          </div>
        </section>

        <section className="panel tasks-panel">
          <h2>Assigned Tasks</h2>
          <div className="task-list">
            {assignedTasks.length === 0 && <p className="empty-text">No assigned tasks found.</p>}
            {assignedTasks.map((task) => (
              <article key={task.id} className="task-card">
                <div className="task-card-top">
                  <h3>{task.issueType}</h3>
                  <span className={`badge ${getPriorityClass(task.priority)}`}>
                    {task.priority}
                  </span>
                </div>

                <div className="task-meta">
                  <p><strong>Report Code:</strong> {getReportCode(task)}</p>
                  <p><strong>Area:</strong> {task.ward || "Area unavailable"}</p>
                  <p><strong>Location / Ward:</strong> {task.ward}</p>
                  <p><strong>Time Reported:</strong> {task.reportedAt}</p>
                  <p><strong>Current Status:</strong> {task.status}</p>
                </div>

                <p className="task-description">{task.description}</p>
                {task.image && (
                  <img
                    src={failedTaskImages[`card-${task.id}`] ? FALLBACK_IMAGE_URL : task.image}
                    alt={task.issueType}
                    className="task-image"
                    onError={() => {
                      setFailedTaskImages((current) => ({
                        ...current,
                        [`card-${task.id}`]: true
                      }));
                    }}
                  />
                )}
              </article>
            ))}
          </div>
        </section>

        <section className="panel upload-panel">
          <h2>Upload Proof</h2>
          <form onSubmit={handleProofSubmit} className="proof-form">
            <label>
              Select Completed Task
              <select
                value={selectedTaskId}
                onChange={(e) => setSelectedTaskId(e.target.value)}
              >
                <option value="">Select task</option>
                {assignedTasks.map((task) => (
                  <option key={task.id} value={task.id}>
                    {getReportCode(task)} - {task.issueType}
                  </option>
                ))}
              </select>
            </label>

            <label>
              Upload After-Cleanup Image
              <input type="file" accept="image/*" onChange={handleProofImageChange} />
            </label>

            {proofPreview && (
              <div className="proof-preview-wrap">
                <img src={proofPreview} alt="Proof preview" className="proof-preview" />
              </div>
            )}

            <label>
              Completion Note
              <textarea
                rows={4}
                placeholder="Add short completion note..."
                value={completionNote}
                onChange={(e) => setCompletionNote(e.target.value)}
              />
            </label>

            <button type="submit" className="btn btn-primary" disabled={submittingProof}>
              {submittingProof ? "Submitting..." : "Submit Proof"}
            </button>
          </form>
        </section>

        <section className="panel profile-panel">
          <h2>Worker Profile</h2>
          <div className="profile-grid">
            <p><strong>Name:</strong> {profile.name}</p>
            <p><strong>Email:</strong> {profile.email}</p>
            <p><strong>Phone number:</strong> {profile.phone}</p>
            <p><strong>Department:</strong> {profile.department}</p>
            <p><strong>Assigned ward:</strong> {profile.assignedWard}</p>
            <p><strong>Role:</strong> {profile.role}</p>
          </div>

          <button className="btn btn-logout profile-logout" onClick={handleLogout}>
            Logout
          </button>

          <div className="security-note">
            <p>Security rules:</p>
            <ul>
              <li>Worker sees only assigned tasks.</li>
              <li>No admin feature access from worker dashboard.</li>
              <li>No report deletion actions available.</li>
              <li>API calls use the auth token from login.</li>
            </ul>
          </div>
        </section>
      </main>
    </div>
  );
}
