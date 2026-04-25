import { Link, useNavigate } from "react-router-dom";

export default function AdminNavbar() {
  const navigate = useNavigate();

  const logout = () => {
    localStorage.removeItem("role");
    navigate("/");
  };

  return (
    <nav className="bg-blue-700 text-white p-4 flex gap-6">
      <Link to="/admin/dashboard">Dashboard</Link>
      <Link to="/admin/map">Map</Link>
      <Link to="/admin/reports">Reports</Link>

      <button onClick={logout} className="ml-auto">
        Logout
      </button>
    </nav>
  );
}