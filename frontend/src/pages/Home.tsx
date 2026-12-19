import { useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, ApiError } from "../api";
import { ChitBowl } from "../components/art";
import { Alert, Button, Card, CardTitle, Field, inputClass } from "../components/ui";
import { myGroups, rememberGroup, saveToken } from "../tokens";

interface Created {
  groupId: string;
  memberId: string;
  inviteCode: string;
  adminToken: string;
  memberToken: string;
}

const STEPS = [
  ["Make a group", "Name it, set a budget and a date. Takes 20 seconds."],
  ["Share one link", "Drop it in your WhatsApp group. Friends join with just their name, no signup."],
  ["Everyone opens their chit", "One tap draws names. Each person sees only who they're gifting."],
];

const BUDGET_PRESETS = ["250", "500", "1000", "2000"];

const PERKS = [
  ["Rules that actually work", "Couples, siblings, flatmates: block any pair. If your rules make a draw impossible, we tell you exactly why and how to fix it."],
  ["Dropouts? Sorted.", "Someone backs out after the draw? We change the fewest chits possible (usually just one) and nobody else is disturbed."],
  ["Shh, it's encrypted", "The chits are locked with AWS KMS. Not the organiser, not the database, not even the AWS admin can see who got whom."],
];

function christmasChip(): string {
  const now = new Date();
  const xmas = new Date(now.getFullYear(), 11, 25);
  const days = Math.ceil((xmas.getTime() - now.getTime()) / 86_400_000);
  if (days > 1) return `🎄 Christmas is ${days} days away`;
  if (days === 1) return "🎄 Christmas is tomorrow!";
  if (days === 0) return "🎄 Merry Christmas!";
  return "🎄 Plan next year's Secret Santa";
}

