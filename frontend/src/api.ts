const BASE = (import.meta.env.VITE_API_URL ?? "").replace(/\/$/, "");

export class ApiError extends Error {
  status: number;
  code: string;
  data: Record<string, unknown> | null;

  constructor(status: number, code: string, message: string, data: Record<string, unknown> | null) {
    super(message);
    this.status = status;
    this.code = code;
    this.data = data;
  }
}

export async function api<T>(method: string, path: string, body?: unknown, token?: string | null): Promise<T> {
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  if (token) headers.Authorization = `Bearer ${token}`;
  let res: Response;
  try {
    res = await fetch(BASE + path, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError(0, "NETWORK", "Can't reach the server. Check your internet and try again.", null);
  }
  const text = await res.text();
  const data = text ? JSON.parse(text) : null;
  if (!res.ok) {
    throw new ApiError(res.status, data?.error ?? "ERROR", data?.message ?? "Something went wrong.", data);
  }
  return data as T;
}

// ---- response types ----

export interface Member {
  id: string;
  name: string;
  isOrganizer: boolean;
}

export interface Rule {
  a: string;
  b: string;
  aName: string;
  bName: string;
}

export interface Group {
  groupId: string;
  name: string;
  budgetInr: number;
  giftBy: string;
  status: "OPEN" | "DRAWN";
  role: "ADMIN" | "MEMBER";
  me: string;
  memberCount: number;
  members: Member[];
  inviteCode?: string;
  rules?: Rule[];
  draw?: {
    drawnAt: number;
    method?: string;
    n?: number;
    elapsedMs?: number;
    repairs?: number;
    lastRepairChanged?: number | null;
  };
}

export interface Explanation {
  possible: boolean;
  message: string;
  elapsedMs?: number;
  people?: { id: string; name: string }[];
  canOnlyBuyFor?: { id: string; name: string }[];
  suggestions?: { a: string; b: string; text: string }[];
}

export interface Wishlist {
  items: string[];
  notes: string;
}

export interface MePage {
  group: {
    groupId: string;
    name: string;
    budgetInr: number;
    giftBy: string;
    status: "OPEN" | "DRAWN";
    memberCount: number;
    organizerName: string;
  };
  me: { id: string; name: string; isOrganizer: boolean; wishlist: Wishlist };
  assignment: { name: string; wishlist: Wishlist; changedAt: number | null } | null;
}

export interface LabResult {
  runs: number;
  groupSize: number;
  ruleDensity: number;
  couples: boolean;
  possible: number;
  impossible: number;
  allValid: boolean;
  methods: Record<string, number>;
  drawMs: { p50: number; p95: number; max: number };
  repairs: number;
  repairSizes: Record<string, number>;
  repairMs: { p50: number; max: number };
  impossibleExample: { message: string; people: number; options: number; suggestions: string[][] } | null;
  totalMs: number;
}
