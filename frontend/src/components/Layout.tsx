import type { ReactNode } from "react";
import { Link, NavLink } from "react-router-dom";
import { Bunting, GiftLogo } from "./art";

export default function Layout({ children }: { children: ReactNode }) {
  const nav = ({ isActive }: { isActive: boolean }) =>
    `whitespace-nowrap rounded-full border-2 px-2.5 py-1.5 text-xs font-bold transition sm:px-3.5 sm:text-sm ${
      isActive ? "border-ink bg-mustard text-ink shadow-chunky-sm" : "border-transparent text-muted hover:text-ink"
    }`;
  return (
    <div className="flex min-h-screen flex-col">
      <header className="bg-cream/90 backdrop-blur">
        <div className="mx-auto flex max-w-5xl items-center justify-between gap-2 px-3 py-3 sm:px-4">
          <Link to="/" className="flex shrink-0 items-center gap-1.5 sm:gap-2">
            <GiftLogo className="h-8 w-8 -rotate-6 sm:h-9 sm:w-9" />
            <span className="whitespace-nowrap font-display text-base font-extrabold tracking-tight text-ink sm:text-xl">
              Secret Santa<span className="text-santa">, sorted</span>
            </span>
          </Link>
          <nav className="flex shrink-0 gap-1">
            <NavLink to="/" end className={nav}>
              Home
            </NavLink>
            <NavLink to="/lab" className={nav}>
              Engine Lab
            </NavLink>
          </nav>
        </div>
        <Bunting />
      </header>
      <main className="mx-auto w-full max-w-5xl flex-1 px-4 py-8">{children}</main>
      <footer className="border-t-2 border-ink/10 py-6 text-center text-xs text-muted">
        Made for Christmas 2026 · runs on AWS Lambda, API Gateway, DynamoDB, KMS &amp; Amplify · your chits are encrypted, and
        nobody (not even the organiser) can peek
      </footer>
    </div>
  );
}
