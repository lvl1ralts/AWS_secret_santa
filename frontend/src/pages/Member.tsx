import { useCallback, useEffect, useState } from "react";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";
import { api, ApiError, type MePage, type Wishlist } from "../api";
import { ChitBowl, ConfettiBurst, FoldedChit } from "../components/art";
import { Alert, Badge, Button, Card, CardTitle, CopyField, formatDate, formatInr, inputClass, Spinner, Toast } from "../components/ui";
import { forgetToken, getToken, personalLink, rememberGroup, takeTokenFromHash } from "../tokens";

const MAX_ITEMS = 10;

export default function Member() {
  const { gid = "" } = useParams();
  const navigate = useNavigate();
  const location = useLocation();
  const [token] = useState(() => takeTokenFromHash(gid, "member"));
  const [page, setPage] = useState<MePage | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [items, setItems] = useState<string[]>([""]);
  const [notes, setNotes] = useState("");
  const [saving, setSaving] = useState(false);
  const [toast, setToast] = useState<string | null>(null);
  const [opened, setOpened] = useState(() => localStorage.getItem(`santa:${gid}:opened`) === "1");
  const [justOpened, setJustOpened] = useState(false);
  const clearToast = useCallback(() => setToast(null), []);
  const justJoined = Boolean((location.state as { justJoined?: boolean } | null)?.justJoined);

  const load = useCallback(
    async (fillWishlist = false) => {
      if (!token) return;
      try {
        const p = await api<MePage>("GET", "/me", undefined, token);
        setPage(p);
        rememberGroup(gid, p.group.name, Boolean(getToken(gid, "admin")));
        if (fillWishlist) {
          setItems(p.me.wishlist.items.length ? p.me.wishlist.items : [""]);
          setNotes(p.me.wishlist.notes);
        }
      } catch (err) {
        setError(err instanceof ApiError ? err.message : "Couldn't load your page.");
      }
    },
    [gid, token],
  );

  useEffect(() => {
    load(true);
  }, [load]);

  useEffect(() => {
    if (page?.assignment) return;
    const t = setInterval(() => load(false), 10000); // wait for the draw
    return () => clearInterval(t);
  }, [load, page?.assignment]);

  if (!token) {
    return <Alert tone="error">This page needs your personal link. Ask the organiser for the invite link and join again.</Alert>;
  }
  if (!page) return error ? <Alert tone="error">{error}</Alert> : <Spinner label="Finding your chit…" />;

  async function save() {
    setSaving(true);
    setError(null);
    try {
      const res = await api<{ wishlist: Wishlist }>("PUT", "/me/wishlist", { items, notes }, token);
      setItems(res.wishlist.items.length ? res.wishlist.items : [""]);
      setToast("Wishlist saved ✓ Only your Secret Santa will see it.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Couldn't save.");
    } finally {
      setSaving(false);
    }
  }

  async function leave() {
    if (!confirm("Leave this Secret Santa? If chits were already drawn, the draw will be fixed without you.")) return;
    try {
      await api("POST", "/me/leave", undefined, token);
      forgetToken(gid, "member");
      navigate("/");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Couldn't leave.");
    }
  }

  function openChit() {
    localStorage.setItem(`santa:${gid}:opened`, "1");
    setJustOpened(true);
    setOpened(true);
  }

  const { group, me, assignment } = page;

  return (
    <div className="space-y-6">
      <div>
        <p className="font-bold text-santa">Hi {me.name} 👋</p>
        <h1 className="font-display text-4xl font-extrabold leading-tight">{group.name}</h1>
        <p className="mt-1 text-sm font-medium text-muted">
          by {group.organizerName} · {formatInr(group.budgetInr)} per gift{group.giftBy && ` · arrives by ${formatDate(group.giftBy)}`} ·{" "}
          {group.memberCount} people
        </p>
      </div>

      {justJoined && !assignment && <Alert tone="ok">You're in! 🎉 Save your personal link (below) and add a wishlist.</Alert>}
      {error && <Alert tone="error">{error}</Alert>}

      {assignment ? (
        opened ? (
          <section className="paper-lines relative animate-pop overflow-hidden rounded-3xl border-2 border-ink p-6 shadow-chunky-lg sm:p-8">
            {justOpened && <ConfettiBurst />}
            <div className="absolute right-4 top-4 rotate-6 sm:right-5 sm:top-5">
              <Badge tone="red">Shh! 🤫</Badge>
            </div>
            {assignment.changedAt && (
              <div className="mb-4 max-w-md pr-16 sm:pr-0">
                <Alert tone="info">Someone left the group, so your chit was updated. Everyone else's stayed the same.</Alert>
              </div>
            )}
            <p className="pr-20 text-sm font-bold uppercase tracking-[0.2em] text-muted">Your chit says you're gifting</p>
            <p className="mt-2 break-words font-display text-5xl font-extrabold leading-none text-santa sm:text-7xl">{assignment.name}</p>
            <p className="mt-3 text-sm font-medium">
              {formatInr(group.budgetInr)} budget{group.giftBy && ` · make sure it reaches them by ${formatDate(group.giftBy)}`}
            </p>
            <div className="mt-6 rounded-2xl border-2 border-ink bg-white p-4">
              <p className="mb-2 font-display font-bold">{assignment.name}'s wishlist</p>
              {assignment.wishlist.items.length === 0 && !assignment.wishlist.notes ? (
                <p className="text-sm text-muted">Nothing here yet. Check back later, or trust your gut!</p>
              ) : (
                <>
                  <ul className="space-y-1.5">
                    {assignment.wishlist.items.map((item, i) => (
                      <li key={`${i}-${item}`} className="flex gap-2">
                        <span className="text-pine">✓</span>
                        {item}
                      </li>
                    ))}
                  </ul>
                  {assignment.wishlist.notes && <p className="mt-3 text-sm text-muted">📝 {assignment.wishlist.notes}</p>}
                </>
              )}
            </div>
          </section>
        ) : (
          <button
            type="button"
            onClick={openChit}
            className="group relative flex w-full flex-col items-center gap-2 rounded-3xl border-2 border-ink bg-mustard/40 p-8 shadow-chunky transition hover:-translate-y-0.5 active:translate-x-[2px] active:translate-y-[2px] active:shadow-none"
          >
            {assignment.changedAt && (
              <span className="absolute right-4 top-4 rotate-6">
                <Badge tone="red">Updated!</Badge>
              </span>
            )}
            <FoldedChit className="h-32 w-auto transition group-hover:-rotate-3 group-hover:scale-105" />
            <span className="font-display text-2xl font-extrabold">
              {assignment.changedAt ? "You got a new chit!" : "Your chit is here!"}
            </span>
            <span className="rounded-full border-2 border-ink bg-santa px-4 py-1.5 text-sm font-bold text-white shadow-chunky-sm">
              Tap to open
            </span>
            <span className="text-xs text-muted">Make sure nobody's looking over your shoulder 👀</span>
          </button>
        )
      ) : (
        <Card className="flex flex-col items-center gap-2 text-center sm:flex-row sm:text-left">
          <ChitBowl className="h-32 w-auto shrink-0" />
          <div>
            <h2 className="font-display text-2xl font-extrabold">The chits are still in the bowl</h2>
            <p className="mt-1 text-sm text-muted">
              When {group.organizerName} draws them, yours will show up right here (this page checks by itself). Meanwhile, tell your
              Santa what you'd love 👇
            </p>
          </div>
        </Card>
      )}

      <Card>
        <CardTitle hint="Only the person who draws you can see this. Not even the organiser.">Your wishlist</CardTitle>
        <div className="space-y-2">
          {items.map((item, i) => (
            <div key={i} className="flex gap-2">
              <input
                className={inputClass}
                maxLength={120}
                value={item}
                placeholder={["Woollen socks 🧦", "A book by Ruskin Bond", "Dark chocolate", "Anything for my plants"][i] ?? "Another idea"}
                onChange={(e) => setItems(items.map((x, j) => (j === i ? e.target.value : x)))}
              />
              {items.length > 1 && (
                <Button variant="ghost" onClick={() => setItems(items.filter((_, j) => j !== i))} title="Remove">
                  ✕
                </Button>
              )}
            </div>
          ))}
          {items.length < MAX_ITEMS && (
            <Button variant="ghost" className="px-0 text-pine hover:text-pine-dark" onClick={() => setItems([...items, ""])}>
              + Add another idea
            </Button>
          )}
          <textarea
            className={`${inputClass} mt-1`}
            rows={2}
            maxLength={400}
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder="Sizes, favourite colours, things you don't want, your city for delivery…"
          />
          <Button variant="green" onClick={save} busy={saving}>
            Save wishlist
          </Button>
        </div>
      </Card>

      <Card className="border-dashed shadow-none">
        <CardTitle hint="This link is how you get back here, from any phone or laptop. Don't share it.">Your personal link</CardTitle>
        <CopyField label="Save or bookmark this" value={personalLink(gid, "member", token)} />
        {me.isOrganizer && getToken(gid, "admin") && (
          <p className="mt-3 text-sm font-bold">
            <Link to={`/g/${gid}/admin`} className="text-santa hover:underline">
              ← Back to organising
            </Link>
          </p>
        )}
        {!me.isOrganizer && (
          <button className="mt-4 text-xs font-medium text-muted underline-offset-2 hover:text-santa hover:underline" onClick={leave}>
            I can't make it. Leave this group
          </button>
        )}
      </Card>

      <Toast message={toast} onDone={clearToast} />
    </div>
  );
}
