import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog"
import { Button } from "@/components/ui/button"

export function SetupDialog() {
  return <Dialog><DialogTrigger asChild><Button variant="outline" size="sm">Setup instructions</Button></DialogTrigger><DialogContent className="about-dialog"><DialogHeader><DialogTitle>Prepare your local workspace</DialogTitle><DialogDescription>Run commands from the repository root in the verified Python environment.</DialogDescription></DialogHeader><div className="about-copy"><p>Start the local backend:</p><pre><code>.\.venv-backend\Scripts\python.exe -m backend</code></pre><p>If registered datasets or geographic metadata are missing, use the existing preparation workflow:</p><pre><code>.\.venv\Scripts\python.exe scripts/prepare_data.py --all</code></pre><p>Review source terms before acquisition. Preserve changed reference files and investigate hash mismatches; do not replace the expected fingerprint.</p><p>Return here and use Retry or Refresh readiness. This interface does not run setup commands, inference or training.</p></div></DialogContent></Dialog>
}
