import { NavLink, Outlet, useLocation } from "react-router-dom";
import { Home, Clock, History, BookOpen, Scale, ChevronDown } from "lucide-react";

const items = [
  { to: "/", label: "Início", icon: Home, match: (p: string) => p === "/" },
  { to: "/nova", label: "Nova demanda", icon: Clock, match: (p: string) => p.startsWith("/nova") || p.startsWith("/triagem") },
  { to: "/historico", label: "Histórico", icon: History, match: (p: string) => p.startsWith("/historico") },
  { to: "/base", label: "Base de conhecimento", icon: BookOpen, match: (p: string) => p.startsWith("/base") },
];

export default function Layout() {
  const { pathname } = useLocation();
  return (
    <div className="min-h-screen flex">
      <aside className="w-56 shrink-0 bg-side text-white flex flex-col fixed inset-y-0">
        <div className="flex flex-col items-center pt-7 pb-8 gap-2">
          <Scale className="w-9 h-9" strokeWidth={1.5} />
          <div className="font-semibold">XI de Agosto</div>
          <div className="text-[11px] text-white/50 -mt-1">Eleven Brain</div>
        </div>
        <nav className="px-3 space-y-1">
          {items.map((it) => (
            <NavLink key={it.to} to={it.to}
              className={`flex items-center gap-2.5 rounded-lg px-3 py-2 text-[13px] ${it.match(pathname) ? "bg-brand-600/90 text-white" : "text-white/80 hover:bg-side-item"}`}>
              <it.icon className="w-4 h-4" /> {it.label}
            </NavLink>
          ))}
        </nav>
        <div className="mt-auto p-4">
          <div className="text-[10px] text-white/40 mb-3 leading-snug">Dados fictícios. Apoio à triagem — não substitui a análise do orientador.</div>
          <div className="flex items-center gap-2 text-xs text-white/80">
            <span className="w-7 h-7 rounded-full bg-white/15 grid place-items-center text-[10px] font-semibold">LB</span>
            Lucas Bezerra <ChevronDown className="w-3 h-3" />
          </div>
        </div>
      </aside>
      <main className="flex-1 ml-56 min-h-screen">
        <div className="max-w-4xl mx-auto px-10 py-8"><Outlet /></div>
      </main>
    </div>
  );
}
