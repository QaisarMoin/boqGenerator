import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { Calculator, Eye, FileSpreadsheet, RefreshCw, ShieldCheck } from "lucide-react";
import DrawingUploader from "@/components/DrawingUploader";
import ExceptionsPanel from "@/components/ExceptionsPanel";
import JobStatusList from "@/components/JobStatusList";
import { api, formatINR } from "@/lib/api";

export default function ProjectWorkspacePage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const projectId = Number(id);

  const [project, setProject] = useState(null);
  const [jobs, setJobs] = useState([]);
  const [exceptions, setExceptions] = useState([]);
  const [auditLogs, setAuditLogs] = useState([]);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState("");

  const loadAll = useCallback(async () => {
    try {
      const [pData, jData, exData, logData] = await Promise.all([
        api.getProject(projectId),
        api.listJobs(projectId),
        api.listExceptions(projectId),
        api.listAuditLogs(projectId),
      ]);
      setProject(pData);
      setJobs(jData);
      setExceptions(exData);
      setAuditLogs(logData);
    } catch (err) {
      setError(err.message);
    }
  }, [projectId]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  useEffect(() => {
    const active = jobs.some((j) => j.status === "queued" || j.status === "running");
    if (!active) return;
    const timer = setInterval(loadAll, 2000);
    return () => clearInterval(timer);
  }, [jobs, loadAll]);

  async function handleGenerateBoq() {
    setGenerating(true);
    setError("");
    try {
      const res = await api.generateBoq(projectId, `${project?.name || "Project"} Draft BOQ`);
      navigate(`/boq/${res.report_id}`);
    } catch (err) {
      setError(err.message);
      setGenerating(false);
    }
  }

  if (!project) {
    return <div className="text-xs text-slate-400">{error || "Loading project workspace..."}</div>;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-slate-800 bg-slate-900/70 p-5">
        <div>
          <div className="font-mono text-xs text-amber-400">
            {project.code} • {project.location}
          </div>
          <h1 className="text-2xl font-bold text-white">{project.name}</h1>
          <p className="mt-1 text-xs text-slate-400">
            {project.drawings.length} Drawings • {project.elements_count} Extracted Elements • {project.open_exceptions_count} Open Exceptions
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={loadAll}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-xs font-semibold text-slate-200 hover:bg-slate-700"
          >
            <RefreshCw className="h-3.5 w-3.5" /> Refresh
          </button>
          <button
            type="button"
            onClick={handleGenerateBoq}
            disabled={generating || project.elements_count === 0}
            className="inline-flex items-center gap-1.5 rounded-lg bg-amber-500 px-4 py-2 text-xs font-bold text-slate-950 hover:bg-amber-400 disabled:opacity-50"
          >
            <Calculator className="h-4 w-4" />
            {generating ? "Computing QTO & Costing..." : "Generate Draft BOQ"}
          </button>
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-300">
          {error}
        </div>
      )}

      <DrawingUploader projectId={projectId} onUploaded={loadAll} />

      <JobStatusList jobs={jobs} />

      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
        <h2 className="mb-3 text-sm font-semibold text-white">Uploaded Drawings &amp; Revisions</h2>
        {project.drawings.length === 0 ? (
          <div className="text-xs text-slate-400">
            No drawings uploaded yet. Upload a PDF/DXF/DWG above or click &ldquo;Load August Tower Demo Drawing (PDF)&rdquo;.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-800 text-slate-400 uppercase">
                <tr>
                  <th className="py-2 pr-3">Drawing No.</th>
                  <th className="py-2 pr-3">Title</th>
                  <th className="py-2 pr-3">Discipline</th>
                  <th className="py-2 pr-3">Rev</th>
                  <th className="py-2 pr-3">Format</th>
                  <th className="py-2 pr-3">Scale</th>
                  <th className="py-2 pr-3">Status</th>
                  <th className="py-2 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {project.drawings.map((d) => (
                  <tr key={d.id}>
                    <td className="py-2.5 pr-3 font-mono font-semibold text-amber-300">{d.drawing_number}</td>
                    <td className="py-2.5 pr-3 text-white">{d.title}</td>
                    <td className="py-2.5 pr-3 text-slate-300">{d.discipline}</td>
                    <td className="py-2.5 pr-3">
                      {d.drawing_revision}{" "}
                      {d.is_latest_approved && (
                        <span className="ml-1 rounded bg-emerald-500/15 px-1.5 py-0.5 text-[10px] text-emerald-300">
                          Latest
                        </span>
                      )}
                    </td>
                    <td className="py-2.5 pr-3 text-slate-300">{d.file_format}</td>
                    <td className="py-2.5 pr-3">
                      {d.is_nts ? (
                        <span className="rounded bg-amber-500/20 px-1.5 py-0.5 text-[10px] text-amber-300">
                          NTS Warning
                        </span>
                      ) : (
                        <span className="text-slate-400">{d.scale_text || "Written"}</span>
                      )}
                    </td>
                    <td className="py-2.5 pr-3">
                      <span className="rounded bg-slate-800 px-2 py-0.5 text-[11px] text-slate-200">
                        {d.processing_status}
                      </span>
                    </td>
                    <td className="py-2.5 text-right">
                      <Link
                        to={`/viewer/${d.id}`}
                        className="inline-flex items-center gap-1 rounded-lg bg-sky-600/20 px-3 py-1.5 text-xs font-semibold text-sky-300 ring-1 ring-sky-500/40 hover:bg-sky-600/30"
                      >
                        <Eye className="h-3.5 w-3.5" /> Inspect &amp; Edit
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
        <h2 className="mb-3 text-sm font-semibold text-white">Generated BOQ Reports</h2>
        {project.boq_reports.length === 0 ? (
          <div className="text-xs text-slate-400">
            Click &ldquo;Generate Draft BOQ&rdquo; after processing at least one drawing.
          </div>
        ) : (
          <div className="grid gap-3 md:grid-cols-2">
            {project.boq_reports.map((rep) => (
              <Link
                key={rep.id}
                to={`/boq/${rep.id}`}
                className="flex items-center justify-between rounded-lg border border-slate-800 bg-slate-950/70 p-3.5 hover:border-amber-500/50"
              >
                <div>
                  <div className="flex items-center gap-2 text-xs font-bold text-white">
                    <FileSpreadsheet className="h-4 w-4 text-emerald-400" />
                    {rep.title} ({rep.report_version})
                  </div>
                  <div className="mt-1 text-[11px] text-slate-400">
                    Coverage: {rep.coverage_pct}% • {rep.calculated_scope_count} calculated / {rep.unresolved_scope_count} unresolved
                  </div>
                </div>
                <div className="text-right">
                  <div className="text-sm font-bold text-emerald-400">{formatINR(rep.total_amount)}</div>
                  <span
                    className={`inline-flex items-center gap-1 rounded px-2 py-0.5 text-[10px] font-semibold ${
                      rep.status === "approved"
                        ? "bg-emerald-500/20 text-emerald-300"
                        : "bg-amber-500/20 text-amber-300"
                    }`}
                  >
                    <ShieldCheck className="h-3 w-3" /> {rep.status}
                  </span>
                </div>
              </Link>
            ))}
          </div>
        )}
      </div>

      <ExceptionsPanel exceptions={exceptions} onResolved={loadAll} />

      {auditLogs.length > 0 && (
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
          <h2 className="mb-2 text-sm font-semibold text-white">Audit Trail (PostgreSQL)</h2>
          <div className="max-h-44 space-y-1 overflow-y-auto text-xs text-slate-400">
            {auditLogs.slice(0, 15).map((log) => (
              <div key={log.id} className="flex justify-between rounded bg-slate-950/70 px-3 py-1.5">
                <span>
                  <b className="text-slate-200">{log.action}</b> • {log.entity_type} #{log.entity_id} by {log.actor}
                </span>
                <span>{new Date(log.created_at).toLocaleString()}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
