import { Link, useNavigate } from "react-router-dom";

export default function CitizenNavbar() {
  const navigate = useNavigate();

  const logout = () => {
    localStorage.removeItem("role");
    navigate("/");
  };

  return (
    <nav className="bg-green-700 text-white p-4 flex gap-6">
      <Link to="/home">Home</Link>
      <Link to="/report">Report Issue</Link>
      <Link to="/reports">View Reports</Link>
      <Link to="/awareness">Awareness</Link>
      <Link to="/alerts">Alerts</Link>

      <button onClick={logout} className="ml-auto">
        Logout
      </button>
    </nav>
  );
}