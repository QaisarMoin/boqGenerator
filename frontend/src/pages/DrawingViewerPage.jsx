import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, CheckCheck, RefreshCw } from "lucide-react";
import DrawingCanvasViewer from "@/components/DrawingCanvasViewer";
import ElementEditorPanel from "@/components/ElementEditorPanel";
import { api } from "@/lib/api";

export default function DrawingViewerPage() {
  const { drawingId: drawingIdParam } = useParams();
  const drawingId = Number(drawingIdParam);

  const [drawing, setDrawing] = useState(null);
  const [selectedElement, setSelectedElement] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadDrawing = useCallback(async () => {
    try {
      const data = await api.getDrawing(drawingId);
      setDrawing(data);
      if (data.elements?.length > 0) {
        setSelectedElement((prev) => {
          if (!prev) return data.elements[0];
          return data.elements.find((e) => e.id === prev.id) || data.elements[0];
        });
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [drawingId]);

  useEffect(() => {
    loadDrawing();
  }, [loadDrawing]);

  async function handleApproveAll() {
    await api.approveAllElements(drawingId);
    await loadDrawing();
  }

  async function handleReprocess() {
    await api.reprocessDrawing(drawingId);
    setTimeout(loadDrawing, 1200);
  }

  if (loading) return <div className="text-xs text-slate-400">Loading Drawing Viewer...</div>;
  if (error) return <div className="text-xs text-rose-400">{error}</div>;
  if (!drawing) return null;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-800 bg-slate-900/70 p-4">
        <div className="flex items-center gap-3">
          <Link
            to={`/projects/${drawing.project_id}`}
            className="inline-flex items-center gap-1 rounded-lg bg-slate-800 px-3 py-1.5 text-xs text-slate-200 hover:bg-slate-700"
          >
            <ArrowLeft className="h-3.5 w-3.5" /> Project
          </Link>
          <div>
            <div className="text-xs font-mono text-amber-400">
              {drawing.drawing_number} • {drawing.drawing_revision} • {drawing.discipline}
            </div>
            <h1 className="text-lg font-bold text-white">{drawing.title}</h1>
          </div>
        </div>

        <div className="flex gap-2">
          <button
            type="button"
            onClick={handleReprocess}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-xs font-semibold text-slate-200 hover:bg-slate-700"
          >
            <RefreshCw className="h-3.5 w-3.5" /> Re-Run AI Extraction
          </button>
          <button
            type="button"
            onClick={handleApproveAll}
            className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-3 py-2 text-xs font-semibold text-white hover:bg-emerald-500"
          >
            <CheckCheck className="h-3.5 w-3.5" /> Approve All Elements
          </button>
        </div>
      </div>

      <div className="grid gap-4 lg:grid-cols-12">
        <div className="lg:col-span-7">
          <DrawingCanvasViewer
            drawing={drawing}
            selectedElement={selectedElement}
            onSelectElement={setSelectedElement}
          />
        </div>

        <div className="space-y-4 lg:col-span-5">
          <ElementEditorPanel element={selectedElement} onUpdated={loadDrawing} />

          <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
            <h3 className="mb-2 text-xs font-semibold tracking-wider text-slate-400 uppercase">
              Extracted Elements ({drawing.elements.length})
            </h3>
            <div className="max-h-72 space-y-1.5 overflow-y-auto">
              {drawing.elements.map((el) => (
                <button
                  key={el.id}
                  type="button"
                  onClick={() => setSelectedElement(el)}
                  className={`flex w-full items-center justify-between rounded-lg border px-3 py-2 text-left text-xs transition ${
                    selectedElement?.id === el.id
                      ? "border-amber-500 bg-amber-500/10"
                      : "border-slate-800 bg-slate-950/60 hover:border-slate-700"
                  }`}
                >
                  <div>
                    <div className="font-semibold text-white">
                      {el.element_id} <span className="text-amber-300">{el.material_code || "UNMAPPED"}</span>
                    </div>
                    <div className="text-[11px] text-slate-400">
                      {el.length_mm ? `${el.length_mm} × ${el.width_mm || "-"} mm` : `${el.count} Nos.`} •{" "}
                      {el.work_category}
                    </div>
                  </div>
                  <span
                    className={`rounded px-2 py-0.5 text-[10px] font-semibold ${
                      el.status === "approved"
                        ? "bg-emerald-500/20 text-emerald-300"
                        : el.status === "flagged"
                        ? "bg-rose-500/20 text-rose-300"
                        : "bg-slate-800 text-slate-300"
                    }`}
                  >
                    {el.status}
                  </span>
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
