import { ArrowRight } from "lucide-react";

const STAGES = [
  { title: "Frontend", sub: "React (JS) • Upload • Viewer • BOQ" },
  { title: "Backend API + Queue", sub: "FastAPI • Redis + Celery • S3" },
  { title: "Drawing Intelligence", sub: "PyMuPDF • ezdxf • OpenCV • OCR • PyTorch • LLM" },
  { title: "Structured Data", sub: "PostgreSQL • Elements • Dimensions • Evidence" },
  { title: "BOQ Engines", sub: "Shapely • NumPy • QTO • Rate Mapping" },
  { title: "Review + Export", sub: "Validation • Approval • OpenPyXL • PDF" },
];

export default function ArchitectureFlowBar({ activeIndex = -1 }) {
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
      <div className="mb-2 flex items-center justify-between">
        <span className="text-xs font-semibold tracking-wider text-slate-400 uppercase">
          Slide 03 — Connected System Architecture Flow
        </span>
        <span className="text-[11px] text-amber-400">
          Drawing → Quantity → Cost
        </span>
      </div>
      <div className="flex flex-wrap items-center gap-2">
        {STAGES.map((stage, idx) => (
          <div key={stage.title} className="flex items-center gap-2">
            <div
              className={`rounded-lg border px-3 py-2 ${
                activeIndex === idx
                  ? "border-amber-500/60 bg-amber-500/10 text-amber-200"
                  : "border-slate-800 bg-slate-950/70 text-slate-200"
              }`}
            >
              <div className="text-xs font-semibold">{stage.title}</div>
              <div className="text-[10px] text-slate-400">{stage.sub}</div>
            </div>
            {idx < STAGES.length - 1 && (
              <ArrowRight className="h-3.5 w-3.5 shrink-0 text-slate-600" />
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
