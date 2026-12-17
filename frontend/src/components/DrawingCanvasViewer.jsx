import { useState } from "react";
import { AlertTriangle, Layers } from "lucide-react";
import { api } from "@/lib/api";

export default function DrawingCanvasViewer({ drawing, selectedElement, onSelectElement }) {
  const [page, setPage] = useState(1);
  const pages = drawing?.metadata_json?.rendered_pages || [];
  const currentPageMeta = pages.find((p) => p.page === page);
  const pageElements = (drawing?.elements || []).filter((e) => e.source_page === page);

  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Layers className="h-4 w-4 text-amber-400" />
          <span className="text-sm font-semibold text-white">
            Source Drawing Overlay ({drawing.file_format})
          </span>
          {drawing.is_nts && (
            <span className="inline-flex items-center gap-1 rounded bg-amber-500/20 px-2 py-0.5 text-[11px] font-semibold text-amber-300 ring-1 ring-amber-500/40">
              <AlertTriangle className="h-3 w-3" /> NTS — Use Written Dimensions Only
            </span>
          )}
        </div>

        {drawing.page_count > 1 && (
          <div className="flex items-center gap-1">
            {Array.from({ length: drawing.page_count }, (_, idx) => idx + 1).map((p) => (
              <button
                key={p}
                type="button"
                onClick={() => setPage(p)}
                className={`rounded px-2.5 py-1 text-xs font-medium ${
                  page === p
                    ? "bg-amber-500 text-slate-950"
                    : "bg-slate-800 text-slate-300 hover:bg-slate-700"
                }`}
              >
                Page {p}
              </button>
            ))}
          </div>
        )}
      </div>

      {currentPageMeta ? (
        <div className="relative overflow-hidden rounded-lg border border-slate-700 bg-white">
          <img
            src={api.drawingPageUrl(drawing.id, page)}
            alt={`Drawing ${drawing.drawing_number} Page ${page}`}
            className="block h-auto w-full select-none"
          />

          {pageElements.map((el) => {
            const reg = el.source_region || {};
            const pw = reg.page_width || currentPageMeta.page_width_pt || 595;
            const ph = reg.page_height || currentPageMeta.page_height_pt || 842;
            if (!reg.w || !reg.h) return null;

            const leftPct = Math.max(0, Math.min(95, (reg.x / pw) * 100));
            const topPct = Math.max(0, Math.min(95, (reg.y / ph) * 100));
            const widthPct = Math.max(5, Math.min(100 - leftPct, (reg.w / pw) * 100));
            const heightPct = Math.max(4, Math.min(100 - topPct, (reg.h / ph) * 100));
            const isSelected = selectedElement?.id === el.id;

            return (
              <button
                key={el.id}
                type="button"
                onClick={() => onSelectElement(el)}
                title={`${el.element_id} (${el.material_code || "Unmapped"})`}
                style={{
                  left: `${leftPct}%`,
                  top: `${topPct}%`,
                  width: `${widthPct}%`,
                  height: `${heightPct}%`,
                }}
                className={`absolute rounded border-2 text-left transition ${
                  isSelected
                    ? "border-amber-500 bg-amber-400/25 ring-2 ring-amber-400"
                    : el.status === "approved"
                    ? "border-emerald-500/80 bg-emerald-500/10 hover:bg-emerald-500/20"
                    : "border-sky-500/80 bg-sky-500/10 hover:bg-sky-500/20"
                }`}
              >
                <span className="inline-block rounded-br bg-slate-950/85 px-1.5 py-0.5 text-[10px] font-bold text-white">
                  {el.element_id} {el.material_code ? `• ${el.material_code}` : ""}
                </span>
              </button>
            );
          })}
        </div>
      ) : (
        <div className="rounded-lg border border-dashed border-slate-700 bg-slate-950 p-8 text-center text-xs text-slate-400">
          CAD / DXF entity drawing loaded ({drawing.file_format}). Select extracted elements on the right to inspect CAD entity references and edit dimensions.
        </div>
      )}
    </div>
  );
}
