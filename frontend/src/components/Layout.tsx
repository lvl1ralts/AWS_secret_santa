import type { ReactNode } from "react";
import { Link, NavLink } from "react-router-dom";

export default function Layout({ children }: { children: ReactNode }) {
  const nav = ({ isActive }: { isActive: boolean }) =>
    `rounded-lg px-3 py-1.5 text-sm ${isActive ? "bg-panel2 text-white" : "text-slate-400 hover:text-white"}`;
  return (
    <div className="flex min-h-screen flex-col">
      <header className="border-b border-line/60 bg-night/70 backdrop-blur">
        <div className="mx-auto flex max-w-5xl items-center justify-between px-4 py-3">
          <Link to="/" className="flex items-center gap-2 font-semibold text-white">
            <img src="/favicon.svg" alt="" className="h-7 w-7" />
            <span>
              Secret Santa<span className="text-gold">, sorted</span>
            </span>
          </Link>
          <nav className="flex gap-1">
            <NavLink to="/" end className={nav}>
              Home
            </NavLink>
            <NavLink to="/lab" className={nav}>
              Engine Lab
            </NavLink>
          </nav>
        </div>
      </header>
      <main className="mx-auto w-full max-w-5xl flex-1 px-4 py-8">{children}</main>
      <footer className="border-t border-line/60 py-6 text-center text-xs text-slate-500">
        Built on AWS: Lambda · API Gateway · DynamoDB · KMS · Amplify. Assignments are encrypted, and nobody (not even the organiser) can see who drew whom.
      </footer>
    </div>
  );
}
