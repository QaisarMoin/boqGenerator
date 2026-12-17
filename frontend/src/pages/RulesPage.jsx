import { useEffect, useState } from "react";
import { Calculator } from "lucide-react";
import { api } from "@/lib/api";

export default function RulesPage() {
  const [rules, setRules] = useState([]);

  useEffect(() => {
    api.listRules().then(setRules).catch(() => {});
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">QTO Calculation Rules &amp; RAG Knowledge Base</h1>
        <p className="text-xs text-slate-400">
          Slide 07 &amp; 13: Civil engineer-approved deterministic measurement formulas executed by Shapely &amp; NumPy. LLM never performs final arithmetic.
        </p>
      </div>

      <div className="overflow-x-auto rounded-xl border border-slate-800 bg-slate-900/70">
        <table className="w-full text-left text-xs">
          <thead className="border-b border-slate-800 bg-slate-950/80 text-slate-400 uppercase">
            <tr>
              <th className="px-4 py-3">Rule Code</th>
              <th className="px-4 py-3">Work Item</th>
              <th className="px-4 py-3">Calculation Rule</th>
              <th className="px-4 py-3">Formula Expression</th>
              <th className="px-4 py-3">Unit</th>
              <th className="px-4 py-3">Deduction Rule</th>
              <th className="px-4 py-3 text-right">Wastage</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/80">
            {rules.map((r) => (
              <tr key={r.id}>
                <td className="px-4 py-3 font-mono font-semibold text-amber-300">{r.rule_code}</td>
                <td className="px-4 py-3 font-semibold text-white">{r.work_item}</td>
                <td className="px-4 py-3 text-slate-200">{r.formula_description}</td>
                <td className="px-4 py-3 font-mono text-[11px] text-emerald-300">{r.formula_expression}</td>
                <td className="px-4 py-3 text-slate-300">{r.unit}</td>
                <td className="px-4 py-3 text-slate-400">{r.deduction_rule}</td>
                <td className="px-4 py-3 text-right text-slate-300">{r.default_wastage_pct}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 text-xs text-slate-300">
        <div className="mb-2 flex items-center gap-2 font-semibold text-white">
          <Calculator className="h-4 w-4 text-amber-400" />
          Hybrid AI Separation of Responsibility (Slide 05)
        </div>
        <ul className="list-disc space-y-1 pl-5 text-slate-400">
          <li><b>Multimodal LLM:</b> Interprets notes, legends, schedules, and drawing context into structured JSON.</li>
          <li><b>Computer Vision (OpenCV + PyTorch):</b> Detects rooms, walls, doors, and drawing symbols.</li>
          <li><b>OCR (Tesseract) + CAD/PDF Parsers (PyMuPDF &amp; ezdxf):</b> Extracts text, layers, blocks, and coordinates.</li>
          <li><b>Rule-Based Engine (Shapely + NumPy):</b> Executes approved QTO formulas deterministically.</li>
        </ul>
      </div>
    </div>
  );
}