export default function Home() {
  const navigate = useNavigate();
  const formRef = useRef<HTMLDivElement>(null);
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
      const res = await api<Created>("POST", "/groups", { name, organizerName: organizer, budgetInr: Number(budget) || 0, giftBy });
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
    <div className="space-y-12">
      {/* hero */}
      <section className="grid items-center gap-8 md:grid-cols-[1.2fr_1fr]">
        <div>
          <span className="inline-block -rotate-2 rounded-full border-2 border-ink bg-mustard px-3 py-1 text-xs font-bold shadow-chunky-sm">
            {christmasChip()}
          </span>
          <h1 className="mt-5 font-display text-5xl font-extrabold leading-[1.02] tracking-tight text-ink sm:text-6xl">
            Secret Santa,
            <br />
            minus the <span className="relative inline-block text-santa">drama.</span>
          </h1>
          <p className="mt-5 max-w-lg text-lg text-muted">
            For friends scattered across cities. Make a group, share one link, and everyone gets their chit. Couples won't get each
            other, dropouts get handled, and <b className="text-ink">nobody, not even you, can peek.</b>
          </p>
          <div className="mt-6 flex flex-wrap gap-3">
            <Button className="px-6 py-3 text-base" onClick={() => formRef.current?.scrollIntoView({ behavior: "smooth" })}>
              Start a Secret Santa
            </Button>
            <Link
              to="/lab"
              className="inline-flex items-center rounded-2xl border-2 border-ink bg-white px-5 py-3 text-base font-bold shadow-chunky-sm transition hover:bg-cream active:translate-x-[2px] active:translate-y-[2px] active:shadow-none"
            >
              See the engine work
            </Link>
          </div>
        </div>
        <ChitBowl className="mx-auto w-full max-w-sm" />
      </section>

      {/* how it works */}
      <section className="grid gap-4 sm:grid-cols-3">
        {STEPS.map(([title, text], i) => (
          <div key={title} className="flex gap-3 rounded-3xl border-2 border-dashed border-ink/40 bg-white/60 p-4">
            <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full border-2 border-ink bg-santa font-display text-lg font-extrabold text-white">
              {i + 1}
            </span>
            <div>
              <h3 className="font-display text-lg font-bold">{title}</h3>
              <p className="mt-0.5 text-sm text-muted">{text}</p>
            </div>
          </div>
        ))}
      </section>

      {/* create + join */}
      <div ref={formRef} className="grid scroll-mt-6 gap-6 md:grid-cols-5">
        <Card className="md:col-span-3">
          <CardTitle hint="You're in the draw too. You'll get a link to invite friends and a private organiser page.">
            Start a Secret Santa
          </CardTitle>
          <form onSubmit={create} className="space-y-4">
            <Field label="What's the group called?">
              <input className={inputClass} required maxLength={60} value={name} onChange={(e) => setName(e.target.value)} placeholder="Hostel 4 gang, Xmas 2026" />
            </Field>
            <Field label="Your name">
              <input className={inputClass} required maxLength={40} value={organizer} onChange={(e) => setOrganizer(e.target.value)} placeholder="Aman" />
            </Field>
            <div className="grid grid-cols-2 gap-4">
              <Field label="Budget per gift (₹)">
                <input className={inputClass} type="number" min={0} max={1000000} value={budget} onChange={(e) => setBudget(e.target.value)} />
              </Field>
              <Field label="Gifts arrive by">
                <input className={inputClass} type="date" value={giftBy} onChange={(e) => setGiftBy(e.target.value)} />
              </Field>
            </div>
            <div className="-mt-2 flex flex-wrap gap-1.5">
              {BUDGET_PRESETS.map((p) => (
                <button
                  key={p}
                  type="button"
                  onClick={() => setBudget(p)}
                  className={`rounded-full border-2 px-2.5 py-0.5 text-xs font-bold transition ${
                    budget === p
                      ? "border-ink bg-mustard text-ink shadow-chunky-sm"
                      : "border-ink/25 bg-paper text-muted hover:border-ink hover:text-ink"
                  }`}
                >
                  ₹{Number(p).toLocaleString("en-IN")}
                </button>
              ))}
            </div>
            {error && <Alert tone="error">{error}</Alert>}
            <Button type="submit" busy={busy} className="w-full py-3 text-base">
              Create group 🎁
            </Button>
          </form>
        </Card>

        <div className="space-y-6 md:col-span-2">
          <Card className="bg-mustard/40">
            <CardTitle hint="Got a code from your friend? Pop it in.">Joining someone's group?</CardTitle>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                if (code.trim()) navigate(`/join/${code.trim().toUpperCase()}`);
              }}
              className="flex gap-2"
            >
              <input className={`${inputClass} font-mono uppercase tracking-widest`} value={code} onChange={(e) => setCode(e.target.value)} placeholder="ABCD2345" maxLength={12} />
              <Button type="submit" variant="green">
                Join
              </Button>
            </form>
          </Card>

          {groups.length > 0 && (
            <Card>
              <CardTitle>Your groups</CardTitle>
              <ul className="space-y-2">
                {groups.map((g) => (
                  <li key={g.gid} className="flex items-center justify-between gap-2 rounded-2xl border-2 border-ink/15 bg-paper px-3 py-2">
                    <span className="truncate text-sm font-bold">{g.name}</span>
                    <span className="flex shrink-0 gap-3 text-xs font-bold">
                      {g.admin && (
                        <Link className="text-santa hover:underline" to={`/g/${g.gid}/admin`}>
                          Organise
                        </Link>
                      )}
                      <Link className="text-pine hover:underline" to={`/g/${g.gid}/me`}>
                        My chit
                      </Link>
                    </span>
                  </li>
                ))}
              </ul>
            </Card>
          )}
        </div>
      </div>

      {/* why */}
      <section>
        <h2 className="mb-4 font-display text-3xl font-extrabold">Why this one?</h2>
        <div className="grid gap-4 sm:grid-cols-3">
          {PERKS.map(([title, text], i) => (
            <div key={title} className={`rounded-3xl border-2 border-ink p-5 shadow-chunky ${["bg-white", "bg-[#e3f4ea]", "bg-[#ffe0dc]"][i]}`}>
              <span className="mb-2 inline-flex h-10 w-10 items-center justify-center rounded-2xl border-2 border-ink bg-paper text-lg shadow-chunky-sm" aria-hidden="true">
                {["🧩", "⚡", "🔒"][i]}
              </span>
              <h3 className="font-display text-lg font-bold">{title}</h3>
              <p className="mt-1.5 text-sm text-ink/75">{text}</p>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
