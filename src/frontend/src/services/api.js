import axios from "axios";

const API = axios.create({
    baseURL: "http://127.0.0.1:8000"
});

export const fetchCases = () => API.get("/cases");

export const flushCases = () => API.delete("/cases");

export default API;
