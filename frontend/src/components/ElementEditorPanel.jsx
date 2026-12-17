import { useEffect, useState } from "react";
import { Check, History, Save } from "lucide-react";
import { api } from "@/lib/api";

export default function ElementEditorPanel({ element, onUpdated }) {
  const [form, setForm] = useState({});
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState("");

  useEffect(() => {
    if (element) {
      setForm({
        label: element.label || "",
        work_category: element.work_category || "flooring",
        length_mm: element.length_mm ?? "",
        width_mm: element.width_mm ?? "",
        height_mm: element.height_mm ?? "",
        thickness_mm: element.thickness_mm ?? "",
        count: element.count ?? 1,
        opening_area_m2: element.opening_area_m2 ?? 0,
        material_code: element.material_code || "",
        status: element.status || "pending_review",
        notes: element.notes || "",
      });
      setMsg("");
    }
  }, [element]);

  if (!element) {
    return (
      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-6 text-center text-xs text-slate-400">
        Select an extracted element from the drawing overlay or list to inspect evidence &amp; edit dimensions.
      </div>
    );
  }

  async function handleSave(e, forceApprove = false) {
    if (e) e.preventDefault();
    setSaving(true);
    setMsg("");
    try {
      const payload = {
        label: form.label,
        work_category: form.work_category,
        length_mm: form.length_mm === "" ? null : Number(form.length_mm),
        width_mm: form.width_mm === "" ? null : Number(form.width_mm),
        height_mm: form.height_mm === "" ? null : Number(form.height_mm),
        thickness_mm: form.thickness_mm === "" ? null : Number(form.thickness_mm),
        count: Number(form.count || 1),
        opening_area_m2: Number(form.opening_area_m2 || 0),
        material_code: form.material_code || null,
        status: forceApprove ? "approved" : form.status,
        notes: form.notes,
      };
      const updated = await api.updateElement(element.id, payload);
      setMsg("Saved & re-validated.");
      if (onUpdated) onUpdated(updated);
    } catch (err) {
      setMsg(`Error: ${err.message}`);
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
      <div className="mb-3 flex items-center justify-between">
        <div>
          <div className="text-xs font-bold text-amber-400">{element.element_id}</div>
          <div className="text-xs text-slate-400">
            Method: {element.extraction_method} • Confidence: {(element.confidence * 100).toFixed(0)}% • Ref: {element.cad_entity_ref || "N/A"}
          </div>
        </div>
        <span
          className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
            element.status === "approved"
              ? "bg-emerald-500/20 text-emerald-300"
              : element.status === "flagged"
              ? "bg-rose-500/20 text-rose-300"
              : "bg-amber-500/20 text-amber-300"
          }`}
        >
          {element.status}
        </span>
      </div>

      {element.validation_flags?.length > 0 && (
        <div className="mb-3 flex flex-wrap gap-1.5">
          {element.validation_flags.map((flag) => (
            <span key={flag} className="rounded bg-rose-500/20 px-2 py-0.5 text-[11px] text-rose-300">
              Flag: {flag}
            </span>
          ))}
        </div>
      )}

      <form onSubmit={(e) => handleSave(e, false)} className="grid grid-cols-2 gap-3 text-xs">
        <div className="col-span-2">
          <label className="mb-1 block text-slate-400">Label</label>
          <input
            type="text"
            value={form.label || ""}
            onChange={(e) => setForm({ ...form, label: e.target.value })}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-white"
          />
        </div>

        <div>
          <label className="mb-1 block text-slate-400">Work Category</label>
          <select
            value={form.work_category || "flooring"}
            onChange={(e) => setForm({ ...form, work_category: e.target.value })}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-white"
          >
            <option value="flooring">Flooring / Ceiling</option>
            <option value="concrete_slab">Concrete Slab</option>
            <option value="beam_column">Beam / Column</option>
            <option value="brickwork">Brickwork</option>
            <option value="painting">Painting</option>
            <option value="reinforcement">Reinforcement (BBS)</option>
            <option value="mep_fixture">Door / Fixture</option>
            <option value="mep_pipe">MEP Pipe</option>
          </select>
        </div>

        <div>
          <label className="mb-1 block text-slate-400">Material Code</label>
          <input
            type="text"
            value={form.material_code || ""}
            onChange={(e) => setForm({ ...form, material_code: e.target.value.toUpperCase() })}
            placeholder="e.g. TL-01"
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-white"
          />
        </div>

        <div>
          <label className="mb-1 block text-slate-400">Length (mm)</label>
          <input
            type="number"
            step="any"
            value={form.length_mm ?? ""}
            onChange={(e) => setForm({ ...form, length_mm: e.target.value })}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-white"
          />
        </div>

        <div>
          <label className="mb-1 block text-slate-400">Width (mm)</label>
          <input
            type="number"
            step="any"
            value={form.width_mm ?? ""}
            onChange={(e) => setForm({ ...form, width_mm: e.target.value })}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-white"
          />
        </div>

        <div>
          <label className="mb-1 block text-slate-400">Height / Depth (mm)</label>
          <input
            type="number"
            step="any"
            value={form.height_mm ?? ""}
            onChange={(e) => setForm({ ...form, height_mm: e.target.value })}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-white"
          />
        </div>

        <div>
          <label className="mb-1 block text-slate-400">Thickness (mm)</label>
          <input
            type="number"
            step="any"
            value={form.thickness_mm ?? ""}
            onChange={(e) => setForm({ ...form, thickness_mm: e.target.value })}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-white"
          />
        </div>

        <div>
          <label className="mb-1 block text-slate-400">Count (Nos.)</label>
          <input
            type="number"
            value={form.count ?? 1}
            onChange={(e) => setForm({ ...form, count: e.target.value })}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-white"
          />
        </div>

        <div>
          <label className="mb-1 block text-slate-400">Openings Deduction (m²)</label>
          <input
            type="number"
            step="any"
            value={form.opening_area_m2 ?? 0}
            onChange={(e) => setForm({ ...form, opening_area_m2: e.target.value })}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-white"
          />
        </div>

        <div className="col-span-2 flex gap-2 pt-1">
          <button
            type="submit"
            disabled={saving}
            className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-lg bg-slate-800 px-3 py-2 font-semibold text-white hover:bg-slate-700 disabled:opacity-50"
          >
            <Save className="h-3.5 w-3.5" /> Save Dimensions
          </button>
          <button
            type="button"
            disabled={saving}
            onClick={() => handleSave(null, true)}
            className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-lg bg-emerald-600 px-3 py-2 font-semibold text-white hover:bg-emerald-500 disabled:opacity-50"
          >
            <Check className="h-3.5 w-3.5" /> Save &amp; Approve
          </button>
        </div>
      </form>

      {msg && <div className="mt-2 text-xs text-emerald-400">{msg}</div>}

      {element.engineer_correction_history?.length > 0 && (
        <div className="mt-4 border-t border-slate-800 pt-3">
          <div className="mb-1.5 flex items-center gap-1.5 text-[11px] font-semibold text-slate-400">
            <History className="h-3.5 w-3.5" /> Engineer Correction History
          </div>
          <div className="max-h-28 space-y-1 overflow-y-auto text-[11px] text-slate-400">
            {element.engineer_correction_history.map((h, idx) => (
              <div key={idx} className="rounded bg-slate-950 px-2 py-1">
                {h.editor} • {new Date(h.timestamp).toLocaleString()}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
