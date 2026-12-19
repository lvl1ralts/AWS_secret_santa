import { useCallback, useEffect, useState } from "react";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";
import { api, ApiError, type MePage, type Wishlist } from "../api";
import { Alert, Button, Card, CardTitle, CopyField, formatDate, formatInr, inputClass, Spinner, Toast } from "../components/ui";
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
  if (!page) return error ? <Alert tone="error">{error}</Alert> : <Spinner />;

  async function save() {
    setSaving(true);
    setError(null);
    try {
      const res = await api<{ wishlist: Wishlist }>("PUT", "/me/wishlist", { items, notes }, token);
      setItems(res.wishlist.items.length ? res.wishlist.items : [""]);
      setToast("Wishlist saved. Only your Secret Santa will see it.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Couldn't save.");
    } finally {
      setSaving(false);
    }
  }

  async function leave() {
    if (!confirm("Leave this Secret Santa? If names were already drawn, the draw will be repaired without you.")) return;
    try {
      await api("POST", "/me/leave", undefined, token);
      forgetToken(gid, "member");
      navigate("/");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Couldn't leave.");
    }
  }

  const { group, me, assignment } = page;

  return (
    <div className="space-y-6">
      <div>
        <p className="text-sm text-slate-400">Hi {me.name} 👋</p>
        <h1 className="text-3xl font-bold text-white">{group.name}</h1>
        <p className="mt-1 text-sm text-slate-400">
          Organised by {group.organizerName} · budget {formatInr(group.budgetInr)}
          {group.giftBy && ` · gifts by ${formatDate(group.giftBy)}`} · {group.memberCount} people
        </p>
      </div>

      {justJoined && !assignment && <Alert tone="ok">You're in! Save your personal link below and add a wishlist.</Alert>}
      {error && <Alert tone="error">{error}</Alert>}

      {assignment ? (
        <Card className="relative overflow-hidden border-gold/40 bg-gradient-to-br from-panel to-[#2a1d12]">
          {assignment.changedAt && (
            <div className="mb-4">
              <Alert tone="info">Heads up: someone left the group, so your match was updated. Everything else stayed the same.</Alert>
            </div>
          )}
          <p className="text-sm uppercase tracking-[0.2em] text-gold">You're buying for</p>
          <p className="mt-2 text-5xl font-bold text-white">{assignment.name}</p>
          <p className="mt-2 text-sm text-slate-300">
            Budget {formatInr(group.budgetInr)}
            {group.giftBy && ` · make sure it arrives by ${formatDate(group.giftBy)}`}. Keep it a secret 🤫
          </p>
          <div className="mt-6 rounded-xl bg-night/50 p-4">
            <p className="mb-2 text-sm font-medium text-slate-300">{assignment.name}'s wishlist</p>
            {assignment.wishlist.items.length === 0 && !assignment.wishlist.notes ? (
              <p className="text-sm text-slate-500">No wishlist yet. Check back later, or go with your gut!</p>
            ) : (
              <>
                <ul className="list-inside list-disc space-y-1 text-slate-100">
                  {assignment.wishlist.items.map((item) => (
                    <li key={item}>{item}</li>
                  ))}
                </ul>
                {assignment.wishlist.notes && <p className="mt-3 text-sm text-slate-400">Notes: {assignment.wishlist.notes}</p>}
              </>
            )}
          </div>
        </Card>
      ) : (
        <Card>
          <CardTitle>Names haven't been drawn yet ⏳</CardTitle>
          <p className="text-sm text-slate-400">
            When {group.organizerName} draws names, your match will appear here automatically. Meanwhile, write a wishlist so your
            Santa knows what you'd love.
          </p>
        </Card>
      )}

      <Card>
        <CardTitle hint="Only the person who draws you will see this.">Your wishlist</CardTitle>
        <div className="space-y-2">
          {items.map((item, i) => (
            <div key={i} className="flex gap-2">
              <input
                className={inputClass}
                maxLength={120}
                value={item}
                placeholder={i === 0 ? "e.g. woollen socks, a good book, dark chocolate" : "Another idea"}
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
            <Button variant="ghost" className="px-0" onClick={() => setItems([...items, ""])}>
              + Add another idea
            </Button>
          )}
          <textarea
            className={`${inputClass} mt-2`}
            rows={2}
            maxLength={400}
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder="Sizes, colours, things you don't want, your city for delivery…"
          />
          <Button onClick={save} busy={saving}>
            Save wishlist
          </Button>
        </div>
      </Card>

      <Card>
        <CardTitle hint="This link is your login. Save it to get back to this page from any device.">Your personal link</CardTitle>
        <CopyField label="Bookmark or save this (don't share it)" value={personalLink(gid, "member", token)} />
        {me.isOrganizer && getToken(gid, "admin") && (
          <p className="mt-3 text-sm">
            <Link to={`/g/${gid}/admin`} className="text-gold hover:underline">
              ← Back to the organiser page
            </Link>
          </p>
        )}
        {!me.isOrganizer && (
          <button className="mt-4 text-xs text-slate-500 hover:text-berry" onClick={leave}>
            Leave this group
          </button>
        )}
      </Card>

      <Toast message={toast} onDone={clearToast} />
    </div>
  );
}
