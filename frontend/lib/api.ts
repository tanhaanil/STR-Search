// Browser talks to the API directly; compose publishes it on localhost:8000.
export const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type Numbers = {
  cash_needed: number; debt_service: number;
  cash_flow: Record<"low" | "mid" | "high", number>; coc: Record<"low" | "mid" | "high", number>;
};
export type DealBrief = {
  deal_id: string; address: string; city: string; state: string; market: string | null; purchase_price: number;
  bedrooms: number | null; baths: number; lot_acres: number | null; turnkey: boolean; highlights: string[];
  analyst_notes: string; numbers: Numbers;
};
export type Recommended = DealBrief & { rank: number; score: number; explanation: string; flags: string[]; liked: boolean; shortlist: boolean; signals: string[]; score_breakdown: {focus: number; fit: number; adjustment: number} };
export type Excluded = DealBrief & { broken_rules: { rule: string; detail: string }[] };
export type Rejected = DealBrief & { comment: string };
export type MarketSuggestion = { market: string; score: number; reason: string; top_deal_ids: string[] };
export type Recs = {
  client: { id: string; name: string; summary: string; notes: string; budget: number; budget_flexibility: string; main_focus: string;
    down_payment_pct: number; cohost_fee_pct: number; min_bedrooms: number; undecided_market: boolean; market_preferences: string[]; avoid_markets: string[] };
  rep_notes: string[]; recommended: Recommended[]; excluded: Excluded[]; rejected_by_client: Rejected[]; market_suggestions: MarketSuggestion[];
};
export type ClientRow = { id: string; name: string; summary: string; main_focus: string };

async function j<T>(url: string, init?: RequestInit): Promise<T> {
  const r = await fetch(API + url, { cache: "no-store", ...init });
  if (!r.ok) throw new Error(`${r.status} ${await r.text()}`);
  return r.json();
}
export const getClients = () => j<ClientRow[]>("/clients");
export const getRecs = (id: string) => j<Recs>(`/clients/${id}/recommendations`);
export type FeedbackResult = { ok: true; feedback: { id: number; client_id: string; deal_id: string; reaction: "up" | "down"; comment: string; created_at: string } };
export const sendFeedback = (client_id: string, deal_id: string, reaction: "up" | "down", comment: string) =>
  j<FeedbackResult>("/feedback", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ client_id, deal_id, reaction, comment }) });
