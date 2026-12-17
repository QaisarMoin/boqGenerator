import { Activity, CheckCircle2, Clock, XCircle } from "lucide-react";

export default function JobStatusList({ jobs }) {
  if (!jobs || jobs.length === 0) return null;

  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
      <div className="mb-3 flex items-center gap-2 text-xs font-semibold tracking-wider text-slate-400 uppercase">
        <Activity className="h-4 w-4 text-amber-400" />
        Celery + Redis Processing Queue
      </div>
      <div className="space-y-2">
        {jobs.slice(0, 5).map((job) => (
          <div
            key={job.id}
            className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-slate-800 bg-slate-950/70 px-3 py-2 text-xs"
          >
            <div className="flex items-center gap-2">
              {job.status === "completed" && <CheckCircle2 className="h-4 w-4 text-emerald-400" />}
              {job.status === "failed" && <XCircle className="h-4 w-4 text-rose-400" />}
              {(job.status === "queued" || job.status === "running") && (
                <Clock className="h-4 w-4 animate-pulse text-amber-400" />
              )}
              <span className="font-semibold text-slate-200">
                Job #{job.id} (Drawing #{job.drawing_id})
              </span>
              <span className="rounded bg-slate-800 px-2 py-0.5 text-[11px] text-slate-300">
                {job.stage}
              </span>
            </div>

            <div className="flex items-center gap-3">
              {job.metrics_json?.elements_extracted !== undefined && (
                <span className="text-emerald-400">
                  {job.metrics_json.elements_extracted} elements • {job.metrics_json.llm_mode}
                </span>
              )}
              {job.error_message && (
                <span className="max-w-xs truncate text-rose-400" title={job.error_message}>
                  {job.error_message}
                </span>
              )}
              <div className="h-2 w-24 overflow-hidden rounded-full bg-slate-800">
                <div
                  className={`h-full transition-all ${
                    job.status === "failed" ? "bg-rose-500" : "bg-emerald-500"
                  }`}
                  style={{ width: `${job.progress_pct || 0}%` }}
                />
              </div>
              <span className="w-9 text-right text-slate-400">{job.progress_pct}%</span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
