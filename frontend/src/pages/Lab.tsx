import { useState } from "react";
import { api, ApiError, type LabResult } from "../api";
import { Alert, Badge, Button, Card, CardTitle, Field, inputClass } from "../components/ui";

const DENSITIES = [
  { value: 0, label: "No rules" },
  { value: 0.02, label: "Light (2% of pairs blocked)" },
  { value: 0.05, label: "Some (5%)" },
  { value: 0.2, label: "Heavy (20%)" },
  { value: 0.6, label: "Extreme (60%, adversarial)" },
];
const RUNS = [1, 10, 100, 1000];
const MAX_WORK = 40000;

export default function Lab() {
  const [n, setN] = useState(1000);
  const [density, setDensity] = useState(0.02);
  const [couples, setCouples] = useState(true);
  const [dropouts, setDropouts] = useState(2);
  const [runs, setRuns] = useState(10);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<LabResult | null>(null);
  const [roundTrip, setRoundTrip] = useState<number | null>(null);

  const denseTooBig = density > 0.3 && n > 400;
  const tooMuch = n * runs > MAX_WORK;

  async function run() {
    setBusy(true);
    setError(null);
    const t0 = performance.now();
    try {
      setResult(await api<LabResult>("POST", "/lab/run", { n, density, couples, dropouts, runs }));
      setRoundTrip(Math.round(performance.now() - t0));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Something went wrong.");
    } finally {
      setBusy(false);
    }
  }

  const sizes = result ? Object.entries(result.repairSizes) : [];
  const maxCount = Math.max(1, ...sizes.map(([, v]) => v));

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-white">Engine Lab</h1>
        <p className="mt-2 max-w-3xl text-slate-300">
          Generate random groups and run the <b>real draw engine</b> on AWS Lambda. Every draw and every dropout repair is checked by
          an independent verifier. Nothing is stored.
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-5">
        <Card className="lg:col-span-2">
          <CardTitle>Set up a test</CardTitle>
          <div className="space-y-4">
            <Field label={`Group size: ${n.toLocaleString("en-IN")} people`}>
              <input type="range" min={2} max={2000} step={1} value={n} onChange={(e) => setN(Number(e.target.value))} className="w-full accent-[#f5c451]" />
            </Field>
            <Field label="Rules (pairs who can't draw each other)">
              <select className={inputClass} value={density} onChange={(e) => setDensity(Number(e.target.value))}>
                {DENSITIES.map((d) => (
                  <option key={d.value} value={d.value}>
                    {d.label}
                  </option>
                ))}
              </select>
            </Field>
            <label className="flex items-center gap-2 text-sm text-slate-300">
              <input type="checkbox" checked={couples} onChange={(e) => setCouples(e.target.checked)} className="accent-[#f5c451]" />
              Also block couples (everyone has a partner they can't draw)
            </label>
            <Field label={`Dropouts after each draw: ${dropouts}`}>
              <input type="range" min={0} max={5} value={dropouts} onChange={(e) => setDropouts(Number(e.target.value))} className="w-full accent-[#f5c451]" />
            </Field>
            <Field label="How many groups">
              <div className="flex gap-2">
                {RUNS.map((r) => (
                  <button
                    key={r}
                    onClick={() => setRuns(r)}
                    disabled={n * r > MAX_WORK}
                    className={`flex-1 rounded-xl border px-2 py-2 text-sm disabled:opacity-30 ${
                      runs === r ? "border-gold bg-gold/10 text-gold" : "border-line text-slate-300"
                    }`}
                  >
                    {r.toLocaleString("en-IN")}
                  </button>
                ))}
              </div>
            </Field>
            {denseTooBig && <Alert tone="info">Extreme rules are capped at 400 people per group.</Alert>}
            {tooMuch && <Alert tone="info">Keep size × groups at 40,000 or less per run.</Alert>}
            <Button className="w-full" busy={busy} disabled={denseTooBig || tooMuch} onClick={run}>
              ▶ Run on AWS Lambda
            </Button>
          </div>
        </Card>

        <Card className="lg:col-span-3">
          <CardTitle hint={result ? `Total ${result.totalMs} ms inside Lambda · ${roundTrip} ms round trip from your browser` : undefined}>
            Results
          </CardTitle>
          {error && <Alert tone="error">{error}</Alert>}
          {!result && !error && <p className="text-sm text-slate-500">Pick a setup and press Run.</p>}
          {result && (
            <div className="space-y-5">
              <div className="flex flex-wrap gap-2">
                {result.allValid ? <Badge tone="green">✓ Every draw and repair verified valid</Badge> : <Badge tone="red">Invalid result found</Badge>}
                <Badge>{result.runs.toLocaleString("en-IN")} groups × {result.groupSize.toLocaleString("en-IN")} people</Badge>
                {result.impossible > 0 && <Badge tone="gold">{result.impossible} impossible (explained)</Badge>}
              </div>
              <div className="grid grid-cols-3 gap-3">
                {[
                  ["Draw (median)", `${result.drawMs.p50} ms`],
                  ["Draw (p95)", `${result.drawMs.p95} ms`],
                  ["Draw (slowest)", `${result.drawMs.max} ms`],
                ].map(([label, value]) => (
                  <div key={label} className="rounded-xl bg-night/60 p-3">
                    <p className="text-xs text-slate-400">{label}</p>
                    <p className="mt-1 text-xl font-semibold text-white">{value}</p>
                  </div>
                ))}
              </div>
              {result.repairs > 0 && (
                <div>
                  <p className="mb-2 text-sm text-slate-300">
                    Dropout repairs: <b>{result.repairs}</b> (median {result.repairMs.p50} ms). How many matches each repair changed:
                  </p>
                  <div className="space-y-1.5">
                    {sizes.map(([size, count]) => (
                      <div key={size} className="flex items-center gap-2 text-sm">
                        <span className="w-24 shrink-0 text-slate-400">
                          {size} {size === "1" ? "change" : "changes"}
                        </span>
                        <div className="h-5 rounded bg-holly/70" style={{ width: `${Math.max(4, (count / maxCount) * 100)}%` }} />
                        <span className="text-slate-300">{count}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
              <p className="text-xs text-slate-500">
                Methods used:{" "}
                {Object.entries(result.methods)
                  .map(([m, c]) => `${m} ×${c}`)
                  .join(", ") || "n/a"}
                . "rejection" is exactly uniform; the MCMC fallbacks handle very dense rules.
              </p>
              {result.impossibleExample && (
                <Alert tone="info">
                  Example impossible group: {result.impossibleExample.people} people could only buy for {result.impossibleExample.options}.
                  The engine explains this instead of failing silently.
                </Alert>
              )}
            </div>
          )}
        </Card>
      </div>

      <Card>
        <CardTitle hint="Run on GitHub Actions with random and deliberately nasty groups (sizes 2 to 1,000).">Stress test: 100,000 groups, 0 failures</CardTitle>
        <div className="grid gap-3 sm:grid-cols-4">
          {[
            ["72,866", "valid draws, all verified"],
            ["27,134", "impossible groups, all explained"],
            ["121,111", "dropout repairs, all valid"],
            ["80%", "of repairs changed just 1 match"],
          ].map(([big, small]) => (
            <div key={small} className="rounded-xl bg-night/60 p-4">
              <p className="text-2xl font-bold text-gold">{big}</p>
              <p className="mt-1 text-xs text-slate-400">{small}</p>
            </div>
          ))}
        </div>
        <p className="mt-4 text-sm text-slate-400">
          Small groups were also checked against brute force: every repair used the true minimum number of changes.{" "}
          <a className="text-gold hover:underline" href="https://github.com/lvl1ralts/AWS_secret_santa/tree/main/docs/results" target="_blank" rel="noreferrer">
            Raw results
          </a>
        </p>
      </Card>
    </div>
  );
}
