import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, ApiError } from "../api";
import { Alert, Button, Card, CardTitle, Field, inputClass } from "../components/ui";
import { myGroups, rememberGroup, saveToken } from "../tokens";

interface Created {
  groupId: string;
  memberId: string;
  inviteCode: string;
  adminToken: string;
  memberToken: string;
}

export default function Home() {
  const navigate = useNavigate();
  const [name, setName] = useState("");
  const [organizer, setOrganizer] = useState("");
  const [budget, setBudget] = useState("500");
  const [giftBy, setGiftBy] = useState("2026-12-25");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [code, setCode] = useState("");
  const groups = myGroups();

  async function create(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const res = await api<Created>("POST", "/groups", {
        name,
        organizerName: organizer,
        budgetInr: Number(budget) || 0,
        giftBy,
      });
      saveToken(res.groupId, "admin", res.adminToken);
      saveToken(res.groupId, "member", res.memberToken);
      rememberGroup(res.groupId, name, true);
      navigate(`/g/${res.groupId}/admin`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Something went wrong.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-10">
      <section className="pt-4 text-center">
        <p className="mb-3 text-sm uppercase tracking-[0.2em] text-gold">Christmas 2026 · for friends in different cities</p>
        <h1 className="text-4xl font-bold tracking-tight text-white sm:text-5xl">
          Secret Santa, <span className="text-gold">sorted.</span>
        </h1>
        <p className="mx-auto mt-4 max-w-2xl text-slate-300">
          A fair draw that respects your rules (couples, siblings, flatmates), fixes dropouts by changing as few matches as
          possible, and keeps every pairing secret. <strong className="text-white">Not even the organiser can peek.</strong>
        </p>
      </section>

      <div className="grid gap-6 md:grid-cols-5">
        <Card className="md:col-span-3">
          <CardTitle hint="You'll get an invite link to share and a private organiser page.">Start a Secret Santa</CardTitle>
          <form onSubmit={create} className="space-y-4">
            <Field label="Group name">
              <input className={inputClass} required maxLength={60} value={name} onChange={(e) => setName(e.target.value)} placeholder="College gang Xmas 2026" />
            </Field>
            <Field label="Your name" hint="You're in the draw too.">
              <input className={inputClass} required maxLength={40} value={organizer} onChange={(e) => setOrganizer(e.target.value)} placeholder="Aman" />
            </Field>
            <div className="grid grid-cols-2 gap-4">
              <Field label="Budget (₹)">
                <input className={inputClass} type="number" min={0} max={1000000} value={budget} onChange={(e) => setBudget(e.target.value)} />
              </Field>
              <Field label="Gifts arrive by">
                <input className={inputClass} type="date" value={giftBy} onChange={(e) => setGiftBy(e.target.value)} />
              </Field>
            </div>
            {error && <Alert tone="error">{error}</Alert>}
            <Button type="submit" busy={busy} className="w-full">
              Create group
            </Button>
          </form>
        </Card>

        <div className="space-y-6 md:col-span-2">
          <Card>
            <CardTitle hint="Got a code from the organiser?">Join a group</CardTitle>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                if (code.trim()) navigate(`/join/${code.trim().toUpperCase()}`);
              }}
              className="flex gap-2"
            >
              <input className={`${inputClass} font-mono uppercase`} value={code} onChange={(e) => setCode(e.target.value)} placeholder="ABCD2345" maxLength={12} />
              <Button type="submit" variant="secondary">
                Next
              </Button>
            </form>
          </Card>

          {groups.length > 0 && (
            <Card>
              <CardTitle>Your groups</CardTitle>
              <ul className="space-y-2">
                {groups.map((g) => (
                  <li key={g.gid} className="flex items-center justify-between gap-2 rounded-xl bg-night/50 px-3 py-2">
                    <span className="truncate text-sm">{g.name}</span>
                    <span className="flex shrink-0 gap-2 text-xs">
                      {g.admin && (
                        <Link className="text-gold hover:underline" to={`/g/${g.gid}/admin`}>
                          Organise
                        </Link>
                      )}
                      <Link className="text-slate-300 hover:underline" to={`/g/${g.gid}/me`}>
                        My page
                      </Link>
                    </span>
                  </li>
                ))}
              </ul>
            </Card>
          )}
        </div>
      </div>

      <section className="grid gap-4 sm:grid-cols-3">
        {[
          ["🎯", "Always a valid draw", "Nobody draws themselves or someone they're not allowed to. If your rules make it impossible, you're told exactly why and which rule to drop."],
          ["🩹", "Dropouts, fixed minimally", "Someone leaves after the draw? The engine finds the provably smallest fix, usually one person's match. Nobody else is touched."],
          ["🔒", "Private by design", "Pairings are encrypted with AWS KMS. Only the app's server can read them: not the organiser, not the database, not even the AWS admin."],
        ].map(([icon, title, text]) => (
          <Card key={title} className="p-5">
            <div className="mb-2 text-2xl">{icon}</div>
            <h3 className="font-semibold text-white">{title}</h3>
            <p className="mt-1 text-sm text-slate-400">{text}</p>
          </Card>
        ))}
      </section>

      <p className="text-center text-sm text-slate-400">
        Curious how fast it is?{" "}
        <Link to="/lab" className="text-gold hover:underline">
          Open the Engine Lab
        </Link>{" "}
        and draw for 1,000 people.
      </p>
    </div>
  );
}
