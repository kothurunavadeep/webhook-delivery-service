import { Navigate, Route, Routes } from "react-router-dom";
import Layout from "./components/Layout.jsx";
import Login from "./pages/Login.jsx";
import Overview from "./pages/Overview.jsx";
import Endpoints from "./pages/Endpoints.jsx";
import Events from "./pages/Events.jsx";
import Deliveries from "./pages/Deliveries.jsx";
import ApiKeys from "./pages/ApiKeys.jsx";

function Protected({ children }) {
  return localStorage.getItem("relay_token") ? children : <Navigate to="/login" replace />;
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route element={<Protected><Layout /></Protected>}>
        <Route index element={<Overview />} />
        <Route path="endpoints" element={<Endpoints />} />
        <Route path="events" element={<Events />} />
        <Route path="deliveries" element={<Deliveries />} />
        <Route path="api-keys" element={<ApiKeys />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
