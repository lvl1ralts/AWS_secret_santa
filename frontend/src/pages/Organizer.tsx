import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, ApiError, type Explanation, type Group } from "../api";
import { Alert, Avatar, Badge, Button, Card, CardTitle, CopyField, formatDate, formatInr, inputClass, Spinner, Toast } from "../components/ui";
import { getToken, inviteLink, personalLink, rememberGroup, takeTokenFromHash } from "../tokens";

function Steps({ current }: { current: number }) {
  const steps = ["Invite friends", "Add rules (optional)", "Draw the chits"];
  return (
    <ol className="flex flex-wrap gap-2">
      {steps.map((s, i) => {
        const done = i < current;
        const active = i === current;
        return (
          <li
            key={s}
            className={`flex items-center gap-2 rounded-full border-2 px-3 py-1 text-xs font-bold ${
              done ? "border-ink bg-pine text-white" : active ? "border-ink bg-mustard text-ink shadow-chunky-sm" : "border-ink/25 bg-white/60 text-muted"
            }`}
          >
            <span>{done ? "✓" : i + 1}</span>
            {s}
          </li>
        );
      })}
    </ol>
  );
}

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
    return <Alert tone="error">This page needs the organiser's private link. Open the link you saved when you created the group.</Alert>;
  }
  if (!group) return error ? <Alert tone="error">{error}</Alert> : <Spinner label="Fetching your group…" />;

  const drawn = group.status === "DRAWN";
  const people = group.members;
  const memberToken = getToken(gid, "member");
  const hasRules = (group.rules ?? []).length > 0;
  const step = drawn ? 3 : people.length < 3 ? 0 : hasRules ? 2 : 1;
  const link = group.inviteCode ? inviteLink(group.inviteCode) : "";
  const whatsapp = `https://wa.me/?text=${encodeURIComponent(
    `🎁 Secret Santa time! Join "${group.name}" (budget ${formatInr(group.budgetInr)}${
      group.giftBy ? `, gifts by ${formatDate(group.giftBy)}` : ""
    }). Tap to join, no signup: ${link}`,
  )}`;

  const addRule = () =>
    run("rule", async () => {
      setGroup(await api<Group>("POST", `/groups/${gid}/rules`, { a, b }, token));
      setCheck(null);
      setA("");
      setB("");
    });

  const removeRule = (x: string, y: string) =>
    run("rule", async () => {
      setGroup(await api<Group>("DELETE", `/groups/${gid}/rules/${x}/${y}`, undefined, token));
      setCheck(null);
    });

  const doCheck = () => run("check", async () => setCheck(await api<Explanation>("POST", `/groups/${gid}/check`, undefined, token)));

  const allowAndRecheck = (x: string, y: string) =>
    run("check", async () => {
      setGroup(await api<Group>("DELETE", `/groups/${gid}/rules/${x}/${y}`, undefined, token));
      setCheck(await api<Explanation>("POST", `/groups/${gid}/check`, undefined, token));
    });

  const doDraw = () => {
    if (!confirm("Draw the chits now? This locks the group and its rules. Everyone will see only their own person.")) return;
    run("draw", async () => {
      const res = await api<{ n: number; method: string; elapsedMs: number }>("POST", `/groups/${gid}/draw`, undefined, token);
      setToast(`🎉 Chits drawn for ${res.n} people in ${res.elapsedMs} ms. Tell everyone to open their link!`);
      setCheck(null);
      await load();
    });
  };

  const remove = (id: string, name: string) => {
    const msg = drawn
      ? `Remove ${name}? We'll fix the draw automatically, changing as few chits as possible.`
      : `Remove ${name} from the group?`;
    if (!confirm(msg)) return;
    run(`remove-${id}`, async () => {
      const res = await api<{ changedCount: number }>("POST", `/groups/${gid}/members/${id}/remove`, undefined, token);
      setToast(
        drawn
          ? `${name} removed. ${res.changedCount} ${res.changedCount === 1 ? "chit" : "chits"} changed to keep things fair. Nobody else was touched.`
          : `${name} removed.`,
      );
      await load();
    });
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <Badge tone="gold">Organiser</Badge>
          <h1 className="mt-2 font-display text-4xl font-extrabold leading-tight">{group.name}</h1>
          <p className="mt-1 text-sm font-medium text-muted">
            {formatInr(group.budgetInr)} per gift{group.giftBy && ` · arrives by ${formatDate(group.giftBy)}`} · {people.length}{" "}
            {people.length === 1 ? "person" : "people"}
          </p>
        </div>
        {memberToken && (
          <Link
            to={`/g/${gid}/me`}
            className="rounded-2xl border-2 border-ink bg-white px-4 py-2 text-sm font-bold shadow-chunky-sm transition hover:bg-cream active:translate-x-[2px] active:translate-y-[2px] active:shadow-none"
          >
            {drawn ? "Open my chit →" : "My wishlist →"}
          </Link>
        )}
      </div>

      <Steps current={step} />
      {error && <Alert tone="error">{error}</Alert>}

      {!drawn && group.inviteCode && (
        <Card className="bg-[#e3f4ea]">
          <CardTitle hint="Send it to your WhatsApp group. Friends tap, type their name, done.">Invite your friends</CardTitle>
          <div className="grid gap-5 md:grid-cols-[1fr_auto] md:items-end">
            <div className="space-y-3">
              <CopyField label="Invite link" value={link} />
              <a
                href={whatsapp}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-2 rounded-2xl border-2 border-ink bg-[#25d366] px-4 py-2.5 text-sm font-bold text-ink shadow-chunky-sm transition hover:brightness-95 active:translate-x-[2px] active:translate-y-[2px] active:shadow-none"
              >
                Share on WhatsApp
              </a>
            </div>
            <div className="text-center">
              <span className="mb-1.5 block text-sm font-bold">or share the code</span>
              <div className="rotate-1 rounded-2xl border-2 border-dashed border-ink bg-paper px-4 py-3 font-mono text-2xl font-bold tracking-[0.2em] text-santa shadow-chunky-sm sm:px-5 sm:text-3xl sm:tracking-[0.25em]">
                {group.inviteCode}
              </div>
            </div>
          </div>
        </Card>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardTitle hint={drawn ? "Someone backing out? Remove them and the draw fixes itself." : "This list refreshes by itself as friends join."}>
            Who's in ({people.length})
          </CardTitle>
          <ul className="space-y-2">
            {people.map((m) => (
              <li key={m.id} className="flex items-center justify-between rounded-2xl border-2 border-ink/10 bg-paper px-3 py-2">
                <span className="flex items-center gap-3 font-bold">
                  <Avatar name={m.name} />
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
          {people.length < 3 && !drawn && <p className="mt-3 text-sm text-muted">Waiting for friends… Secret Santa is best with 3 or more.</p>}
        </Card>

        {!drawn ? (
          <Card>
            <CardTitle hint="Couples, siblings, flatmates: pick two people who shouldn't get each other.">Who shouldn't draw whom?</CardTitle>
            <div className="flex flex-col gap-2 sm:flex-row">
              <select className={inputClass} value={a} onChange={(e) => setA(e.target.value)}>
                <option value="">Pick someone</option>
                {people.map((m) => (
                  <option key={m.id} value={m.id}>
                    {m.name}
                  </option>
                ))}
              </select>
              <select className={inputClass} value={b} onChange={(e) => setB(e.target.value)}>
                <option value="">…and someone</option>
                {people
                  .filter((m) => m.id !== a)
                  .map((m) => (
                    <option key={m.id} value={m.id}>
                      {m.name}
                    </option>
                  ))}
              </select>
              <Button className="shrink-0 whitespace-nowrap" variant="secondary" disabled={!a || !b || a === b} busy={busy === "rule"} onClick={addRule}>
                Keep apart
              </Button>
            </div>
            <ul className="mt-4 space-y-2">
              {!hasRules && <li className="text-sm text-muted">No rules yet, so anyone can get anyone.</li>}
              {(group.rules ?? []).map((r) => (
                <li key={`${r.a}-${r.b}`} className="flex items-center justify-between gap-2 rounded-2xl border-2 border-ink/10 bg-paper px-3 py-2 text-sm">
                  <span>
                    <b>{r.aName}</b> ✕ <b>{r.bName}</b> <span className="text-muted">won't get each other</span>
                  </span>
                  <button
                    type="button"
                    aria-label={`Remove rule between ${r.aName} and ${r.bName}`}
                    className="shrink-0 rounded-full px-2 text-muted hover:bg-red-50 hover:text-santa"
                    title="Remove rule"
                    onClick={() => removeRule(r.a, r.b)}
                  >
                    ✕
                  </button>
                </li>
              ))}
            </ul>
          </Card>
        ) : (
          <Card className="bg-[#ffe0dc]">
            <CardTitle>The chits are out! 🎉</CardTitle>
            <div className="space-y-3 text-sm">
              <p>
                Everyone can open their own link to see who they're gifting. Drawn for <b>{group.draw?.n}</b> people in{" "}
                <b>{group.draw?.elapsedMs} ms</b>.
              </p>
              {Boolean(group.draw?.repairs) && (
                <p>
                  Dropouts handled: <b>{group.draw?.repairs}</b>. The last one changed just <b>{group.draw?.lastRepairChanged}</b>{" "}
                  {group.draw?.lastRepairChanged === 1 ? "chit" : "chits"}.
                </p>
              )}
              <div className="rounded-2xl border-2 border-ink bg-white p-3">
                <b>🔒 Even you can't see who got whom.</b> The chits are encrypted with AWS KMS, and only the app's server is
                allowed to unlock them, one person at a time.
              </div>
            </div>
          </Card>
        )}
      </div>

      {!drawn && (
        <Card>
          <CardTitle hint="Added rules? Check first. When everyone's in, draw the chits.">Ready to draw?</CardTitle>
          <div className="flex flex-wrap gap-3">
            <Button variant="secondary" busy={busy === "check"} onClick={doCheck} disabled={people.length < 2}>
              Check my rules
            </Button>
            <Button className="px-6" busy={busy === "draw"} onClick={doDraw} disabled={people.length < 2}>
              🎁 Draw the chits
            </Button>
          </div>
          {check && (
            <div className="mt-4">
              {check.possible ? (
                <Alert tone="ok">✓ {check.message}</Alert>
              ) : (
                <div className="space-y-3">
                  <Alert tone="error">
                    <b>Uh oh, no fair draw is possible.</b> {check.message}
                  </Alert>
                  {check.suggestions && check.suggestions.length > 0 && (
                    <div>
                      <p className="mb-2 text-sm font-bold">Any one of these fixes it:</p>
                      <div className="flex flex-wrap gap-2">
                        {check.suggestions.map((s) => (
                          <Button key={`${s.a}-${s.b}`} variant="green" onClick={() => allowAndRecheck(s.a, s.b)}>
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

      <Card className="border-dashed shadow-none">
        <CardTitle hint="This link is your key to this page. Keep it private; anyone with it can manage the group.">Your organiser link</CardTitle>
        <CopyField label="Save or bookmark this" value={personalLink(gid, "admin", token)} />
      </Card>

      <Toast message={toast} onDone={clearToast} />
    </div>
  );
}
