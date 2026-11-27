"use client";
import { useCallback, useEffect, useState, useRef } from "react";
import { ClientRow, Recs, getClients, getRecs } from "@/lib/api";
import { DealCard } from "@/components/deal-card";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { usd, pc } from "@/lib/utils";

export default function Page() {
  const [clients, setClients] = useState<ClientRow[]>([]);
  const [id, setId] = useState<string>("");
  const [recs, setRecs] = useState<Recs | null>(null);
  const [err, setErr] = useState("");
  const [showAll, setShowAll] = useState(false);

  const request = useRef(0);
  const [query, setQuery] = useState("");
  useEffect(() => { let active = true; getClients().then(c => { if (active) { setClients(c); setId(c[0]?.id ?? ""); } }).catch(e => { if (active) setErr(String(e)); }); return () => { active = false; }; }, []);
  const load = useCallback(async () => {
    if (!id) return;
    const token = ++request.current;
    setErr("");
    try {
      const result = await getRecs(id);
      if (token === request.current) setRecs(result);
    } catch (e) {
      if (token === request.current) setErr(String(e));
      throw e;
    }
  }, [id]);
  useEffect(() => { setShowAll(false); setRecs(null); load().catch(() => undefined); return () => { request.current++; }; }, [load]);

  const short = recs?.recommended.filter(r => r.shortlist) ?? [];
  const rest = recs?.recommended.filter(r => !r.shortlist) ?? [];
  const likedDeals = recs?.recommended.filter(r => r.liked) ?? [];
  const c = recs?.client;

  return (
    <div className="workspace flex flex-col lg:flex-row min-h-screen">
      <aside className="client-sidebar w-full lg:w-72 shrink-0 p-5 lg:sticky lg:top-0 lg:h-screen lg:overflow-y-auto">
        <h1 className="brand mb-1 text-2xl font-bold tracking-tight"><span className="brand-mark" aria-hidden="true">↗</span> STR Search</h1>
        <p className="mb-8 text-xs text-mute">Acquisitions workspace</p>
        <Input aria-label="Search clients" placeholder="Search clients" value={query} onChange={e => setQuery(e.target.value)} className="mb-4 w-full rounded-lg border border-line p-2 text-sm" />
        <nav className="flex flex-col gap-1 max-h-80 lg:max-h-none overflow-auto" aria-label="Clients">
          {clients.filter(cl => `${cl.name} ${cl.id} ${cl.main_focus}`.toLowerCase().includes(query.toLowerCase())).map(cl => (
            <button key={cl.id} onClick={() => setId(cl.id)}
              className={"rounded-lg px-3 py-3 text-left text-sm focus-visible:outline focus-visible:outline-2 focus-visible:outline-moss " +
                (cl.id === id ? "bg-moss text-white" : "hover:bg-paper")}>
              <span className="block font-medium">{cl.name}</span>
              <span className={"block text-xs " + (cl.id === id ? "text-white/80" : "text-mute")}>{cl.id} · {cl.main_focus.replace("_", " ")}</span>
            </button>))}
        </nav>
      </aside>

      <main className="main-workspace min-w-0 flex-1 space-y-6 p-5 md:p-8 lg:p-10">
        {err && <p className="rounded-md bg-clay/10 p-3 text-sm text-clay">Could not reach the API: {err}</p>}
        {!recs && !err && <p className="text-sm text-mute">Loading…</p>}
        {recs && c && (<>
          <section className="profile-panel">
            <p className="eyebrow">Client overview · {c.id}</p>
            <h2 className="text-3xl font-bold tracking-tight">{c.name}</h2>
            <p className="mt-1 text-sm text-mute">{c.summary}</p>
            <div className="profile-facts mt-5 grid gap-3 text-sm sm:grid-cols-2">
              <p>Budget: {usd(c.budget)} ({c.budget_flexibility}{c.budget_flexibility === "flexible" ? ", up to " + usd(c.budget * 1.1) : ""})</p>
              <p>Down payment {pc(c.down_payment_pct)} · co-host fee {pc(c.cohost_fee_pct)}</p>
              <p>Wants: {c.market_preferences.length ? c.market_preferences.join(", ") : "no market chosen yet"}</p>
              <p>Avoids: {c.avoid_markets.length ? c.avoid_markets.join(", ") : "nothing"}</p>
            </div>
            {c.notes && <p className="mt-4 text-sm text-mute">Onboarding note: {c.notes}</p>}
            {recs.rep_notes.map(n => <p key={n} className="mt-2 rounded-md bg-clay/10 p-2 text-sm text-clay">{n}</p>)}
          </section>

          {recs.market_suggestions.length > 0 && (
            <section>
              <h2 className="mb-1 text-xl font-semibold">Suggested markets</h2>
              <p className="mb-3 text-sm text-mute">No market chosen yet. These three fit what they said they want.</p>
              <div className="grid gap-3 md:grid-cols-3">
                {recs.market_suggestions.map(m => (
                  <Card key={m.market} className="metric-panel p-5">
                    <p className="font-semibold">{m.market}</p>
                    <p className="mt-1 text-xs leading-relaxed text-mute">{m.reason}</p>
                    <p className="mt-2 text-xs">Best deals: {m.top_deal_ids.join(", ")}</p>
                  </Card>))}
              </div>
            </section>)}

          <div className="grid grid-cols-2 xl:grid-cols-4 gap-4">{[["Qualify",recs.recommended.length],["Client liked",likedDeals.length],["Client passed",recs.rejected_by_client.length],["Filtered out",recs.excluded.length]].map(([label,count]) => <Card key={label} className="metric-panel p-5"><p className="text-xs text-mute">{label}</p><p className="text-3xl font-bold tabular-nums">{count}</p></Card>)}</div>
          <section className="space-y-5">
            <h2 className="text-xl font-semibold">Best fits ({short.length} of {recs.recommended.length} that qualify)</h2>
            {short.length === 0 && <p className="text-sm text-mute">No deal passes this client's rules right now.</p>}
            {short.map(d => <DealCard key={`${c.id}-${d.deal_id}`} deal={d} clientId={c.id} onChanged={load} />)}
            {rest.length > 0 && (<>
              <Button variant="outline" onClick={() => setShowAll(!showAll)}>{showAll ? "Hide" : "Show"} {rest.length} more that also qualify</Button>
              {showAll && rest.map(d => <DealCard key={`${c.id}-${d.deal_id}`} deal={d} clientId={c.id} onChanged={load} />)}
            </>)}
          </section>

          {likedDeals.length > 0 && (
            <section className="profile-panel">
              <h2 className="mb-2 text-lg font-semibold">Liked by the client ({likedDeals.length})</h2>
              <p className="mb-3 text-sm text-mute">These properties remain eligible and in the ranked recommendations. A thumbs-up is a positive preference, not a rejection.</p>
              <ul className="space-y-2 text-sm">
                {likedDeals.map(d => <li key={d.deal_id} className="flex flex-wrap items-center justify-between gap-2 rounded-md border border-line bg-white p-3"><span><span className="font-semibold">{d.deal_id}</span> · {d.address}, {d.market}</span><Badge>👍 Liked</Badge></li>)}
              </ul>
            </section>) }

          {recs.rejected_by_client.length > 0 && (
            <section className="profile-panel">
              <h2 className="mb-2 text-lg font-semibold">Passed by the client ({recs.rejected_by_client.length})</h2>
              <ul className="space-y-1 text-sm">
                {recs.rejected_by_client.map(r => <li key={r.deal_id}><span className="font-medium">{r.deal_id}</span> {r.address}, {r.market}: {r.comment || "thumbs down, no comment"}</li>)}
              </ul>
            </section>)}

          <section className="profile-panel">
            <details>
              <summary className="cursor-pointer text-lg font-semibold">Filtered out ({recs.excluded.length}) and why</summary>
              <ul className="mt-3 space-y-2 text-sm">
                {recs.excluded.map(e => (
                  <li key={e.deal_id} className="rounded-md border border-line bg-white p-3">
                    <span className="font-medium">{e.deal_id}</span> · {e.address}, {e.city} · {e.market} · {usd(e.purchase_price)}
                    <ul className="mt-1 text-mute">{e.broken_rules.map(b => <li key={b.rule}>{b.detail}</li>)}</ul>
                  </li>))}
              </ul>
            </details>
          </section>
        </>)}
      </main>
    </div>
  );
}
