import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, CheckCircle2, Download, FileSpreadsheet, FileText } from "lucide-react";
import BoqTable from "@/components/BoqTable";
import { api, formatINR } from "@/lib/api";

export default function BoqReportPage() {
  const { reportId: reportIdParam } = useParams();
  const reportId = Number(reportIdParam);

  const [report, setReport] = useState(null);
  const [approver, setApprover] = useState("Senior Civil Engineer");
  const [approving, setApproving] = useState(false);
  const [error, setError] = useState("");

  const loadReport = useCallback(async () => {
    try {
      const data = await api.getBoqReport(reportId);
      setReport(data);
    } catch (err) {
      setError(err.message);
    }
  }, [reportId]);

  useEffect(() => {
    loadReport();
  }, [loadReport]);

  async function handleApprove() {
    setApproving(true);
    try {
      await api.approveBoqReport(reportId, {
        approved_by: approver,
        notes: "Verified source overlays, formulas, and approved rate snapshots.",
      });
      await loadReport();
    } catch (err) {
      setError(err.message);
    } finally {
      setApproving(false);
    }
  }

  if (error) return <div className="text-xs text-rose-400">{error}</div>;
  if (!report) return <div className="text-xs text-slate-400">Loading BOQ report...</div>;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-slate-800 bg-slate-900/70 p-5">
        <div className="space-y-1">
          <Link
            to={`/projects/${report.project_id}`}
            className="inline-flex items-center gap-1 text-xs text-amber-400 hover:underline"
          >
            <ArrowLeft className="h-3.5 w-3.5" /> Back to Project Workspace
          </Link>
          <h1 className="text-2xl font-bold text-white">
            {report.title} ({report.report_version})
          </h1>
          <div className="text-xs text-slate-400">
            Status: <b className="text-amber-300 uppercase">{report.status}</b>
            {report.approved_by && ` • Approved by ${report.approved_by}`}
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <a
            href={api.boqExcelUrl(report.id)}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600/20 px-3 py-2 text-xs font-semibold text-emerald-300 ring-1 ring-emerald-500/40 hover:bg-emerald-600/30"
          >
            <FileSpreadsheet className="h-4 w-4" /> Export Excel (.xlsx)
          </a>
          <a
            href={api.boqPdfUrl(report.id)}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1.5 rounded-lg bg-sky-600/20 px-3 py-2 text-xs font-semibold text-sky-300 ring-1 ring-sky-500/40 hover:bg-sky-600/30"
          >
            <FileText className="h-4 w-4" /> Export PDF Report
          </a>
        </div>
      </div>

      <div className="grid gap-4 md:grid-cols-4">
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
          <div className="text-xs text-slate-400">Estimated Total Budget</div>
          <div className="mt-1 text-2xl font-bold text-emerald-400">
            {formatINR(report.total_amount)}
          </div>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
          <div className="text-xs text-slate-400">Scope Coverage</div>
          <div className="mt-1 text-2xl font-bold text-white">{report.coverage_pct}%</div>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
          <div className="text-xs text-slate-400">Calculated Items</div>
          <div className="mt-1 text-2xl font-bold text-sky-400">{report.calculated_scope_count}</div>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
          <div className="text-xs text-slate-400">Unresolved Items</div>
          <div className="mt-1 text-2xl font-bold text-amber-400">{report.unresolved_scope_count}</div>
        </div>
      </div>

      <BoqTable items={report.items} />

      {report.status !== "approved" ? (
        <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-amber-500/30 bg-amber-500/5 p-4">
          <div className="text-xs text-slate-300">
            <b>Engineer Approval Gate:</b> Automation output remains a Draft until verified and signed off by an engineer.
          </div>
          <div className="flex items-center gap-2">
            <input
              type="text"
              value={approver}
              onChange={(e) => setApprover(e.target.value)}
              className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
              placeholder="Approving Engineer Name"
            />
            <button
              type="button"
              onClick={handleApprove}
              disabled={approving}
              className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-4 py-2 text-xs font-bold text-white hover:bg-emerald-500 disabled:opacity-50"
            >
              <CheckCircle2 className="h-4 w-4" />
              {approving ? "Approving..." : "Approve Final BOQ"}
            </button>
          </div>
        </div>
      ) : (
        <div className="flex items-center justify-between rounded-xl border border-emerald-500/40 bg-emerald-500/10 p-4 text-xs text-emerald-300">
          <span className="inline-flex items-center gap-2 font-semibold">
            <CheckCircle2 className="h-4 w-4" />
            BOQ Approved by {report.approved_by} on {new Date(report.approved_at).toLocaleString()}
          </span>
          <span className="inline-flex items-center gap-1 text-emerald-200">
            <Download className="h-3.5 w-3.5" /> Ready for Excel / PDF distribution
          </span>
        </div>
      )}
    </div>
  );
}
