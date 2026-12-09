import type { ReactNode } from "react"
import { Button } from "@/components/ui/button"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { ErrorState } from "@/components/shared"
import type { Resource } from "./resources"
import { integer, metric, percent, type Row } from "./data"

export function Choose({ label, value, options, onChange }: { label: string; value: string; options: readonly { value: string; label: string }[]; onChange: (value: string) => void }) {
  return <div className="lab-select"><span>{label}</span><Select value={value} onValueChange={onChange}><SelectTrigger aria-label={label}><SelectValue /></SelectTrigger><SelectContent>{options.map(option => <SelectItem key={option.value} value={option.value}>{option.label}</SelectItem>)}</SelectContent></Select></div>
}
export function Load<T>({ resource, name, children }: { resource: Resource<T>; name: string; children: (value: T) => ReactNode }) {
  if (resource.error) return <ErrorState title={`${name} unavailable`} message={resource.error.message} action={<Button size="xs" variant="outline" onClick={resource.retry}>Retry {name.toLowerCase()}</Button>}><p>{resource.error.nextAction}</p></ErrorState>
  if (!resource.value) return <div className="lab-loading" role="status" aria-busy={resource.loading}>{resource.loading ? `Loading ${name.toLowerCase()}…` : `${name} not loaded.`}</div>
  return <>{children(resource.value)}</>
}
export function Source({ source, fingerprint, note }: { source?: string; fingerprint?: string; note?: string }) {
  return <details className="lab-source"><summary>Source &amp; interpretation</summary>{source && <p>{source}</p>}{fingerprint && <p className="fingerprint">SHA-256 {fingerprint}</p>}{note && <p>{note}</p>}</details>
}
export type Column = { key: string; label: string; format?: "metric" | "percent" | "integer" }
export function ReportTable({ label, rows, columns }: { label: string; rows: Row[]; columns: Column[] }) {
  return <div className="lab-table-scroll" tabIndex={0} role="region" aria-label={`${label} table scroll`}><table className="lab-table" aria-label={label}><thead><tr>{columns.map(column => <th key={column.key} scope="col">{column.label}</th>)}</tr></thead><tbody>{rows.map((row, i) => <tr key={i}>{columns.map(column => {
    const raw = row[column.key]; const n = typeof raw === "number" ? raw : null
    const value = raw === null || raw === undefined || raw === "" ? "N/A" : column.format === "metric" ? metric(n) : column.format === "percent" ? percent(n) : column.format === "integer" ? integer(n) : String(raw)
    return <td key={column.key} data-value={raw === null || raw === undefined ? "" : String(raw)} title={raw === null || raw === undefined ? undefined : String(raw)}>{value}</td>
  })}</tr>)}</tbody></table>{!rows.length && <p className="lab-empty">No verified rows for this selection. Missing periods or segments are not synthesized.</p>}</div>
}
