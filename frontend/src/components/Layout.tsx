import { NavLink, Outlet, useLocation } from "react-router-dom";
import { Home, Clock, History, BookOpen, Scale, Settings } from "lucide-react";
import { useUsuario } from "../usuario";

const items = [
  { to: "/", label: "Início", icon: Home, match: (p: string) => p === "/" },
  { to: "/nova", label: "Nova demanda", icon: Clock, match: (p: string) => p.startsWith("/nova") || p.startsWith("/triagem") },
  { to: "/historico", label: "Histórico", icon: History, match: (p: string) => p.startsWith("/historico") },
  { to: "/base", label: "Base de conhecimento", icon: BookOpen, match: (p: string) => p.startsWith("/base") },
  { to: "/gestao", label: "Gestão", icon: Settings, match: (p: string) => p.startsWith("/gestao") },
];

export default function Layout() {
  const { pathname } = useLocation();
  const { eu, usuarios, trocar } = useUsuario();
  const ini = (n?: string) => (n || "?").replace("Dra. ", "").split(" ").map((x) => x[0]).slice(0, 2).join("").toUpperCase();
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
          <div className="text-[10px] text-white/40 mb-3 leading-snug">Casos fictícios e sentenças públicas do TJSP (anonimizadas). Apoio à triagem — não substitui a análise do orientador.</div>
          <div className="flex items-center gap-2 text-xs text-white/80">
            <span className="w-7 h-7 rounded-full bg-white/15 grid place-items-center text-[10px] font-semibold shrink-0">{ini(eu?.nome)}</span>
            <div className="min-w-0 flex-1">
              <select value={eu?.id || ""} onChange={(e) => trocar(e.target.value)} className="bg-transparent text-white/90 text-xs w-full outline-none cursor-pointer">
                {usuarios.map((u) => <option key={u.id} value={u.id} className="text-slate-900">{u.nome}</option>)}
              </select>
              <div className="text-[10px] text-white/45 truncate">{eu?.perfil}</div>
            </div>
          </div>
        </div>
      </aside>
      <main className="flex-1 ml-56 min-h-screen">
        <div className="max-w-4xl mx-auto px-10 py-8"><Outlet /></div>
      </main>
    </div>
  );
}
