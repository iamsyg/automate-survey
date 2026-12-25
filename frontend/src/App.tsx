import { Routes, Route } from "react-router-dom";
import AppLayout from "./layouts/AppLayout";
import Dashboard from "./pages/Dashboard";
import Placeholder from "./pages/Placeholder";

export default function App() {
  return (
    <Routes>
      <Route element={<AppLayout />}>
        <Route path="/" element={<Dashboard />} />
        <Route path="/surveys" element={<Placeholder />} />
        <Route path="/respondents" element={<Placeholder />} />
        <Route path="/calls" element={<Placeholder />} />
        <Route path="/review" element={<Placeholder />} />
      </Route>
    </Routes>
  );
}
