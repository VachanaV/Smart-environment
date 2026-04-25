import { BrowserRouter, Routes, Route } from "react-router-dom";

import Login from "./pages/Login";
import Register from "./pages/Register";
import WorkerRegister from "./pages/WorkerRegister";
import AdminLogin from "./pages/AdminLogin";
import AdminRegister from "./pages/AdminRegister";
import WorkerDashboard from "./pages/WorkerDashboard";

import Home from "./pages/Home";
import Report from "./pages/Report";
import ViewReports from "./pages/ViewReports";
import AdminDashboard from "./pages/AdminDashboard";

import CitizenNavbar from "./components/UserNavbar";
import AdminNavbar from "./components/AdminNavbar";
import ProtectedRoute from "./routes/ProtectedRoute";

function Awareness() {
  return <div className="p-6">Awareness Page</div>;
}

function Alerts() {
  return <div className="p-6">Alerts Page</div>;
}

function CitizenLayout({ children }) {
  return (
    <>
      <CitizenNavbar />
      {children}
    </>
  );
}

function AdminLayout({ children }) {
  return (
    <>
      <AdminNavbar />
      {children}
    </>
  );
}

function App() {
  return (
    <BrowserRouter>
      <Routes>
        {/* Login & Register */}
        <Route path="/" element={<Login />} />
        <Route path="/register" element={<Register />} />
        <Route path="/worker/register" element={<WorkerRegister />} />
        <Route path="/admin/login" element={<AdminLogin />} />
        <Route path="/admin/register" element={<AdminRegister />} />

        {/* Citizen Routes */}
        <Route
          path="/home"
          element={
            <ProtectedRoute allowedRole="citizen">
              <CitizenLayout>
                <Home />
              </CitizenLayout>
            </ProtectedRoute>
          }
        />

        <Route
          path="/report"
          element={
            <ProtectedRoute allowedRole="citizen">
              <CitizenLayout>
                <Report />
              </CitizenLayout>
            </ProtectedRoute>
          }
        />

        <Route
          path="/reports"
          element={
            <ProtectedRoute allowedRole="citizen">
              <CitizenLayout>
                <ViewReports />
              </CitizenLayout>
            </ProtectedRoute>
          }
        />

        <Route
          path="/awareness"
          element={
            <ProtectedRoute allowedRole="citizen">
              <CitizenLayout>
                <Awareness />
              </CitizenLayout>
            </ProtectedRoute>
          }
        />

        <Route
          path="/alerts"
          element={
            <ProtectedRoute allowedRole="citizen">
              <CitizenLayout>
                <Alerts />
              </CitizenLayout>
            </ProtectedRoute>
          }
        />

        <Route
          path="/worker/dashboard"
          element={
            <ProtectedRoute allowedRole="worker">
              <WorkerDashboard />
            </ProtectedRoute>
          }
        />

        {/* Admin Routes */}
        <Route
          path="/admin/dashboard"
          element={
            <ProtectedRoute allowedRole="admin">
              <AdminLayout>
                <AdminDashboard />
              </AdminLayout>
            </ProtectedRoute>
          }
        />

        <Route
          path="/admin/map"
          element={
            <ProtectedRoute allowedRole="admin">
              <AdminLayout>
                <Home />
              </AdminLayout>
            </ProtectedRoute>
          }
        />

        <Route
          path="/admin/reports"
          element={
            <ProtectedRoute allowedRole="admin">
              <AdminLayout>
                <ViewReports />
              </AdminLayout>
            </ProtectedRoute>
          }
        />
      </Routes>
    </BrowserRouter>
  );
}

export default App;