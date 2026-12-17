import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { FolderPlus, ArrowRight } from "lucide-react";
import { api, formatINR } from "@/lib/api";

export default function ProjectsPage() {
  const [projects, setProjects] = useState([]);
  const [form, setForm] = useState({
    code: "",
    name: "",
    client_name: "August Tower",
    location: "Mumbai",
    description: "",
  });
  const [creating, setCreating] = useState(false);
  const [error, setError] = useState("");

  async function load() {
    const data = await api.listProjects();
    setProjects(data);
  }

  useEffect(() => {
    load().catch((e) => setError(e.message));
  }, []);

  async function handleCreate(e) {
    e.preventDefault();
    setError("");
    setCreating(true);
    try {
      await api.createProject(form);
      setForm({ code: "", name: "", client_name: "August Tower", location: "Mumbai", description: "" });
      await load();
    } catch (err) {
      setError(err.message);
    } finally {
      setCreating(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Projects &amp; Drawing Takeoff</h1>
          <p className="text-xs text-slate-400">Create projects, upload construction drawings, and generate audited draft BOQs.</p>
        </div>
      </div>

      <form onSubmit={handleCreate} className="grid gap-3 rounded-xl border border-slate-800 bg-slate-900/70 p-4 md:grid-cols-5">
        <input
          type="text"
          placeholder="Code (e.g. AUG-TWR-02)"
          value={form.code}
          onChange={(e) => setForm({ ...form, code: e.target.value.toUpperCase() })}
          className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
          required
        />
        <input
          type="text"
          placeholder="Project Name"
          value={form.name}
          onChange={(e) => setForm({ ...form, name: e.target.value })}
          className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white md:col-span-2"
          required
        />
        <input
          type="text"
          placeholder="Location"
          value={form.location}
          onChange={(e) => setForm({ ...form, location: e.target.value })}
          className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
        />
        <button
          type="submit"
          disabled={creating}
          className="inline-flex items-center justify-center gap-1.5 rounded-lg bg-amber-500 px-4 py-2 text-xs font-bold text-slate-950 hover:bg-amber-400 disabled:opacity-50"
        >
          <FolderPlus className="h-4 w-4" />
          {creating ? "Creating..." : "Create Project"}
        </button>
      </form>

      {error && <div className="rounded-lg bg-rose-500/15 p-3 text-xs text-rose-300">{error}</div>}

      <div className="grid gap-4 md:grid-cols-2">
        {projects.map((p) => (
          <div key={p.id} className="rounded-xl border border-slate-800 bg-slate-900/70 p-5">
            <div className="flex items-start justify-between gap-3">
              <div>
                <div className="font-mono text-xs text-amber-400">{p.code} • {p.location}</div>
                <h2 className="mt-1 text-lg font-bold text-white">{p.name}</h2>
                <p className="mt-1 text-xs text-slate-400">{p.description || "Automated Quantity Takeoff & BOQ project"}</p>
              </div>
              <Link
                to={`/projects/${p.id}`}
                className="inline-flex items-center gap-1 rounded-lg bg-slate-800 px-3 py-2 text-xs font-semibold text-white hover:bg-slate-700"
              >
                Open <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>
            <div className="mt-4 flex flex-wrap gap-4 border-t border-slate-800 pt-3 text-xs text-slate-300">
              <span>Drawings: <b>{p.drawings_count}</b></span>
              <span>Open Exceptions: <b className="text-amber-300">{p.open_exceptions_count}</b></span>
              {p.latest_boq && (
                <span>
                  Latest BOQ: <b className="text-emerald-400">{formatINR(p.latest_boq.total_amount)}</b> ({p.latest_boq.coverage_pct}% coverage)
                </span>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
