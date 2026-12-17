import { Link, useLocation } from "react-router-dom";
import { Building2, Calculator, Database, FolderKanban, Map, ShieldCheck } from "lucide-react";

const NAV_ITEMS = [
  { href: "/", label: "Overview", icon: Building2 },
  { href: "/projects", label: "Projects & Takeoff", icon: FolderKanban },
  { href: "/rates", label: "Rate Master", icon: Database },
  { href: "/rules", label: "QTO Rules & RAG", icon: Calculator },
  { href: "/roadmap", label: "Pilot & Evaluation", icon: Map },
];

export default function Navbar() {
  const { pathname } = useLocation();

  return (
    <header className="sticky top-0 z-40 border-b border-slate-800 bg-slate-950/90 backdrop-blur">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3">
        <Link to="/" className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-amber-500/15 text-amber-400 ring-1 ring-amber-500/40">
            <ShieldCheck className="h-5 w-5" />
          </div>
          <div>
            <div className="text-xs font-semibold tracking-wider text-amber-400 uppercase">
              August Tower / BOQ Engineering
            </div>
            <div className="text-sm font-bold text-slate-100">
              AI-Powered Automated BOQ
            </div>
          </div>
        </Link>

        <nav className="flex flex-wrap items-center gap-1">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active =
              item.href === "/" ? pathname === "/" : pathname.startsWith(item.href);
            return (
              <Link
                key={item.href}
                to={item.href}
                className={`flex items-center gap-1.5 rounded-lg px-3 py-2 text-xs font-medium transition ${
                  active
                    ? "bg-amber-500/15 text-amber-300 ring-1 ring-amber-500/40"
                    : "text-slate-300 hover:bg-slate-800/80 hover:text-white"
                }`}
              >
                <Icon className="h-3.5 w-3.5" />
                {item.label}
              </Link>
            );
          })}
        </nav>
      </div>
    </header>
  );
}
