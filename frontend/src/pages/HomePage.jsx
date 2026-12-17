import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, CheckCircle2, Cpu, FileSpreadsheet, Layers, ShieldAlert } from "lucide-react";
import ArchitectureFlowBar from "@/components/ArchitectureFlowBar";
import { api, formatINR } from "@/lib/api";

export default function HomePage() {
  const [projects, setProjects] = useState([]);
  const [ratesCount, setRatesCount] = useState(0);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([api.listProjects(), api.listRates()])
      .then(([projData, ratesData]) => {
        setProjects(projData);
        setRatesCount(ratesData.length);
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  const augustPilot = projects.find((p) => p.code === "AUG-TWR-01") || projects[0];

  return (
    <div className="space-y-6">
      <section className="rounded-2xl border border-slate-800 bg-gradient-to-br from-slate-900 via-slate-900 to-slate-950 p-6 md:p-8">
        <div className="flex flex-wrap items-start justify-between gap-6">
          <div className="max-w-2xl space-y-3">
            <div className="inline-flex items-center gap-2 rounded-full bg-amber-500/15 px-3 py-1 text-xs font-semibold text-amber-300 ring-1 ring-amber-500/30">
              AUGUST TOWER • PROPOSED MVP ARCHITECTURE
            </div>
            <h1 className="text-3xl font-bold tracking-tight text-white md:text-4xl">
              AI-Powered Automated BOQ
            </h1>
            <p className="text-sm text-slate-300 md:text-base">
              Drawing upload se material quantity aur estimated budget tak. Hybrid AI extracts objects &amp; dimensions; deterministic engineering formulas &amp; approved rate masters calculate auditable draft BOQs for engineer sign-off.
            </p>
            <div className="flex flex-wrap gap-3 pt-2">
              {augustPilot ? (
                <Link
                  to={`/projects/${augustPilot.id}`}
                  className="inline-flex items-center gap-2 rounded-lg bg-amber-500 px-4 py-2.5 text-xs font-bold text-slate-950 transition hover:bg-amber-400"
                >
                  Open August Tower Workspace <ArrowRight className="h-4 w-4" />
                </Link>
              ) : (
                <Link
                  to="/projects"
                  className="inline-flex items-center gap-2 rounded-lg bg-amber-500 px-4 py-2.5 text-xs font-bold text-slate-950 transition hover:bg-amber-400"
                >
                  Open Projects <ArrowRight className="h-4 w-4" />
                </Link>
              )}
              <Link
                to="/rates"
                className="inline-flex items-center gap-2 rounded-lg border border-slate-700 bg-slate-800/70 px-4 py-2.5 text-xs font-semibold text-slate-200 hover:bg-slate-800"
              >
                Manage Rate Master ({ratesCount} Items)
              </Link>
            </div>
          </div>

          <div className="w-full max-w-sm rounded-xl border border-amber-500/30 bg-slate-950/90 p-4 text-xs">
            <div className="mb-2 flex items-center justify-between">
              <span className="font-semibold text-amber-400">Slide 09 — Practical Flooring Demo</span>
              <span className="rounded bg-slate-800 px-2 py-0.5 text-[10px] text-slate-300">TL-01</span>
            </div>
            <div className="space-y-1.5 text-slate-300">
              <div className="flex justify-between">
                <span>Dimensions (5 m × 4 m)</span>
                <span className="font-mono text-white">20 m²</span>
              </div>
              <div className="flex justify-between">
                <span>Wastage (5%)</span>
                <span className="font-mono text-white">1 m²</span>
              </div>
              <div className="flex justify-between">
                <span>Purchase Quantity</span>
                <span className="font-mono font-semibold text-white">21 m²</span>
              </div>
              <div className="flex justify-between">
                <span>Approved Material Rate</span>
                <span className="font-mono text-white">₹850/m²</span>
              </div>
              <div className="mt-2 flex justify-between border-t border-slate-800 pt-2 text-sm font-bold text-emerald-400">
                <span>Estimated Material Cost</span>
                <span>₹17,850</span>
              </div>
            </div>
          </div>
        </div>
      </section>

      <ArchitectureFlowBar />

      <section className="grid gap-4 md:grid-cols-4">
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
          <Cpu className="mb-2 h-5 w-5 text-sky-400" />
          <h3 className="text-sm font-semibold text-white">Hybrid AI Intelligence</h3>
          <p className="mt-1 text-xs text-slate-400">
            PyMuPDF, ezdxf, OpenCV, Tesseract OCR, PyTorch detector, RAG &amp; Multimodal LLM. LLM never performs arithmetic.
          </p>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
          <Layers className="mb-2 h-5 w-5 text-emerald-400" />
          <h3 className="text-sm font-semibold text-white">Deterministic QTO Engine</h3>
          <p className="mt-1 text-xs text-slate-400">
            Shapely + NumPy verified civil formulas for Flooring, Slabs, Beams, Brickwork, Painting, BBS &amp; MEP counts.
          </p>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
          <ShieldAlert className="mb-2 h-5 w-5 text-amber-400" />
          <h3 className="text-sm font-semibold text-white">Validation &amp; Traceability</h3>
          <p className="mt-1 text-xs text-slate-400">
            Flags missing dimensions, NTS scale warnings, duplicate elements, revision conflicts, and unmapped rates.
          </p>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
          <FileSpreadsheet className="mb-2 h-5 w-5 text-purple-400" />
          <h3 className="text-sm font-semibold text-white">Approval &amp; Exports</h3>
          <p className="mt-1 text-xs text-slate-400">
            Interactive source overlay review, engineer approval workflow, live OpenPyXL (.xlsx) &amp; ReportLab PDF exports.
          </p>
        </div>
      </section>

      <section className="rounded-xl border border-slate-800 bg-slate-900/70 p-5">
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-base font-semibold text-white">Active BOQ Projects</h2>
          <Link to="/projects" className="text-xs font-semibold text-amber-400 hover:underline">
            View / Create Projects →
          </Link>
        </div>
        {loading ? (
          <div className="text-xs text-slate-400">Loading projects from PostgreSQL backend...</div>
        ) : (
          <div className="grid gap-3 md:grid-cols-2">
            {projects.map((proj) => (
              <Link
                key={proj.id}
                to={`/projects/${proj.id}`}
                className="flex items-center justify-between rounded-xl border border-slate-800 bg-slate-950/70 p-4 transition hover:border-amber-500/50"
              >
                <div>
                  <div className="text-xs font-mono text-amber-400">{proj.code}</div>
                  <div className="text-sm font-bold text-white">{proj.name}</div>
                  <div className="mt-1 text-xs text-slate-400">
                    {proj.drawings_count} drawings • {proj.open_exceptions_count} open exceptions
                  </div>
                </div>
                <div className="text-right">
                  {proj.latest_boq ? (
                    <>
                      <div className="text-sm font-bold text-emerald-400">
                        {formatINR(proj.latest_boq.total_amount)}
                      </div>
                      <div className="inline-flex items-center gap-1 text-[11px] text-slate-400">
                        <CheckCircle2 className="h-3 w-3 text-emerald-400" />
                        {proj.latest_boq.version} ({proj.latest_boq.status})
                      </div>
                    </>
                  ) : (
                    <span className="text-xs text-slate-500">No BOQ generated yet</span>
                  )}
                </div>
              </Link>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
