import { Link } from "react-router-dom";
import { useUsuario } from "../usuario";
import { Zap, ArrowRight, Search, ListChecks, BookOpen, Bell, Scale } from "lucide-react";

export default function Inicio() {
  const { eu } = useUsuario();
  return (
    <div className="relative">
      <div className="flex justify-end"><Bell className="w-5 h-5 text-slate-600" /></div>
      <h1 className="text-4xl font-bold mt-2">Olá, {(eu?.nome || "").replace("Dra. ", "").split(" ")[0]}!</h1>
      <p className="text-lg text-slate-700 mt-2">Como podemos ajudar na triagem<br />de um novo caso hoje?</p>
      <div className="card mt-8 p-6 flex items-center gap-6 bg-gradient-to-br from-white to-brand-50/60">
        <Zap className="w-7 h-7 text-brand-600 self-start mt-1" />
        <div className="flex-1">
          <h2 className="text-lg font-semibold">Nova demanda</h2>
          <p className="text-sm text-slate-600 mt-1 max-w-sm">Descreva o caso e receba orientações com base em casos anteriores e nas orientações internas vigentes do DJ.</p>
          <Link to="/nova" className="btn mt-4">Começar <ArrowRight className="w-4 h-4" /></Link>
        </div>
        <div className="w-40 h-40 rounded-full bg-brand-100/70 grid place-items-center"><Scale className="w-24 h-24 text-[#2e2a5c]" strokeWidth={1.3} /></div>
      </div>
      <h3 className="font-semibold mt-10 mb-3">Acesso rápido</h3>
      <div className="grid grid-cols-3 gap-4">
        {[{ to: "/nova", icon: Search, t: "Buscar casos similares" }, { to: "/base", icon: ListChecks, t: "Ver checklist de documentos" }, { to: "/base", icon: BookOpen, t: "Consultar orientações" }].map((x) => (
          <Link key={x.t} to={x.to} className="card p-5 flex flex-col items-center gap-2 text-center text-sm text-slate-700 hover:border-brand-200">
            <x.icon className="w-5 h-5 text-slate-700" />{x.t}
          </Link>
        ))}
      </div>
    </div>
  );
}
