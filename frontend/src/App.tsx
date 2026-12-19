import { Link, Route, Routes } from "react-router-dom";
import { FoldedChit } from "./components/art";
import Layout from "./components/Layout";
import { Card } from "./components/ui";
import Home from "./pages/Home";
import Join from "./pages/Join";
import Lab from "./pages/Lab";
import Member from "./pages/Member";
import Organizer from "./pages/Organizer";

function NotFound() {
  return (
    <div className="mx-auto max-w-md pt-6">
      <Card className="text-center">
        <FoldedChit className="mx-auto h-24 w-auto" />
        <h1 className="mt-2 font-display text-2xl font-extrabold text-ink">That page doesn't exist</h1>
        <p className="mt-1 text-sm text-muted">Double-check your invite or personal link, or head back home.</p>
        <Link
          to="/"
          className="mt-5 inline-flex items-center rounded-2xl border-2 border-ink bg-santa px-5 py-2.5 text-sm font-bold text-white shadow-chunky-sm transition hover:bg-santa-dark active:translate-x-[2px] active:translate-y-[2px] active:shadow-none"
        >
          Back to home
        </Link>
      </Card>
    </div>
  );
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
