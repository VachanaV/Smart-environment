import axios from "axios";

export const API_BASE_URL = "http://localhost:5000";
export const FILE_BASE_URL = API_BASE_URL;

const API = axios.create({
  baseURL: `${API_BASE_URL}/api`
});

export default API;