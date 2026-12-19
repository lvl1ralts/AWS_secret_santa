import { useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { api, ApiError } from "../api";
import { GiftLogo } from "../components/art";
import { Alert, Button, Card, Field, inputClass } from "../components/ui";
import { rememberGroup, saveToken } from "../tokens";

interface Joined {
  groupId: string;
  memberId: string;
  memberToken: string;
  groupName: string;
}

export default function Join() {
  const { code: codeParam = "" } = useParams();
  const navigate = useNavigate();
  const [code, setCode] = useState(codeParam.toUpperCase());
  const [name, setName] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function join(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const res = await api<Joined>("POST", "/join", { inviteCode: code, name });
      saveToken(res.groupId, "member", res.memberToken);
      rememberGroup(res.groupId, res.groupName, false);
      navigate(`/g/${res.groupId}/me`, { state: { justJoined: true } });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Something went wrong.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="mx-auto max-w-md pt-8 sm:pt-6">
      <Card className="relative">
        <GiftLogo className="absolute -top-8 right-6 h-16 w-16 rotate-12 animate-wiggle" />
        <p className="text-sm font-bold uppercase tracking-widest text-santa">You're invited</p>
        <h1 className="mt-1 font-display text-3xl font-extrabold leading-tight">Hop into the Secret Santa</h1>
        <p className="mt-2 text-sm text-muted">No signup, no app. Just your name, and you'll get your own private link.</p>
        <form onSubmit={join} className="mt-6 space-y-4">
          <Field label="Invite code">
            <input
              className={`${inputClass} text-center font-mono text-xl uppercase tracking-[0.3em]`}
              required
              value={code}
              onChange={(e) => setCode(e.target.value.toUpperCase())}
              maxLength={12}
            />
          </Field>
          <Field label="Your name" hint="The name your friends know you by.">
            <input className={inputClass} required maxLength={40} value={name} onChange={(e) => setName(e.target.value)} placeholder="Priya" autoFocus />
          </Field>
          {error && <Alert tone="error">{error}</Alert>}
          <Button type="submit" busy={busy} className="w-full py-3 text-base">
            I'm in! 🎄
          </Button>
        </form>
      </Card>
    </div>
  );
}
