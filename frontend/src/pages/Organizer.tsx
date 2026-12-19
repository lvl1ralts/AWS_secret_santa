import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, ApiError, type Explanation, type Group } from "../api";
import {
  Alert,
  Badge,
  Button,
  Card,
  CardTitle,
  CopyField,
  formatDate,
  formatInr,
  inputClass,
  Spinner,
  Toast,
} from "../components/ui";
import { getToken, inviteLink, personalLink, rememberGroup, takeTokenFromHash } from "../tokens";

export default function Organizer() {
  const { gid = "" } = useParams();
  const [token] = useState(() => takeTokenFromHash(gid, "admin"));
  const [group, setGroup] = useState<Group | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [toast, setToast] = useState<string | null>(null);
  const [check, setCheck] = useState<Explanation | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [a, setA] = useState("");
  const [b, setB] = useState("");
  const clearToast = useCallback(() => setToast(null), []);

  const load = useCallback(async () => {
    if (!token) return;
    try {
      const g = await api<Group>("GET", `/groups/${gid}`, undefined, token);
      setGroup(g);
      rememberGroup(gid, g.name, true);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Couldn't load the group.");
    }
  }, [gid, token]);

  useEffect(() => {
    load();
    const t = setInterval(load, 8000); // pick up friends joining
    return () => clearInterval(t);
  }, [load]);

  async function run<T>(label: string, fn: () => Promise<T>): Promise<T | undefined> {
    setBusy(label);
    setError(null);
    try {
      return await fn();
    } catch (err) {
      if (err instanceof ApiError && err.code === "INFEASIBLE" && err.data?.explanation) {
        setCheck(err.data.explanation as Explanation);
        // After the draw the check card is hidden, so say it in the error banner instead.
        if (group?.status === "DRAWN") setError(err.message);
      } else {
        setError(err instanceof ApiError ? err.message : "Something went wrong.");
      }
      return undefined;
    } finally {
      setBusy(null);
    }
  }

  if (!token) {
    return (
      <Alert tone="error">
        This page needs the organiser's private link. Open the link you saved when you created the group.
      </Alert>
    );
  }
  if (!group) return error ? <Alert tone="error">{error}</Alert> : <Spinner />;

  const drawn = group.status === "DRAWN";
  const others = group.members;
  const memberToken = getToken(gid, "member");

  const addRule = () =>
    run("rule", async () => {
      const g = await api<Group>("POST", `/groups/${gid}/rules`, { a, b }, token);
      setGroup(g);
      setCheck(null);
      setA("");
      setB("");
    });

  const removeRule = (x: string, y: string) =>
    run("rule", async () => {
      const g = await api<Group>("DELETE", `/groups/${gid}/rules/${x}/${y}`, undefined, token);
      setGroup(g);
      setCheck(null);
    });

  const doCheck = () =>
    run("check", async () => setCheck(await api<Explanation>("POST", `/groups/${gid}/check`, undefined, token)));

  const allowAndRecheck = (x: string, y: string) =>
    run("check", async () => {
      const g = await api<Group>("DELETE", `/groups/${gid}/rules/${x}/${y}`, undefined, token);
      setGroup(g);
      setCheck(await api<Explanation>("POST", `/groups/${gid}/check`, undefined, token));
    });

  const doDraw = () => {
    if (!confirm("Draw names now? This locks the group and its rules. Everyone will see only their own person.")) return;
    run("draw", async () => {
      const res = await api<{ n: number; method: string; elapsedMs: number }>("POST", `/groups/${gid}/draw`, undefined, token);
      setToast(`Names drawn for ${res.n} people in ${res.elapsedMs} ms. Everyone can now see their own match.`);
      setCheck(null);
      await load();
    });
  };

  const remove = (id: string, name: string) => {
    const msg = drawn
      ? `Remove ${name}? The draw will be repaired automatically, changing as few matches as possible.`
      : `Remove ${name} from the group?`;
    if (!confirm(msg)) return;
    run(`remove-${id}`, async () => {
      const res = await api<{ changedCount: number }>("POST", `/groups/${gid}/members/${id}/remove`, undefined, token);
      setToast(
        drawn
          ? `${name} removed. ${res.changedCount} ${res.changedCount === 1 ? "match" : "matches"} changed to keep the draw valid. Nobody else was affected.`
          : `${name} removed.`,
      );
      await load();
    });
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="text-sm text-slate-400">Organiser page</p>
          <h1 className="text-3xl font-bold text-white">{group.name}</h1>
          <p className="mt-1 text-sm text-slate-400">
            Budget {formatInr(group.budgetInr)}
            {group.giftBy && ` · gifts by ${formatDate(group.giftBy)}`} · {group.memberCount} people
          </p>
        </div>
        <div className="flex items-center gap-3">
          {drawn ? <Badge tone="green">Names drawn</Badge> : <Badge tone="gold">Open for joining</Badge>}
          {memberToken && (
            <Link to={`/g/${gid}/me`} className="text-sm text-gold hover:underline">
              My own Santa page →
            </Link>
          )}
        </div>
      </div>

      {error && <Alert tone="error">{error}</Alert>}

      {!drawn && group.inviteCode && (
        <Card>
          <CardTitle hint="Send this to your friends on WhatsApp. They join with one tap and no signup.">Invite friends</CardTitle>
          <div className="grid gap-4 md:grid-cols-2">
            <CopyField label="Invite link" value={inviteLink(group.inviteCode)} />
            <div>
              <span className="mb-1.5 block text-sm font-medium text-slate-300">Or the code</span>
              <div className="rounded-xl border border-dashed border-gold/40 bg-night/60 px-4 py-2 text-center font-mono text-2xl tracking-[0.3em] text-gold">
                {group.inviteCode}
              </div>
            </div>
          </div>
        </Card>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardTitle hint={drawn ? "If someone drops out, remove them. The draw repairs itself." : "Updates automatically as friends join."}>
            People ({others.length})
          </CardTitle>
          <ul className="divide-y divide-line/60">
            {others.map((m) => (
              <li key={m.id} className="flex items-center justify-between py-2.5">
                <span className="flex items-center gap-2">
                  <span className="flex h-8 w-8 items-center justify-center rounded-full bg-panel2 text-sm font-semibold text-gold">
                    {m.name.slice(0, 1).toUpperCase()}
                  </span>
                  {m.name}
                  {m.isOrganizer && <Badge>organiser</Badge>}
                </span>
                {!m.isOrganizer && (
                  <Button variant="ghost" className="px-2 py-1 text-xs" busy={busy === `remove-${m.id}`} onClick={() => remove(m.id, m.name)}>
                    Remove
                  </Button>
                )}
              </li>
            ))}
          </ul>
        </Card>

        {!drawn ? (
          <Card>
            <CardTitle hint="Couples, siblings, flatmates: pick two people who shouldn't draw each other.">Rules</CardTitle>
            <div className="flex flex-col gap-2 sm:flex-row">
              <select className={inputClass} value={a} onChange={(e) => setA(e.target.value)}>
                <option value="">Person…</option>
                {others.map((m) => (
                  <option key={m.id} value={m.id}>
                    {m.name}
                  </option>
                ))}
              </select>
              <select className={inputClass} value={b} onChange={(e) => setB(e.target.value)}>
                <option value="">…and person</option>
                {others
                  .filter((m) => m.id !== a)
                  .map((m) => (
                    <option key={m.id} value={m.id}>
                      {m.name}
                    </option>
                  ))}
              </select>
              <Button variant="secondary" disabled={!a || !b || a === b} busy={busy === "rule"} onClick={addRule}>
                Block
              </Button>
            </div>
            <ul className="mt-4 space-y-2">
              {(group.rules ?? []).length === 0 && <li className="text-sm text-slate-500">No rules yet. Anyone can draw anyone.</li>}
              {(group.rules ?? []).map((r) => (
                <li key={`${r.a}-${r.b}`} className="flex items-center justify-between rounded-xl bg-night/50 px-3 py-2 text-sm">
                  <span>
                    {r.aName} <span className="text-slate-500">can't draw</span> {r.bName} <span className="text-slate-500">(and the other way round)</span>
                  </span>
                  <button className="text-slate-500 hover:text-berry" title="Remove rule" onClick={() => removeRule(r.a, r.b)}>
                    ✕
                  </button>
                </li>
              ))}
            </ul>
          </Card>
        ) : (
          <Card>
            <CardTitle>Draw done ✓</CardTitle>
            <div className="space-y-3 text-sm text-slate-300">
              <p>
                Everyone can open their own page to see who they're buying for. Drawn for <b>{group.draw?.n}</b> people in{" "}
                <b>{group.draw?.elapsedMs} ms</b> ({group.draw?.method === "rejection" ? "exactly uniform" : "near-uniform"} sampling).
              </p>
              {Boolean(group.draw?.repairs) && (
                <p>
                  Repairs after dropouts: <b>{group.draw?.repairs}</b> · last one changed <b>{group.draw?.lastRepairChanged}</b>{" "}
                  {group.draw?.lastRepairChanged === 1 ? "match" : "matches"}.
                </p>
              )}
              <Alert tone="info">
                🔒 Even you can't see who drew whom. The pairings are encrypted with AWS KMS, and only the app's server is allowed to
                decrypt them, one person at a time.
              </Alert>
            </div>
          </Card>
        )}
      </div>

      {!drawn && (
        <Card>
          <CardTitle hint="Check first if you've added rules. When everyone's in, draw names.">Check &amp; draw</CardTitle>
          <div className="flex flex-wrap gap-3">
            <Button variant="secondary" busy={busy === "check"} onClick={doCheck} disabled={others.length < 2}>
              Check the rules
            </Button>
            <Button busy={busy === "draw"} onClick={doDraw} disabled={others.length < 2}>
              🎁 Draw names
            </Button>
          </div>
          {others.length < 3 && <p className="mt-3 text-sm text-slate-500">Tip: Secret Santa works best with 3 or more people.</p>}
          {check && (
            <div className="mt-4">
              {check.possible ? (
                <Alert tone="ok">✓ {check.message}</Alert>
              ) : (
                <div className="space-y-3">
                  <Alert tone="error">
                    <b>No valid draw is possible.</b> {check.message}
                  </Alert>
                  {check.suggestions && check.suggestions.length > 0 && (
                    <div>
                      <p className="mb-2 text-sm text-slate-400">Any one of these fixes it:</p>
                      <div className="flex flex-wrap gap-2">
                        {check.suggestions.map((s) => (
                          <Button key={`${s.a}-${s.b}`} variant="secondary" onClick={() => allowAndRecheck(s.a, s.b)}>
                            {s.text}
                          </Button>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              )}
            </div>
          )}
        </Card>
      )}

      <Card>
        <CardTitle hint="This link is the only way back to this page. Keep it private; it controls the group.">Your organiser link</CardTitle>
        <CopyField label="Bookmark or save this" value={personalLink(gid, "admin", token)} />
      </Card>

      <Toast message={toast} onDone={clearToast} />
    </div>
  );
}
