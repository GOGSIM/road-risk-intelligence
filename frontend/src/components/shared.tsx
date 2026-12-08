import { useId, type ComponentProps, type ReactNode } from "react"
import { AlertCircle, CalendarDays, LoaderCircle, Search } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip"
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group"
import { Skeleton } from "@/components/ui/skeleton"
import { cn } from "@/lib/utils"

export type Tone = "neutral" | "success" | "warning" | "error"
export function StatusIndicator({ label, tone = "neutral", loading = false, className }: { label: string; tone?: Tone; loading?: boolean; className?: string }) {
  return <span className={cn("status-indicator", `status-${tone}`, className)}>{loading ? <LoaderCircle aria-hidden className="size-3 animate-spin" /> : <span aria-hidden className="status-dot" />}{label}</span>
}
export function StateLabel({ value, unavailable = false }: { value?: string | null; unavailable?: boolean }) {
  if (unavailable || !value) return <StatusIndicator label="Not checked" />
  const label = value === "READY" ? "Inputs ready" : value === "PREPARATION_REQUIRED" ? "Not prepared" : value === "MISSING" ? "Missing" : value === "HASH_MISMATCH" ? "Hash mismatch" : value === "SCHEMA_MISMATCH" ? "Schema mismatch" : value
  return <StatusIndicator label={label} tone={value === "READY" ? "success" : value === "PREPARATION_REQUIRED" || value === "MISSING" ? "warning" : "error"} />
}
export function IconButton({ label, children, ...props }: ComponentProps<typeof Button> & { label: string }) {
  return <Tooltip><TooltipTrigger asChild><Button type="button" variant="ghost" size="icon-sm" aria-label={label} {...props}>{children}</Button></TooltipTrigger><TooltipContent>{label}</TooltipContent></Tooltip>
}
export function SearchInput({ label, className, ...props }: ComponentProps<typeof Input> & { label: string }) {
  const id = useId()
  return <div className={cn("search-field", className)}><Search aria-hidden size={15} /><Input id={id} type="search" aria-label={label} {...props} /></div>
}
export function DateControl({ label, value, onValueChange, disabled = false }: { label: string; value: string; onValueChange?: (value: string) => void; disabled?: boolean }) {
  const id = useId()
  return <div className="form-field"><Label htmlFor={id}>{label}</Label><div className="date-field"><Input id={id} type="date" value={value} onChange={event => onValueChange?.(event.target.value)} disabled={disabled} /><CalendarDays aria-hidden size={15} /></div></div>
}
export function SegmentedControl<T extends string>({ label, value, options, onChange, disabled = false }: { label: string; value: T; options: readonly { value: T; label: string }[]; onChange: (value: T) => void; disabled?: boolean }) {
  return <ToggleGroup type="single" aria-label={label} value={value} disabled={disabled} onValueChange={next => { const selected = options.find(option => option.value === next); if (selected) onChange(selected.value) }}>
    {options.map(option => <ToggleGroupItem key={option.value} value={option.value} aria-label={option.label}>{option.label}</ToggleGroupItem>)}
  </ToggleGroup>
}
export function Panel({ title, children, className }: { title?: string; children: ReactNode; className?: string }) {
  return <section className={cn("panel", className)}>{title && <div className="panel-heading"><h2>{title}</h2></div>}{children}</section>
}
export function Toolbar({ children, className }: { children: ReactNode; className?: string }) { return <div className={cn("toolbar", className)}>{children}</div> }
export function EmptyState({ icon, title, children }: { icon?: ReactNode; title: string; children: ReactNode }) {
  return <div className="empty-state">{icon && <div className="empty-icon" aria-hidden>{icon}</div>}<h3>{title}</h3><div className="empty-description">{children}</div></div>
}
export function LoadingState() {
  return <div aria-busy="true" aria-label="Checking local readiness" className="loading-state"><p><LoaderCircle aria-hidden size={16} className="animate-spin" /> Checking local readiness…</p><Skeleton className="h-3 w-4/5" /><Skeleton className="h-3 w-3/5" /><Skeleton className="h-3 w-2/3" /></div>
}
export function ErrorState({ title, message, action, children }: { title: string; message: string; action?: ReactNode; children?: ReactNode }) {
  return <div role="alert" className="error-state"><AlertCircle aria-hidden size={22} /><div><h3>{title}</h3><p>{message}</p>{children}{action && <div className="state-actions">{action}</div>}</div></div>
}
