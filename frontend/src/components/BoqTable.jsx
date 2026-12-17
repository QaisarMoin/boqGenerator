import { useState } from "react";
import { FileSearch } from "lucide-react";
import { formatINR } from "@/lib/api";

export default function BoqTable({ items }) {
  const [selectedItem, setSelectedItem] = useState(null);

  return (
    <div className="space-y-4">
      <div className="overflow-x-auto rounded-xl border border-slate-800 bg-slate-900/70">
        <table className="w-full text-left text-xs">
          <thead className="border-b border-slate-800 bg-slate-950/80 text-slate-400 uppercase">
            <tr>
              <th className="px-3 py-3">Code</th>
              <th className="px-3 py-3">Work Item / Description</th>
              <th className="px-3 py-3">Unit</th>
              <th className="px-3 py-3 text-right">Net Qty</th>
              <th className="px-3 py-3 text-right">Wastage</th>
              <th className="px-3 py-3 text-right">Purchase Qty</th>
              <th className="px-3 py-3 text-right">Rate</th>
              <th className="px-3 py-3 text-right">Amount</th>
              <th className="px-3 py-3">Source</th>
              <th className="px-3 py-3">Audit</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/80">
            {items.map((item) => (
              <tr
                key={item.id}
                onClick={() => setSelectedItem(item)}
                className={`cursor-pointer transition hover:bg-slate-800/50 ${
                  selectedItem?.id === item.id ? "bg-amber-500/10" : ""
                }`}
              >
                <td className="px-3 py-2.5 font-mono font-semibold text-amber-300">
                  {item.material_code}
                </td>
                <td className="px-3 py-2.5">
                  <div className="font-medium text-white">{item.description}</div>
                  <div className="text-[11px] text-slate-400">{item.formula_used}</div>
                </td>
                <td className="px-3 py-2.5 text-slate-300">{item.unit}</td>
                <td className="px-3 py-2.5 text-right font-mono text-slate-200">
                  {item.net_qty.toFixed(2)}
                </td>
                <td className="px-3 py-2.5 text-right text-slate-400">
                  {item.wastage_pct}% ({item.wastage_qty.toFixed(2)})
                </td>
                <td className="px-3 py-2.5 text-right font-mono font-semibold text-white">
                  {item.purchase_qty.toFixed(2)}
                </td>
                <td className="px-3 py-2.5 text-right font-mono text-slate-300">
                  {item.rate_snapshot > 0 ? formatINR(item.rate_snapshot) : "Unmapped"}
                  <div className="text-[10px] text-slate-500">
                    {item.rate_version} • {item.rate_basis}
                  </div>
                </td>
                <td className="px-3 py-2.5 text-right font-mono font-semibold text-emerald-400">
                  {formatINR(item.amount)}
                </td>
                <td className="px-3 py-2.5 text-slate-400">
                  {item.source_drawing_number} P{item.source_page}
                </td>
                <td className="px-3 py-2.5">
                  <span
                    className={`inline-flex items-center gap-1 rounded px-2 py-0.5 text-[10px] font-semibold ${
                      item.status === "calculated"
                        ? "bg-emerald-500/15 text-emerald-300"
                        : "bg-rose-500/15 text-rose-300"
                    }`}
                  >
                    <FileSearch className="h-3 w-3" /> {item.status}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {selectedItem && (
        <div className="rounded-xl border border-amber-500/30 bg-slate-900/90 p-4 text-xs">
          <div className="mb-2 font-semibold text-amber-300">
            Auditability &amp; Source Evidence — {selectedItem.material_code} ({selectedItem.audit_metadata?.element_code})
          </div>
          <div className="grid gap-3 md:grid-cols-3 text-slate-300">
            <div>
              <span className="text-slate-400">Source Drawing:</span> {selectedItem.source_drawing_number} (Page {selectedItem.source_page})
              <br />
              <span className="text-slate-400">CAD/PDF Ref:</span> {selectedItem.audit_metadata?.cad_entity_ref || "N/A"}
            </div>
            <div>
              <span className="text-slate-400">Extraction Method:</span> {selectedItem.audit_metadata?.extraction_method}
              <br />
              <span className="text-slate-400">Formula Used:</span> {selectedItem.formula_used}
            </div>
            <div>
              <span className="text-slate-400">Inputs JSON:</span>
              <pre className="mt-1 rounded bg-slate-950 p-2 text-[10px] text-slate-300">
                {JSON.stringify(selectedItem.audit_metadata?.inputs || {}, null, 2)}
              </pre>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
