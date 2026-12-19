// Personal links carry the secret token in the URL hash (#t=...). Browsers never send the
// hash to servers, so tokens don't end up in access logs. We move it into localStorage and
// clean the address bar straight away.

export type Role = "admin" | "member";

const key = (gid: string, role: Role) => `santa:${gid}:${role}`;

export function saveToken(gid: string, role: Role, token: string): void {
  localStorage.setItem(key(gid, role), token);
}

export function getToken(gid: string, role: Role): string | null {
  return localStorage.getItem(key(gid, role));
}

export function forgetToken(gid: string, role: Role): void {
  localStorage.removeItem(key(gid, role));
}

export function takeTokenFromHash(gid: string, role: Role): string | null {
  const match = window.location.hash.match(/[#&]t=([A-Za-z0-9_-]+)/);
  if (match) {
    saveToken(gid, role, match[1]);
    history.replaceState(null, "", window.location.pathname + window.location.search);
    return match[1];
  }
  return getToken(gid, role);
}

export function personalLink(gid: string, role: Role, token: string): string {
  const page = role === "admin" ? "admin" : "me";
  return `${window.location.origin}/g/${gid}/${page}#t=${token}`;
}

export function inviteLink(code: string): string {
  return `${window.location.origin}/join/${code}`;
}

interface SavedGroup {
  gid: string;
  name: string;
  admin: boolean;
}

export function rememberGroup(gid: string, name: string, admin: boolean): void {
  const groups = myGroups().filter((g) => g.gid !== gid);
  const existing = myGroups().find((g) => g.gid === gid);
  groups.unshift({ gid, name, admin: admin || Boolean(existing?.admin) });
  localStorage.setItem("santa:groups", JSON.stringify(groups.slice(0, 10)));
}

export function myGroups(): SavedGroup[] {
  try {
    return JSON.parse(localStorage.getItem("santa:groups") ?? "[]");
  } catch {
    return [];
  }
}
