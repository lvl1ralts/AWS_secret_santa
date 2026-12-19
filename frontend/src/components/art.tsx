import type { CSSProperties } from "react";

// Small hand-drawn style illustrations, all inline SVG (no image files to load).

export function Bunting() {
  const colors = ["#e23b2e", "#136f45", "#ffc93c", "#2f6fdb", "#e23b2e", "#ffc93c", "#136f45", "#8b3fc9"];
  const flags = Array.from({ length: 40 }, (_, i) => i);
  return (
    <svg className="block h-5 w-full" viewBox="0 0 800 20" preserveAspectRatio="none" aria-hidden="true">
      <line x1="0" y1="1.5" x2="800" y2="1.5" stroke="#1d1a16" strokeWidth="1.5" />
      {flags.map((i) => (
        <polygon key={i} points={`${i * 20 + 2},2 ${i * 20 + 18},2 ${i * 20 + 10},17`} fill={colors[i % colors.length]} stroke="#1d1a16" strokeWidth="1" />
      ))}
    </svg>
  );
}

export function GiftLogo({ className = "h-8 w-8" }: { className?: string }) {
  return (
    <svg viewBox="0 0 64 64" className={className} aria-hidden="true">
      <rect x="9" y="26" width="46" height="32" rx="5" fill="#e23b2e" stroke="#1d1a16" strokeWidth="3" />
      <rect x="5" y="17" width="54" height="12" rx="4" fill="#ff6b5e" stroke="#1d1a16" strokeWidth="3" />
      <rect x="28" y="17" width="8" height="41" fill="#ffc93c" stroke="#1d1a16" strokeWidth="3" />
      <path d="M32 17c-5-11-17-10-14-2 2 4 9 3 14 2zm0 0c5-11 17-10 14-2-2 4-9 3-14 2z" fill="#ffc93c" stroke="#1d1a16" strokeWidth="3" strokeLinejoin="round" />
    </svg>
  );
}

/** A bowl of folded paper chits, the classic way names get drawn at Indian family get-togethers. */
export function ChitBowl({ className = "" }: { className?: string }) {
  const chits = [
    { x: 70, y: 70, r: -18, c: "#fffdf6" },
    { x: 108, y: 58, r: 12, c: "#fff1c2" },
    { x: 146, y: 72, r: -6, c: "#fffdf6" },
    { x: 92, y: 40, r: 24, c: "#ffe0dc" },
    { x: 128, y: 34, r: -14, c: "#e3f4ea" },
  ];
  return (
    <svg viewBox="0 0 240 200" className={className} aria-hidden="true">
      <ellipse cx="120" cy="186" rx="86" ry="9" fill="#1d1a16" opacity="0.12" />
      {chits.map((ch, i) => (
        <g key={i} transform={`translate(${ch.x} ${ch.y}) rotate(${ch.r})`}>
          <rect x="-20" y="-11" width="40" height="22" rx="3" fill={ch.c} stroke="#1d1a16" strokeWidth="2.5" />
          <line x1="-20" y1="0" x2="20" y2="0" stroke="#1d1a16" strokeWidth="1.5" opacity="0.5" />
        </g>
      ))}
      <path d="M28 92h184c-4 52-42 86-92 86S32 144 28 92z" fill="#e23b2e" stroke="#1d1a16" strokeWidth="3.5" strokeLinejoin="round" />
      <path d="M44 112c40 10 112 10 152 0" stroke="#ffc93c" strokeWidth="6" fill="none" strokeLinecap="round" />
      <path d="M56 136c34 8 94 8 128 0" stroke="#fffdf6" strokeWidth="4" fill="none" strokeLinecap="round" opacity="0.8" />
      <rect x="20" y="84" width="200" height="14" rx="7" fill="#ff6b5e" stroke="#1d1a16" strokeWidth="3.5" />
      <g transform="translate(196 40) rotate(18)">
        <rect x="-24" y="-13" width="48" height="26" rx="3" fill="#fffdf6" stroke="#1d1a16" strokeWidth="2.5" />
        <text x="0" y="5" textAnchor="middle" fontFamily="Bricolage Grotesque, sans-serif" fontWeight="800" fontSize="13" fill="#e23b2e">
          ?
        </text>
      </g>
      <path d="M206 18l3 6 6 3-6 3-3 6-3-6-6-3 6-3z" fill="#ffc93c" stroke="#1d1a16" strokeWidth="1.5" />
      <path d="M30 40l2 4 4 2-4 2-2 4-2-4-4-2 4-2z" fill="#2f6fdb" stroke="#1d1a16" strokeWidth="1.5" />
    </svg>
  );
}

/** A folded chit waiting to be opened. */
export function FoldedChit({ className = "" }: { className?: string }) {
  return (
    <svg viewBox="0 0 200 120" className={className} aria-hidden="true">
      <ellipse cx="100" cy="112" rx="70" ry="6" fill="#1d1a16" opacity="0.12" />
      <path d="M20 30 L100 18 L180 30 L180 96 L100 104 L20 96 Z" fill="#fffdf6" stroke="#1d1a16" strokeWidth="3" strokeLinejoin="round" />
      <path d="M100 18 L100 104" stroke="#1d1a16" strokeWidth="2" opacity="0.4" />
      <path d="M20 30 L100 60 L180 30" fill="none" stroke="#1d1a16" strokeWidth="2" opacity="0.35" />
      <circle cx="100" cy="60" r="13" fill="#e23b2e" stroke="#1d1a16" strokeWidth="2.5" />
      <text x="100" y="65" textAnchor="middle" fontFamily="Bricolage Grotesque, sans-serif" fontWeight="800" fontSize="14" fill="#fff">
        S
      </text>
    </svg>
  );
}

export function Snowflake({ className = "h-5 w-5" }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" className={className} aria-hidden="true">
      <g stroke="currentColor" strokeWidth="2" strokeLinecap="round">
        <path d="M12 2v20M3.3 7l17.4 10M3.3 17L20.7 7" />
        <path d="M9 4l3 2 3-2M9 20l3-2 3 2" />
      </g>
    </svg>
  );
}

/** One-shot festive confetti burst when a member opens their folded chit. */
export function ConfettiBurst() {
  const pieces = [
    { x: "10%", tx: "-40px", ty: "-50px", r: "-35deg", c: "#e23b2e" },
    { x: "20%", tx: "-24px", ty: "-72px", r: "45deg", c: "#ffc93c" },
    { x: "32%", tx: "-12px", ty: "-60px", r: "-20deg", c: "#136f45" },
    { x: "45%", tx: "10px", ty: "-78px", r: "65deg", c: "#2f6fdb" },
    { x: "55%", tx: "18px", ty: "-64px", r: "-50deg", c: "#ffc93c" },
    { x: "68%", tx: "30px", ty: "-70px", r: "30deg", c: "#8b3fc9" },
    { x: "80%", tx: "38px", ty: "-52px", r: "-40deg", c: "#136f45" },
    { x: "90%", tx: "46px", ty: "-44px", r: "55deg", c: "#e23b2e" },
  ];
  return (
    <div className="pointer-events-none absolute inset-x-0 top-16 flex justify-center overflow-visible" aria-hidden="true">
      {pieces.map((p, i) => (
        <span
          key={i}
          className="confetti-piece absolute h-3 w-2 rounded-sm border border-ink"
          style={
            {
              left: p.x,
              backgroundColor: p.c,
              "--tx": p.tx,
              "--ty": p.ty,
              "--rot": p.r,
              animationDelay: `${i * 25}ms`,
            } as CSSProperties
          }
        />
      ))}
    </div>
  );
}
