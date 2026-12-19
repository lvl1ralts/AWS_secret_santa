import { Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import Home from "./pages/Home";
import Join from "./pages/Join";
import Lab from "./pages/Lab";
import Member from "./pages/Member";
import Organizer from "./pages/Organizer";

function NotFound() {
  return <p className="text-slate-400">That page doesn't exist.</p>;
}

export default function App() {
  return (
    <Layout>
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/join" element={<Join />} />
        <Route path="/join/:code" element={<Join />} />
        <Route path="/g/:gid/admin" element={<Organizer />} />
        <Route path="/g/:gid/me" element={<Member />} />
        <Route path="/lab" element={<Lab />} />
        <Route path="*" element={<NotFound />} />
      </Routes>
    </Layout>
  );
}
