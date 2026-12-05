import { ArrowLeft } from "lucide-react";
import { useNavigate } from "react-router-dom";

export function Voltar({ to }: { to?: string }) {
  const nav = useNavigate();
  return (
    <button onClick={() => (to ? nav(to) : nav(-1))} className="no-print flex items-center gap-2 text-sm text-slate-600 hover:text-slate-900">
      <ArrowLeft className="w-4 h-4" /> Voltar
    </button>
  );
}

const SEM: Record<string, { cls: string; titulo: string; texto: string }> = {
  verde: { cls: "bg-emerald-50 border-emerald-200 text-emerald-800", titulo: "Triagem completa", texto: "Nenhuma lacuna crítica encontrada." },
  amarelo: { cls: "bg-amber-50 border-amber-200 text-amber-800", titulo: "Faltam informações", texto: "Solicite os itens pendentes antes de seguir." },
  vermelho: { cls: "bg-rose-50 border-rose-200 text-rose-800", titulo: "Revisão humana obrigatória", texto: "Encaminhe ao orientador antes de qualquer providência." },
};
const DOT: Record<string, string> = { verde: "bg-emerald-500", amarelo: "bg-amber-400", vermelho: "bg-rose-500" };

export function Semaforo({ s, compact }: { s: string; compact?: boolean }) {
  const c = SEM[s];
  if (compact) return <span className={`inline-flex items-center gap-1.5 text-xs font-medium rounded-md border px-2 py-0.5 ${c.cls}`}><span className={`w-2 h-2 rounded-full ${DOT[s]}`} />{c.titulo}</span>;
  return (
    <div className={`flex items-center gap-3 rounded-xl border px-4 py-3 ${c.cls}`}>
      <span className={`w-3 h-3 rounded-full ${DOT[s]}`} />
      <div><div className="font-semibold text-sm">{c.titulo}</div><div className="text-xs opacity-80">{c.texto}</div></div>
    </div>
  );
}

export function Simulado() {
  return <span className="text-[10px] uppercase tracking-wide bg-amber-100 text-amber-800 rounded px-1.5 py-0.5 font-semibold">Dados fictícios</span>;
}

const RES: Record<string, string> = { favoravel: "bg-emerald-50 text-emerald-700", parcialmente_favoravel: "bg-lime-50 text-lime-700",
  desfavoravel: "bg-rose-50 text-rose-700", acordo: "bg-sky-50 text-sky-700", indeterminado: "bg-slate-100 text-slate-500" };
export function SituacaoBadge({ situacao, resultado, rotulo }: { situacao: string; resultado?: string | null; rotulo?: string }) {
  if (situacao !== "Concluído") return <span className="text-[11px] font-medium rounded-md px-2 py-0.5 bg-amber-50 text-amber-700 border border-amber-200">{situacao}</span>;
  return <span className={`text-[11px] font-medium rounded-md px-2 py-0.5 ${RES[resultado || "indeterminado"]}`}>Concluído · {rotulo || resultado}</span>;
}
