import { AlertCircle, CheckCircle2 } from "lucide-react";
import { api } from "@/lib/api";

export default function ExceptionsPanel({ exceptions, onResolved }) {
  async function handleResolve(id) {
    await api.resolveException(id, {
      resolution_note: "Reviewed and resolved by engineer",
      resolved_by: "Senior Civil Engineer",
    });
    if (onResolved) onResolved();
  }

  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
      <h3 className="mb-3 text-sm font-semibold text-white">
        Validation &amp; Exception Queue ({exceptions.filter((e) => !e.resolved).length} Open)
      </h3>

      {exceptions.length === 0 ? (
        <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-3 text-xs text-emerald-300">
          No validation exceptions detected. All extracted dimensions, units, revisions, and rates are consistent.
        </div>
      ) : (
        <div className="space-y-2">
          {exceptions.map((ex) => (
            <div
              key={ex.id}
              className={`flex flex-wrap items-center justify-between gap-3 rounded-lg border px-3 py-2.5 text-xs ${
                ex.resolved
                  ? "border-slate-800 bg-slate-950/40 opacity-60"
                  : ex.severity === "critical"
                  ? "border-rose-500/40 bg-rose-500/10"
                  : "border-amber-500/40 bg-amber-500/10"
              }`}
            >
              <div className="flex items-start gap-2">
                {ex.resolved ? (
                  <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" />
                ) : (
                  <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />
                )}
                <div>
                  <div className="font-semibold text-white">
                    [{ex.exception_type}] ({ex.severity})
                  </div>
                  <div className="text-slate-300">{ex.message}</div>
                </div>
              </div>

              {!ex.resolved && (
                <button
                  type="button"
                  onClick={() => handleResolve(ex.id)}
                  className="rounded-md bg-slate-800 px-2.5 py-1 text-[11px] font-semibold text-slate-200 hover:bg-slate-700"
                >
                  Mark Resolved
                </button>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
