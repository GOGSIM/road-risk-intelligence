import { memo, useEffect, useMemo, useRef, useState } from "react"
import { SearchInput, EmptyState } from "@/components/shared"
import { Button } from "@/components/ui/button"
import { formatCount, formatProbability } from "@/lib/format"
import type { Geography, Prediction } from "./contracts"

const RankingItem = memo(function RankingItem({ id, rank, name, score, kind, selected, tabIndex, onSelect }: { id: string; rank: number; name: string; score: number | null | undefined; kind: "probability" | "count"; selected: boolean; tabIndex: number; onSelect: (id: string) => void }) {
  return <button data-intersection={id} className="ranking-row" tabIndex={tabIndex} aria-pressed={selected} aria-label={`Rank ${rank}, intersection ${id}, ${name}`} onClick={() => onSelect(id)}><span className="rank-number">{rank}</span><span className="ranking-name"><strong>{id}</strong><small>{name}</small></span><strong className="ranking-score">{kind === "count" ? formatCount(score) : formatProbability(score)}</strong></button>
})

export function RankingPanel({ applied, geography, selected, onSelect, all, setAll }: { applied: Prediction | null; geography: Geography | null; selected: string | null; onSelect: (id: string) => void; all: boolean; setAll: (all: boolean) => void }) {
  const [search, setSearch] = useState("")
  const list = useRef<HTMLDivElement>(null)
  const names = useMemo(() => new Map(geography?.features.map(feature => [feature.properties.intersection_id, feature.properties])), [geography])
  const rows = (applied?.ranking ?? []).filter(row => {
    const name = names.get(row.intersection_id)
    const text = `${row.intersection_id} ${name?.display_name ?? ""} ${name?.primary_road ?? ""} ${name?.secondary_road ?? ""}`.toLowerCase()
    return (all || row.selected_top_k || row.intersection_id === selected) && text.includes(search.toLowerCase().trim())
  })
  const tabStop = rows.some(row => row.intersection_id === selected) ? selected : rows[0]?.intersection_id
  useEffect(() => {
    if (selected) {
      setSearch("")
      list.current?.querySelector(`[data-intersection="${selected}"]`)?.scrollIntoView({ block: "nearest" })
    }
  }, [selected])
  return <aside className="ranking-sidebar explorer-ranking" aria-label="Priority intersections"><div className="ranking-heading"><h2>Priority intersections</h2><span>{applied ? `${applied.top_k} selected · ${applied.cohort_size} intersections` : "No applied ranking"}</span></div>
    <SearchInput label="Search intersection ID or road" placeholder="Search ID or street name…" value={search} onChange={event => setSearch(event.target.value)} disabled={!applied} />
    <div className="ranking-view"><Button size="xs" variant={!all ? "secondary" : "ghost"} aria-pressed={!all} onClick={() => setAll(false)}>TOP-K</Button><Button size="xs" variant={all ? "secondary" : "ghost"} aria-pressed={all} onClick={() => setAll(true)}>All intersections</Button><span>{rows.length} shown</span></div>
    <div className="ranking-column-head" aria-hidden><span>#</span><span>Intersection</span><span>{applied?.score_kind === "count" ? "Count" : "Risk"}</span></div>
    <div ref={list} className="ranking-scroll" role="group" aria-label="Daily intersection ranking" aria-describedby="ranking-key-help" onKeyDown={event => {
      if (!(event.target instanceof HTMLButtonElement)) return
      const buttons = Array.from(list.current?.querySelectorAll<HTMLButtonElement>(".ranking-row") ?? [])
      const index = buttons.indexOf(event.target)
      const next = event.key === "ArrowDown" ? Math.min(index+1,buttons.length-1) : event.key === "ArrowUp" ? Math.max(index-1,0) : event.key === "Home" ? 0 : event.key === "End" ? buttons.length-1 : null
      if (next !== null) { event.preventDefault(); buttons[next]?.focus() }
    }}>{rows.map(row => <RankingItem key={row.intersection_id} id={row.intersection_id} rank={row.daily_rank} name={names.get(row.intersection_id)?.display_name ?? "Name unavailable"} score={applied?.score_kind === "count" ? row.historical_count : row.calibrated_probability} kind={applied?.score_kind ?? "probability"} selected={row.intersection_id === selected} tabIndex={row.intersection_id === tabStop ? 0 : -1} onSelect={onSelect} />)}
      {!rows.length && <EmptyState title={applied ? "No matching intersections" : "No prediction applied"}>{applied ? "Adjust the search or show all intersections. Official ranks are unchanged." : "Choose an available historical date and run a prediction."}</EmptyState>}
    </div><p id="ranking-key-help" className="sr-only">Use Up and Down arrows, Home or End to navigate; Enter selects an intersection.</p><div className="sidebar-footnote">{selected && !applied?.ranking.find(row => row.intersection_id === selected)?.selected_top_k ? "Selected intersection is outside TOP-K. " : ""}Ranked by {applied?.score_kind === "count" ? "historical collisions" : "calibrated probability"}; IDs break ties.</div>
  </aside>
}
