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

function isWorkerCompleted(task) {
  return Boolean(task?.workerCompleted || task?.workerCompletedAt || task?.completedOn);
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
  const [activeProofTaskId, setActiveProofTaskId] = useState(null);
  const [completionNote, setCompletionNote] = useState("");
  const [proofFile, setProofFile] = useState(null);
  const [proofPreview, setProofPreview] = useState("");
  const [submittingProofTaskId, setSubmittingProofTaskId] = useState(null);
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
      } catch (err) {
        console.error("Worker dashboard load error:", err);

        if (err.response?.status === 401) {
          handleAuthFailure();
          return;
        }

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
    const activeTaskStillExists = assignedTasks.some((task) => task.id === activeProofTaskId);
    if (!activeTaskStillExists && activeProofTaskId !== null) {
      setActiveProofTaskId(null);
      setCompletionNote("");
      setProofFile(null);
      if (proofPreview) {
        URL.revokeObjectURL(proofPreview);
        setProofPreview("");
      }
    }
  }, [activeProofTaskId, assignedTasks, proofPreview]);

  const handleLogout = () => {
    localStorage.removeItem("token");
    localStorage.removeItem("role");
    localStorage.removeItem("user_id");
    localStorage.removeItem("user_name");
    localStorage.removeItem("user_phone");
    navigate("/");
  };

  const handleAuthFailure = () => {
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

  const handleOpenProofForm = (taskId) => {
    if (proofPreview) {
      URL.revokeObjectURL(proofPreview);
    }

    setActiveProofTaskId(taskId);
    setCompletionNote("");
    setProofFile(null);
    setProofPreview("");
  };

  const handleCancelProofForm = () => {
    if (proofPreview) {
      URL.revokeObjectURL(proofPreview);
    }

    setActiveProofTaskId(null);
    setCompletionNote("");
    setProofFile(null);
    setProofPreview("");
  };

  const handleProofSubmit = async (taskId, event) => {
    event.preventDefault();

    if (!proofFile) {
      alert("Please upload a proof image.");
      return;
    }

    const formData = new FormData();
    formData.append("task_id", String(taskId));
    if (completionNote.trim()) {
      formData.append("note", completionNote.trim());
    }
    formData.append("image", proofFile);

    try {
      setSubmittingProofTaskId(taskId);

      try {
        const position = await getCurrentPosition();
        formData.append("latitude", String(position.coords.latitude));
        formData.append("longitude", String(position.coords.longitude));
      } catch (geoError) {
        console.warn("Geolocation unavailable. Submitting proof without location.", geoError);
      }

      const proofResponse = await API.post("/worker/proof", formData, {
        headers: {
          Authorization: `Bearer ${token}`,
          "Content-Type": "multipart/form-data"
        }
      });

      const updatedTask = proofResponse.data?.task;
      if (updatedTask?.id) {
        setDashboard((current) => ({
          ...current,
          assignedTasks: (current.assignedTasks || []).map((task) =>
            task.id === updatedTask.id ? { ...task, ...updatedTask } : task
          )
        }));
      }

      handleCancelProofForm();

      alert("Proof submitted successfully.");
      const refresh = await API.get("/worker/dashboard", {
        headers: { Authorization: `Bearer ${token}` }
      });
      setDashboard(refresh.data);
    } catch (err) {
      console.error("Proof submit error:", err);

      if (err.response?.status === 401) {
        handleAuthFailure();
        return;
      }

      alert(err.response?.data?.error || err.message || "Failed to submit proof.");
    } finally {
      setSubmittingProofTaskId(null);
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
                      <p><strong>Work Completed By Worker:</strong> {isWorkerCompleted(task) ? "Yes" : "No"}</p>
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
                  <p><strong>Work Completed By Worker:</strong> {isWorkerCompleted(task) ? "Yes" : "No"}</p>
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

                <div className="task-action-row">
                  <button
                    type="button"
                    className="btn btn-primary"
                    onClick={() => handleOpenProofForm(task.id)}
                    disabled={submittingProofTaskId === task.id}
                  >
                    {isWorkerCompleted(task) ? "Update Proof Image" : "Mark Work Completed"}
                  </button>
                </div>

                {activeProofTaskId === task.id && (
                  <form className="inline-proof-box" onSubmit={(event) => handleProofSubmit(task.id, event)}>
                    <label>
                      Upload Cleaned-Area Image
                      <input type="file" accept="image/*" onChange={handleProofImageChange} />
                    </label>

                    {proofPreview && (
                      <div className="proof-preview-wrap">
                        <img src={proofPreview} alt="Proof preview" className="proof-preview" />
                      </div>
                    )}

                    <label>
                      Completion Note (optional)
                      <textarea
                        rows={3}
                        placeholder="Add short note (optional)..."
                        value={completionNote}
                        onChange={(e) => setCompletionNote(e.target.value)}
                      />
                    </label>

                    <div className="inline-proof-actions">
                      <button
                        type="submit"
                        className="btn btn-primary"
                        disabled={submittingProofTaskId === task.id}
                      >
                        {submittingProofTaskId === task.id ? "Submitting..." : "Submit Proof"}
                      </button>
                      <button
                        type="button"
                        className="btn btn-ghost"
                        onClick={handleCancelProofForm}
                        disabled={submittingProofTaskId === task.id}
                      >
                        Cancel
                      </button>
                    </div>
                  </form>
                )}
              </article>
            ))}
          </div>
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
