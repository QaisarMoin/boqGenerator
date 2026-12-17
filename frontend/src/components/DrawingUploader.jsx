import { useState } from "react";
import { FileUp, Sparkles } from "lucide-react";
import { api } from "@/lib/api";

const DISCIPLINES = ["Interior", "Architectural", "RCC", "Landscape", "MEP"];

export default function DrawingUploader({ projectId, onUploaded }) {
  const [file, setFile] = useState(null);
  const [drawingNumber, setDrawingNumber] = useState("AT-INT-102");
  const [title, setTitle] = useState("Flooring & Fixture Plan");
  const [floor, setFloor] = useState("Level 01");
  const [discipline, setDiscipline] = useState("Interior");
  const [revision, setRevision] = useState("R0");
  const [uploading, setUploading] = useState(false);
  const [demoLoading, setDemoLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(e) {
    e.preventDefault();
    if (!file) {
      setError("Please select a PDF, DXF, DWG, or PNG/JPG drawing file.");
      return;
    }
    setError("");
    setUploading(true);
    try {
      const fd = new FormData();
      fd.append("project_id", String(projectId));
      fd.append("drawing_number", drawingNumber);
      fd.append("title", title);
      fd.append("floor", floor);
      fd.append("discipline", discipline);
      fd.append("drawing_revision", revision);
      fd.append("file", file);
      const res = await api.uploadDrawing(fd);
      setFile(null);
      if (onUploaded) onUploaded(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setUploading(false);
    }
  }

  async function handleLoadDemo() {
    setError("");
    setDemoLoading(true);
    try {
      const res = await api.seedDemoDrawing(projectId);
      if (onUploaded) onUploaded(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setDemoLoading(false);
    }
  }

  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="text-base font-semibold text-white">Upload Construction Drawing</h3>
          <p className="text-xs text-slate-400">
            Supports Vector PDF, Scanned PDF (OCR + OpenCV + PyTorch), DXF (ezdxf), and DWG (licensed converter).
          </p>
        </div>
        <button
          type="button"
          onClick={handleLoadDemo}
          disabled={demoLoading}
          className="inline-flex items-center gap-1.5 rounded-lg bg-amber-500/20 px-3 py-2 text-xs font-semibold text-amber-300 ring-1 ring-amber-500/40 transition hover:bg-amber-500/30 disabled:opacity-50"
        >
          <Sparkles className="h-3.5 w-3.5" />
          {demoLoading ? "Generating & Processing..." : "Load August Tower Demo Drawing (PDF)"}
        </button>
      </div>

      <form onSubmit={handleSubmit} className="grid gap-3 md:grid-cols-6">
        <div className="md:col-span-2">
          <label className="mb-1 block text-xs text-slate-400">Drawing File (PDF / DXF / DWG / PNG)</label>
          <input
            type="file"
            accept=".pdf,.dxf,.dwg,.png,.jpg,.jpeg"
            onChange={(e) => setFile(e.target.files?.[0] || null)}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-slate-200 file:mr-3 file:rounded file:border-0 file:bg-slate-800 file:px-2.5 file:py-1 file:text-xs file:text-amber-300"
          />
        </div>
        <div>
          <label className="mb-1 block text-xs text-slate-400">Drawing No.</label>
          <input
            type="text"
            value={drawingNumber}
            onChange={(e) => setDrawingNumber(e.target.value)}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
            required
          />
        </div>
        <div>
          <label className="mb-1 block text-xs text-slate-400">Discipline</label>
          <select
            value={discipline}
            onChange={(e) => setDiscipline(e.target.value)}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
          >
            {DISCIPLINES.map((d) => (
              <option key={d} value={d}>
                {d}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="mb-1 block text-xs text-slate-400">Floor & Revision</label>
          <div className="flex gap-2">
            <input
              type="text"
              value={floor}
              onChange={(e) => setFloor(e.target.value)}
              placeholder="Floor"
              className="w-2/3 rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-2 text-xs text-white"
            />
            <input
              type="text"
              value={revision}
              onChange={(e) => setRevision(e.target.value)}
              placeholder="R0"
              className="w-1/3 rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-2 text-xs text-white"
            />
          </div>
        </div>
        <div className="flex items-end">
          <button
            type="submit"
            disabled={uploading}
            className="inline-flex w-full items-center justify-center gap-1.5 rounded-lg bg-emerald-600 px-4 py-2 text-xs font-semibold text-white transition hover:bg-emerald-500 disabled:opacity-50"
          >
            <FileUp className="h-3.5 w-3.5" />
            {uploading ? "Queuing Job..." : "Upload & Process"}
          </button>
        </div>

        <div className="md:col-span-6">
          <input
            type="text"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Drawing Title"
            className="w-full rounded-lg border border-slate-800 bg-slate-950 px-3 py-1.5 text-xs text-slate-300"
          />
        </div>
      </form>

      {error && (
        <div className="mt-3 rounded-lg border border-rose-500/40 bg-rose-500/10 px-3 py-2 text-xs text-rose-300">
          {error}
        </div>
      )}
    </div>
  );
}
