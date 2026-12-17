import { useEffect, useState } from "react";
import { CheckCircle2, XCircle } from "lucide-react";
import { api } from "@/lib/api";

const HIERARCHY = [
  { phase: "01 Research / POC", priority: "VERY HIGH", scope: "BOQ reverse engineering, PDF extraction, verified pilot" },
  { phase: "02 Core Engine", priority: "HIGH", scope: "Rate master, geometry, QTO, formulas, cost calculation" },
  { phase: "03 End-to-End MVP", priority: "HIGH", scope: "Upload, processing jobs, viewer, review, BOQ export" },
  { phase: "04 Advanced Intelligence", priority: "MEDIUM", scope: "DWG, RCC steel/BBS, MEP, cross-drawing reconciliation" },
  { phase: "05 Expansion", priority: "LOW / LATER", scope: "BIM, advanced analytics, ERP integration" },
];

const PILOT_SEQUENCE = [
  { seq: "01", scope: "Door and fixture count", complexity: "Low" },
  { seq: "02", scope: "Flooring layout / material codes", complexity: "Medium" },
  { seq: "03", scope: "False ceiling and landscape paving", complexity: "Medium" },
  { seq: "04", scope: "Wall and brickwork", complexity: "High" },
  { seq: "05", scope: "RCC concrete quantities", complexity: "High" },
  { seq: "06", scope: "Steel reinforcement / BBS", complexity: "Very high" },
  { seq: "07", scope: "MEP quantity extraction", complexity: "Very high" },
];

export default function RoadmapPage() {
  const [projects, setProjects] = useState([]);
  const [selectedProjectId, setSelectedProjectId] = useState(null);
  const [evalData, setEvalData] = useState(null);

  useEffect(() => {
    api.listProjects().then((list) => {
      setProjects(list);
      if (list.length > 0) setSelectedProjectId(list[0].id);
    }).catch(() => {});
  }, []);

  useEffect(() => {
    if (!selectedProjectId) return;
    api.getEvaluation(selectedProjectId).then(setEvalData).catch(() => {});
  }, [selectedProjectId]);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">August Tower Pilot Roadmap &amp; Evaluation Gate</h1>
        <p className="text-xs text-slate-400">
          Slides 13–16: Dependency-based delivery hierarchy, controlled interior pilot sequence, and ground-truth accuracy verification.
        </p>
      </div>

      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-semibold text-white">Slide 16 — MVP Success Criteria &amp; Pilot Gate</h2>
            <p className="text-xs text-slate-400">Independent comparison against engineer-verified Ground Truth annotations.</p>
          </div>
          {projects.length > 0 && (
            <select
              value={selectedProjectId || ""}
              onChange={(e) => setSelectedProjectId(Number(e.target.value))}
              className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-white"
            >
              {projects.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.code} — {p.name}
                </option>
              ))}
            </select>
          )}
        </div>

        {evalData && (
          <div className="space-y-4">
            <div className="grid gap-3 md:grid-cols-4">
              <div className="rounded-lg border border-slate-800 bg-slate-950/70 p-3">
                <div className="text-xs text-slate-400">Extraction Accuracy</div>
                <div className="text-xl font-bold text-white">{evalData.extraction_accuracy_pct}%</div>
              </div>
              <div className="rounded-lg border border-slate-800 bg-slate-950/70 p-3">
                <div className="text-xs text-slate-400">Mean Relative Error</div>
                <div className="text-xl font-bold text-amber-300">{evalData.mean_relative_error_pct}%</div>
              </div>
              <div className="rounded-lg border border-slate-800 bg-slate-950/70 p-3">
                <div className="text-xs text-slate-400">Scope Coverage</div>
                <div className="text-xl font-bold text-sky-400">{evalData.coverage_pct}%</div>
              </div>
              <div className="rounded-lg border border-slate-800 bg-slate-950/70 p-3">
                <div className="text-xs text-slate-400">Pilot Gate</div>
                <div className={`mt-1 inline-flex items-center gap-1 text-sm font-bold ${evalData.pilot_gate_passed ? "text-emerald-400" : "text-amber-400"}`}>
                  {evalData.pilot_gate_passed ? <CheckCircle2 className="h-4 w-4" /> : <XCircle className="h-4 w-4" />}
                  {evalData.pilot_gate_passed ? "PASSED" : "PENDING TAKEOFF"}
                </div>
              </div>
            </div>

            {evalData.comparisons?.length > 0 && (
              <table className="w-full text-left text-xs">
                <thead className="border-b border-slate-800 text-slate-400 uppercase">
                  <tr>
                    <th className="py-2">Element</th>
                    <th className="py-2">Code</th>
                    <th className="py-2 text-right">Ground Truth</th>
                    <th className="py-2 text-right">Extracted BOQ</th>
                    <th className="py-2 text-right">Rel Error</th>
                    <th className="py-2 text-right">Tolerance</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/70">
                  {evalData.comparisons.map((c, i) => (
                    <tr key={i}>
                      <td className="py-2 font-mono text-white">{c.element_code}</td>
                      <td className="py-2 text-amber-300">{c.material_code}</td>
                      <td className="py-2 text-right">{c.expected_quantity} {c.unit}</td>
                      <td className="py-2 text-right">{c.extracted_quantity} {c.unit}</td>
                      <td className="py-2 text-right">{c.rel_error_pct}%</td>
                      <td className="py-2 text-right">
                        <span className={c.within_tolerance ? "text-emerald-400" : "text-rose-400"}>
                          {c.within_tolerance ? "PASS" : "FAIL"} (±{c.tolerance_pct}%)
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        )}
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
          <h2 className="mb-3 text-sm font-semibold text-white">Slide 14 — Development Hierarchy &amp; Priority</h2>
          <div className="space-y-2 text-xs">
            {HIERARCHY.map((h) => (
              <div key={h.phase} className="rounded-lg border border-slate-800 bg-slate-950/70 p-3">
                <div className="flex items-center justify-between">
                  <span className="font-bold text-white">{h.phase}</span>
                  <span className="rounded bg-amber-500/20 px-2 py-0.5 text-[10px] font-bold text-amber-300">
                    {h.priority}
                  </span>
                </div>
                <div className="mt-1 text-slate-400">{h.scope}</div>
              </div>
            ))}
          </div>
        </div>

        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
          <h2 className="mb-3 text-sm font-semibold text-white">Slide 15 — August Tower Pilot Roadmap</h2>
          <div className="space-y-2 text-xs">
            {PILOT_SEQUENCE.map((s) => (
              <div key={s.seq} className="flex items-center justify-between rounded-lg border border-slate-800 bg-slate-950/70 px-3 py-2.5">
                <div>
                  <span className="mr-2 font-mono text-amber-400">{s.seq}</span>
                  <span className="font-medium text-white">{s.scope}</span>
                </div>
                <span className="rounded bg-slate-800 px-2 py-0.5 text-[11px] text-slate-300">
                  {s.complexity}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
