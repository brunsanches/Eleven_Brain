import { Link, useParams } from "react-router-dom";
import { FileText, ChevronRight, ArrowRight } from "lucide-react";
import { useTriagem } from "../useTriagem";
import { useFonte } from "../components/Fonte";
import { Semaforo, Voltar } from "../components/ui";

const RES: Record<string, string> = { procedente: "text-emerald-700", favoravel_ao_assistido: "text-emerald-700", acordo_homologado: "text-emerald-700",
  parcialmente_procedente: "text-amber-700", improcedente: "text-rose-700", desfavoravel_ao_assistido: "text-rose-700", extinto_sem_merito: "text-slate-600" };

export default function Resultados() {
  const { id } = useParams();
  const { t, erro } = useTriagem(id);
  const open = useFonte();
  if (erro) return <div className="text-rose-700">{erro}</div>;
  if (!t) return <div className="text-slate-500">Carregando…</div>;
  return (
    <div>
      <div className="flex justify-between items-center"><Voltar to="/nova" />
        <button onClick={() => open("relato", t.id)} className="btn-ghost text-xs"><FileText className="w-4 h-4" /> Ver detalhes do caso</button>
      </div>
      <h1 className="text-3xl font-bold mt-6">Resultados da busca</h1>
      <p className="text-slate-700 mt-2">Encontramos {t.casos_semelhantes.length} casos semelhantes ao seu caso:</p>
      <div className="mt-3 text-sm text-slate-500 italic">“{t.campos.resumo}”</div>
      <div className="space-y-4 mt-5">
        {t.casos_semelhantes.map((c: any) => (
          <div role="button" key={c.id} onClick={() => open(c.fonte)} className="cursor-pointer card w-full text-left p-5 flex gap-4 hover:border-brand-200">
            <span className="w-11 h-11 rounded-full bg-brand-50 text-brand-600 grid place-items-center shrink-0"><FileText className="w-5 h-5" /></span>
            <div className="flex-1">
              <div className="flex items-center gap-2"><span className="font-semibold">{c.origem === "publico" ? `Processo ${c.id}` : `Caso #${c.id}`}</span>
                <span className={`text-[10px] uppercase tracking-wide rounded px-1.5 py-0.5 font-semibold ${c.origem === "publico" ? "bg-sky-50 text-sky-700" : "bg-amber-100 text-amber-800"}`}>{c.origem === "publico" ? "Público · TJSP" : "Fictício"}</span></div>
              <div className="text-sm text-slate-600">{c.titulo}</div>
              <div className="mt-2 text-[13px] bg-slate-50 rounded-lg px-3 py-2"><span className={`font-semibold mr-1 ${RES[c.decisao.resultado] || "text-slate-700"}`}>Decisão: {c.decisao.rotulo}.</span><span className="text-slate-600">{c.decisao.resumo}</span>
                {c.magistrado && <div className="text-[11px] text-slate-400 mt-1">{c.vara} · {c.magistrado}</div>}</div>
              <div className="flex flex-wrap gap-2 mt-3 items-center">
                {c.tags.map((g: string) => <span key={g} className="chip">{g}</span>)}
                {c.coincide.slice(0, 4).map((x: string) => <span key={x} className="text-[11px] text-emerald-700 bg-emerald-50 rounded px-1.5 py-0.5">= {x}</span>)}
                {c.diverge.slice(0, 2).map((x: string) => <span key={x} className="text-[11px] text-amber-700 bg-amber-50 rounded px-1.5 py-0.5">≠ {x}</span>)}
                <span className="ml-auto text-xs font-semibold text-emerald-700 bg-emerald-50 rounded-md px-2 py-1">{Math.round(c.similaridade * 100)}% de similaridade</span>
              </div>
            </div>
            <ChevronRight className="w-5 h-5 text-slate-400 self-center" />
          </div>
        ))}
      </div>
      <div className="mt-6 flex items-center justify-between gap-4">
        <Semaforo s={t.semaforo} />
        <Link to={`/triagem/${t.id}/orientacao`} className="btn">Ver orientação recomendada <ArrowRight className="w-4 h-4" /></Link>
      </div>
    </div>
  );
}
