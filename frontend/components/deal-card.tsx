"use client";
import { useState } from "react";
import { Recommended, sendFeedback } from "@/lib/api";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { pc, usd } from "@/lib/utils";

type Reaction = "up" | "down";

export function DealCard({ deal, clientId, onChanged }: {
  deal: Recommended;
  clientId: string;
  onChanged: () => Promise<void>;
}) {
  const [comment, setComment] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const n = deal.numbers;

  async function submitFeedback(reaction: Reaction) {
    if (busy) return;
    setBusy(true);
    setError("");
    setSuccess("");
    let saved = false;
    try {
      const result = await sendFeedback(clientId, deal.deal_id, reaction, comment.trim());
      if (!result?.ok || !result.feedback?.id) throw new Error("The server did not confirm that feedback was saved.");
      saved = true;
      setComment("");
      setSuccess(reaction === "up" ? "Saved: client likes this property." : "Saved: client passed on this property.");
    } catch (e) {
      // Keep the comment in the input so the rep can retry without retyping it.
      setError(e instanceof Error ? e.message : "Please try again.");
      setBusy(false);
      return;
    }
    try {
      await onChanged();
    } catch {
      if (saved) setSuccess("Feedback was saved. The list could not refresh; reload the page to see the latest status.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card className="deal-panel p-5 md:p-6">
      <div className="flex flex-col sm:flex-row items-start justify-between gap-4">
        <div>
          <p className="eyebrow">#{deal.rank} · {deal.deal_id}{deal.liked ? " · client liked this" : ""}</p>
          <h3 className="text-xl font-semibold tracking-tight">{deal.address}, {deal.city}, {deal.state}</h3>
          <p className="text-sm text-mute">
            {deal.market} · {usd(deal.purchase_price)} · {deal.bedrooms} bd / {deal.baths} ba
            {deal.lot_acres != null ? ` · ${deal.lot_acres} ac` : " · lot size unknown"}{deal.turnkey ? " · turnkey" : ""}
          </p>
        </div>
        <div className="cash-panel sm:text-right">
          <p className="text-xs text-mute">Cash needed</p>
          <p className="text-2xl font-bold tabular-nums">{usd(n.cash_needed)}</p>
        </div>
      </div>

      <table className="scenario-table mt-5 w-full text-sm">
        <thead><tr className="text-left text-mute"><th className="font-normal"></th><th className="font-normal">Low</th><th className="font-normal">Mid</th><th className="font-normal">High</th></tr></thead>
        <tbody>
          <tr><td className="text-mute">Cash-on-cash</td>{(["low", "mid", "high"] as const).map(k => <td key={k} className="font-medium">{pc(n.coc[k])}</td>)}</tr>
          <tr><td className="text-mute">Yearly cash flow</td>{(["low", "mid", "high"] as const).map(k => <td key={k}>{usd(n.cash_flow[k])}</td>)}</tr>
        </tbody>
      </table>

      <div className="why-panel mt-5"><p className="eyebrow">Why it fits</p><p className="mt-1 text-sm leading-relaxed">{deal.explanation}</p></div>
      <div className="mt-3 flex flex-wrap gap-1.5">{deal.highlights.map(h => <Badge key={h}>{h}</Badge>)}</div>
      {deal.analyst_notes && <p className="mt-3 text-xs text-mute">Analyst: {deal.analyst_notes}</p>}

      <details className="mt-3 text-xs text-mute"><summary className="cursor-pointer">Score breakdown</summary><p className="mt-2">Focus {deal.score_breakdown.focus.toFixed(3)} + fit {deal.score_breakdown.fit.toFixed(3)} + signals {deal.score_breakdown.adjustment.toFixed(3)} = {deal.score.toFixed(3)}</p>{deal.signals.map(s => <p key={s}>{s}</p>)}</details>

      <div className="feedback-panel mt-5 space-y-3 border-t border-line pt-5">
        <label htmlFor={`comment-${deal.deal_id}`} className="block text-sm font-medium">Client comment (optional)</label>
        <Input
          id={`comment-${deal.deal_id}`}
          value={comment}
          onChange={e => { setComment(e.target.value); setSuccess(""); setError(""); }}
          placeholder="Add the client's reason or preference…"
          aria-label={`Comment on ${deal.deal_id}`}
          className="h-10 w-full rounded-md border border-line px-3 text-sm focus-visible:outline focus-visible:outline-2 focus-visible:outline-moss"
          disabled={busy}
          maxLength={2000}
        />
        <div className="flex flex-wrap items-center gap-2">
          <Button type="button" variant="outline" size="sm" disabled={busy} onClick={() => void submitFeedback("up")}>
            {busy ? "Saving…" : "👍 Thumbs up"}
          </Button>
          <Button type="button" variant="outline" size="sm" disabled={busy} onClick={() => void submitFeedback("down")}>
            {busy ? "Saving…" : "👎 Thumbs down"}
          </Button>
        </div>
        <p className="text-xs text-mute">Click either reaction to save it together with the comment. A like keeps the deal eligible; a decline moves it to Passed by the client.</p>
        {error && <p role="alert" className="text-sm text-clay">Feedback could not be saved: {error}</p>}
        {success && <p role="status" className="text-sm text-green-700">{success}</p>}
      </div>
    </Card>
  );
}
