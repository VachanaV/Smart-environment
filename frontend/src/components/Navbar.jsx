import { Link } from "react-router-dom";

export default function Navbar() {
  return (
    <nav className="bg-gray-900 text-white p-4 flex justify-between">
      <h1 className="font-bold text-lg">Smart Env</h1>

      <div className="flex gap-4">
        <Link to="/">Home</Link>
        <Link to="/report">Report</Link>
        <Link to="/reports">View Reports</Link>
        <Link to="/admin">Admin</Link>
      </div>
    </nav>
  );
}