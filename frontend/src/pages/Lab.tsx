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
        <Badge tone="gold">Live on AWS Lambda</Badge>
        <h1 className="mt-2 font-display text-4xl font-extrabold leading-tight text-ink">Engine Lab</h1>
        <p className="mt-2 max-w-3xl text-muted">
          <b className="text-ink">Stress-test the draw engine live on AWS Lambda.</b> Generate random groups with rules and dropouts, measure
          how fast draws and repairs run, and verify every single result is valid. Nothing is stored.
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-5">
        <Card className="lg:col-span-2">
          <CardTitle>Set up a test</CardTitle>
          <div className="space-y-4">
            <Field label={`Group size: ${n.toLocaleString("en-IN")} people`}>
              <input
                type="range"
                min={2}
                max={2000}
                step={1}
                value={n}
                onChange={(e) => setN(Number(e.target.value))}
                className="w-full cursor-pointer accent-[#e23b2e]"
              />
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
            <label className="flex cursor-pointer items-center gap-2.5 text-sm font-medium text-ink">
              <input
                type="checkbox"
                checked={couples}
                onChange={(e) => setCouples(e.target.checked)}
                className="h-4 w-4 cursor-pointer rounded accent-[#136f45]"
              />
              Also block couples (everyone has a partner they can't draw)
            </label>
            <Field label={`Dropouts after each draw: ${dropouts}`}>
              <input
                type="range"
                min={0}
                max={5}
                value={dropouts}
                onChange={(e) => setDropouts(Number(e.target.value))}
                className="w-full cursor-pointer accent-[#e23b2e]"
              />
            </Field>
            <Field label="How many groups">
              <div className="flex gap-2">
                {RUNS.map((r) => (
                  <button
                    key={r}
                    type="button"
                    onClick={() => setRuns(r)}
                    disabled={n * r > MAX_WORK}
                    className={`flex-1 rounded-2xl border-2 px-2 py-2 text-sm font-bold transition disabled:cursor-not-allowed disabled:opacity-30 ${
                      runs === r
                        ? "border-ink bg-mustard text-ink shadow-chunky-sm"
                        : "border-ink/30 bg-paper text-muted hover:border-ink hover:text-ink"
                    }`}
                  >
                    {r.toLocaleString("en-IN")}
                  </button>
                ))}
              </div>
            </Field>
            {denseTooBig && <Alert tone="info">Extreme rules are capped at 400 people per group.</Alert>}
            {tooMuch && <Alert tone="info">Keep size × groups at 40,000 or less per run.</Alert>}
            <Button className="w-full py-3" busy={busy} disabled={denseTooBig || tooMuch} onClick={run}>
              ▶ Run on AWS Lambda
            </Button>
          </div>
        </Card>

        <Card className="lg:col-span-3">
          <CardTitle hint={result ? `Total ${result.totalMs} ms inside Lambda · ${roundTrip} ms round trip from your browser` : undefined}>
            Results
          </CardTitle>
          {error && <Alert tone="error">{error}</Alert>}
          {!result && !error && (
            <div className="rounded-2xl border-2 border-dashed border-ink/25 bg-cream/60 px-5 py-10 text-center">
              <p className="font-display text-lg font-bold text-ink">Ready when you are</p>
              <p className="mt-1 text-sm text-muted">Pick a group size and rule mix, then hit Run to watch the live Lambda timings.</p>
            </div>
          )}
          {result && (
            <div className="animate-rise space-y-5">
              <div className="flex flex-wrap gap-2">
                {result.allValid ? (
                  <Badge tone="green">✓ Every draw and repair verified valid</Badge>
                ) : (
                  <Badge tone="red">Invalid result found</Badge>
                )}
                <Badge>
                  {result.runs.toLocaleString("en-IN")} {result.runs === 1 ? "group" : "groups"} × {result.groupSize.toLocaleString("en-IN")} people
                </Badge>
                {result.impossible > 0 && <Badge tone="gold">{result.impossible} impossible (explained)</Badge>}
              </div>
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                {[
                  ["Draw (median)", `${result.drawMs.p50} ms`, "bg-cream"],
                  ["Draw (p95)", `${result.drawMs.p95} ms`, "bg-mustard/30"],
                  ["Draw (slowest)", `${result.drawMs.max} ms`, "bg-[#ffe0dc]"],
                ].map(([label, value, bg]) => (
                  <div key={label} className={`rounded-2xl border-2 border-ink ${bg} p-3 shadow-chunky-sm`}>
                    <p className="text-xs font-bold text-muted">{label}</p>
                    <p className="mt-1 whitespace-nowrap font-display text-xl font-extrabold text-ink sm:text-2xl">{value}</p>
                  </div>
                ))}
              </div>
              {result.repairs > 0 && (
                <div>
                  <p className="mb-2.5 text-sm text-ink">
                    Dropout repairs: <b>{result.repairs}</b> (median <b>{result.repairMs.p50} ms</b>). How many chits each repair changed:
                  </p>
                  <div className="space-y-2">
                    {sizes.map(([size, count]) => (
                      <div key={size} className="flex items-center gap-3 text-sm">
                        <span className="w-24 shrink-0 font-bold text-muted">
                          {size} {size === "1" ? "change" : "changes"}
                        </span>
                        <div className="h-5 flex-1 overflow-hidden rounded-full border-2 border-ink bg-cream">
                          <div
                            className="h-full rounded-full bg-pine transition-all duration-300"
                            style={{ width: `${Math.max(4, (count / maxCount) * 100)}%` }}
                          />
                        </div>
                        <span className="w-10 shrink-0 text-right font-bold text-ink">{count}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
              <p className="text-xs text-muted">
                Methods used:{" "}
                <span className="font-mono font-semibold text-ink">
                  {Object.entries(result.methods)
                    .map(([m, c]) => `${m} ×${c}`)
                    .join(", ") || "n/a"}
                </span>
                . &ldquo;rejection&rdquo; is exactly uniform; the MCMC fallbacks handle very dense rules.
              </p>
              {result.impossibleExample && (
                <Alert tone="info">
                  <b>Example impossible group:</b> {result.impossibleExample.people} people could only buy for{" "}
                  {result.impossibleExample.options}. The engine explains this instead of failing silently.
                </Alert>
              )}
            </div>
          )}
        </Card>
      </div>

      <Card className="bg-paper">
        <CardTitle hint="Run on GitHub Actions with random and deliberately nasty groups (sizes 2 to 1,000).">
          Stress test: 100,000 groups, 0 failures
        </CardTitle>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {[
            ["72,866", "valid draws, all verified", "bg-[#e3f4ea]"],
            ["27,134", "impossible groups, all explained", "bg-[#ffe0dc]"],
            ["121,111", "dropout repairs, all valid", "bg-mustard/40"],
            ["80%", "of repairs changed just 1 chit", "bg-cream"],
          ].map(([big, small, bg]) => (
            <div key={small} className={`rounded-2xl border-2 border-ink ${bg} p-4 shadow-chunky-sm`}>
              <p className="font-display text-3xl font-extrabold text-ink">{big}</p>
              <p className="mt-1 text-xs font-bold text-ink/75">{small}</p>
            </div>
          ))}
        </div>
        <p className="mt-4 text-sm text-muted">
          Small groups were also checked against brute force: every repair used the true minimum number of changes.{" "}
          <a
            className="font-bold text-santa hover:underline"
            href="https://github.com/lvl1ralts/AWS_secret_santa/tree/main/docs/results"
            target="_blank"
            rel="noreferrer"
          >
            Raw results →
          </a>
        </p>
      </Card>
    </div>
  );
}
