import { useEffect, useState } from "react";
import { FileSpreadsheet, PlusCircle } from "lucide-react";
import { api, formatINR } from "@/lib/api";

export default function RatesPage() {
  const [rates, setRates] = useState([]);
  const [excelFile, setExcelFile] = useState(null);
  const [form, setForm] = useState({
    material_code: "",
    description: "",
    category: "Interior",
    work_item: "flooring",
    unit: "m2",
    unit_rate: "",
    rate_basis: "material_only",
    wastage_pct: 5,
    rate_version: "v1.1",
  });
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");

  async function loadRates() {
    const data = await api.listRates();
    setRates(data);
  }

  useEffect(() => {
    loadRates().catch((e) => setError(e.message));
  }, []);

  async function handleSaveRate(e) {
    e.preventDefault();
    setError("");
    setMsg("");
    try {
      await api.saveRate({
        ...form,
        unit_rate: Number(form.unit_rate),
        wastage_pct: Number(form.wastage_pct),
      });
      setMsg(`Saved approved rate for ${form.material_code} (${form.rate_version}).`);
      setForm({ ...form, material_code: "", description: "", unit_rate: "" });
      await loadRates();
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleExcelImport(e) {
    e.preventDefault();
    if (!excelFile) return;
    setError("");
    setMsg("");
    try {
      const fd = new FormData();
      fd.append("file", excelFile);
      const res = await api.importRatesExcel(fd);
      setMsg(`Imported ${res.imported_count} approved rates from ${res.source_file}.`);
      setExcelFile(null);
      await loadRates();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">Item Master &amp; Approved Rate Master</h1>
          <p className="text-xs text-slate-400">
            Slide 08: Version-controlled unit rates, material-only vs composite basis, wastage %, and Excel (.xlsx) import. AI never invents prices.
          </p>
        </div>

        <form onSubmit={handleExcelImport} className="flex items-center gap-2 rounded-xl border border-slate-800 bg-slate-900 p-2.5">
          <input
            type="file"
            accept=".xlsx"
            onChange={(e) => setExcelFile(e.target.files?.[0] || null)}
            className="text-xs text-slate-300 file:mr-2 file:rounded file:border-0 file:bg-slate-800 file:px-2.5 file:py-1 file:text-xs file:text-amber-300"
          />
          <button
            type="submit"
            disabled={!excelFile}
            className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-500 disabled:opacity-50"
          >
            <FileSpreadsheet className="h-3.5 w-3.5" /> Import Excel
          </button>
        </form>
      </div>

      <form onSubmit={handleSaveRate} className="grid gap-3 rounded-xl border border-slate-800 bg-slate-900/70 p-4 md:grid-cols-6">
        <input
          type="text"
          placeholder="Code (e.g. TL-03)"
          value={form.material_code}
          onChange={(e) => setForm({ ...form, material_code: e.target.value.toUpperCase() })}
          className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
          required
        />
        <input
          type="text"
          placeholder="Material Description"
          value={form.description}
          onChange={(e) => setForm({ ...form, description: e.target.value })}
          className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white md:col-span-2"
          required
        />
        <div className="flex gap-2">
          <input
            type="number"
            step="any"
            placeholder="Rate (₹)"
            value={form.unit_rate}
            onChange={(e) => setForm({ ...form, unit_rate: e.target.value })}
            className="w-2/3 rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-2 text-xs text-white"
            required
          />
          <input
            type="text"
            placeholder="Unit"
            value={form.unit}
            onChange={(e) => setForm({ ...form, unit: e.target.value })}
            className="w-1/3 rounded-lg border border-slate-700 bg-slate-950 px-2 py-2 text-xs text-white"
            required
          />
        </div>
        <div className="flex gap-2">
          <select
            value={form.rate_basis}
            onChange={(e) => setForm({ ...form, rate_basis: e.target.value })}
            className="w-2/3 rounded-lg border border-slate-700 bg-slate-950 px-2 py-2 text-xs text-white"
          >
            <option value="material_only">material_only</option>
            <option value="composite">composite</option>
          </select>
          <input
            type="number"
            step="any"
            placeholder="Wast%"
            value={form.wastage_pct}
            onChange={(e) => setForm({ ...form, wastage_pct: e.target.value })}
            className="w-1/3 rounded-lg border border-slate-700 bg-slate-950 px-2 py-2 text-xs text-white"
          />
        </div>
        <button
          type="submit"
          className="inline-flex items-center justify-center gap-1.5 rounded-lg bg-amber-500 px-3 py-2 text-xs font-bold text-slate-950 hover:bg-amber-400"
        >
          <PlusCircle className="h-3.5 w-3.5" /> Add / Version Rate
        </button>
      </form>

      {msg && <div className="rounded-lg bg-emerald-500/15 p-3 text-xs text-emerald-300">{msg}</div>}
      {error && <div className="rounded-lg bg-rose-500/15 p-3 text-xs text-rose-300">{error}</div>}

      <div className="overflow-x-auto rounded-xl border border-slate-800 bg-slate-900/70">
        <table className="w-full text-left text-xs">
          <thead className="border-b border-slate-800 bg-slate-950/80 text-slate-400 uppercase">
            <tr>
              <th className="px-4 py-3">Code</th>
              <th className="px-4 py-3">Description</th>
              <th className="px-4 py-3">Category / Work Item</th>
              <th className="px-4 py-3">Unit</th>
              <th className="px-4 py-3 text-right">Approved Rate</th>
              <th className="px-4 py-3">Basis</th>
              <th className="px-4 py-3 text-right">Wastage</th>
              <th className="px-4 py-3">Version</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/80">
            {rates.map((item) => (
              <tr key={item.id} className="hover:bg-slate-800/40">
                <td className="px-4 py-3 font-mono font-bold text-amber-300">{item.material_code}</td>
                <td className="px-4 py-3 text-white">{item.description}</td>
                <td className="px-4 py-3 text-slate-300">
                  {item.category} • {item.work_item}
                </td>
                <td className="px-4 py-3 text-slate-300">{item.unit}</td>
                <td className="px-4 py-3 text-right font-mono font-semibold text-emerald-400">
                  {item.active_rate ? formatINR(item.active_rate.unit_rate) : "Unmapped"}
                </td>
                <td className="px-4 py-3">
                  <span className="rounded bg-slate-800 px-2 py-0.5 text-[11px] text-slate-200">
                    {item.active_rate?.rate_basis || "-"}
                  </span>
                </td>
                <td className="px-4 py-3 text-right text-slate-300">
                  {item.active_rate?.wastage_pct ?? 0}%
                </td>
                <td className="px-4 py-3 text-slate-400">
                  {item.active_rate?.rate_version} ({item.rate_history_count} ver)
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
