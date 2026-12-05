import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Zap, ArrowRight, Scale, FolderOpen, Hourglass, CheckCircle2, FileWarning } from "lucide-react";
import { api, fmtData } from "../api";
import { useAuth } from "../auth";
import { SituacaoBadge } from "../components/ui";

export default function Inicio() {
  const { eu, modoIa } = useAuth();
  const [p, setP] = useState<any>(null);
  useEffect(() => { api.painel().then(setP); }, []);
  const cards = p ? [
    { l: "Casos cadastrados", v: p.total, i: FolderOpen }, { l: "Em análise", v: p.em_analise, i: Hourglass },
    { l: "Concluídos", v: p.concluidos, i: CheckCircle2 }, { l: "Documentos pendentes", v: p.pendencias, i: FileWarning }] : [];
  return (
    <div>
      <h1 className="text-4xl font-bold">Olá, {(eu?.nome || "").replace("Dra. ", "").split(" ")[0]}!</h1>
      <p className="text-lg text-slate-700 mt-2">Como podemos ajudar na triagem de um novo caso hoje?</p>
      <div className="card mt-6 p-6 flex items-center gap-6 bg-gradient-to-br from-white to-brand-50/60">
        <Zap className="w-7 h-7 text-brand-600 self-start mt-1" />
        <div className="flex-1">
          <h2 className="text-lg font-semibold">Nova demanda</h2>
          <p className="text-sm text-slate-600 mt-1 max-w-sm">Cadastre o caso e receba casos semelhantes, pendências e próximos passos — sempre com a fonte.</p>
          <Link to="/nova" className="btn mt-4">Começar <ArrowRight className="w-4 h-4" /></Link>
        </div>
        <div className="hidden sm:grid w-36 h-36 rounded-full bg-brand-100/70 place-items-center"><Scale className="w-20 h-20 text-[#2e2a5c]" strokeWidth={1.3} /></div>
      </div>
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mt-6">
        {cards.map((c) => (
          <div key={c.l} className="card p-4"><c.i className="w-4 h-4 text-brand-600" /><div className="text-2xl font-bold mt-2">{c.v}</div><div className="text-xs text-slate-500">{c.l}</div></div>
        ))}
      </div>
      <div className="flex items-center justify-between mt-8 mb-3"><h3 className="font-semibold">Demandas recentes</h3><Link to="/historico" className="text-sm text-brand-600">Ver histórico →</Link></div>
      <div className="card divide-y">
        {p?.recentes.map((c: any) => (
          <Link key={c.id} to={`/casos/${c.id}`} className="p-4 flex items-center gap-3 hover:bg-slate-50">
            <div className="flex-1 min-w-0"><div className="font-medium text-sm truncate">#{c.id} — {c.titulo}</div>
              <div className="text-xs text-slate-500">{c.area} · {c.tipo_rotulo} · {fmtData(c.data)} · {c.responsaveis.map((r: any) => r.nome).join(", ")}</div></div>
            <SituacaoBadge situacao={c.situacao} resultado={c.resultado} rotulo={c.resultado_rotulo} />
          </Link>
        ))}
      </div>
      <div className="text-[11px] text-slate-400 mt-4">IA: {modoIa}</div>
    </div>
  );
}
