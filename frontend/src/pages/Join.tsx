import { useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { api, ApiError } from "../api";
import { Alert, Button, Card, CardTitle, Field, inputClass } from "../components/ui";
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
    <div className="mx-auto max-w-md">
      <Card>
        <CardTitle hint="No signup. You'll get your own private link.">You're invited to a Secret Santa 🎁</CardTitle>
        <form onSubmit={join} className="space-y-4">
          <Field label="Invite code">
            <input className={`${inputClass} font-mono uppercase`} required value={code} onChange={(e) => setCode(e.target.value.toUpperCase())} maxLength={12} />
          </Field>
          <Field label="Your name" hint="Use the name your friends know you by.">
            <input className={inputClass} required maxLength={40} value={name} onChange={(e) => setName(e.target.value)} placeholder="Priya" autoFocus />
          </Field>
          {error && <Alert tone="error">{error}</Alert>}
          <Button type="submit" busy={busy} className="w-full">
            Join the group
          </Button>
        </form>
      </Card>
    </div>
  );
}
