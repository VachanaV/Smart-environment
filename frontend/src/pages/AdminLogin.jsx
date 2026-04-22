import { useState } from "react";
import API from "../services/api";
import { useNavigate } from "react-router-dom";

export default function AdminLogin() {
  const [data, setData] = useState({});
  const navigate = useNavigate();

  const login = async () => {
    const res = await API.post("/admin/login", data);
    localStorage.setItem("token", res.data.token);
    navigate("/dashboard");
  };

  return (
    <div className="p-4">
      <input placeholder="Username"
        onChange={e => setData({...data, username: e.target.value})}
      />
      <input type="password" placeholder="Password"
        onChange={e => setData({...data, password: e.target.value})}
      />
      <button onClick={login}>Login</button>
    </div>
  );
}