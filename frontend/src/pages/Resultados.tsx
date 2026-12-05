import { Link, useParams } from "react-router-dom";
import { FileText, ChevronRight, ArrowRight, AlertTriangle } from "lucide-react";
import { useTriagem } from "../useTriagem";
import { FonteChip, useFonte } from "../components/Fonte";
import { Semaforo, SituacaoBadge, Voltar } from "../components/ui";
import { fmtData } from "../api";

export default function Resultados() {
  const { id } = useParams();
  const { t, erro } = useTriagem(id);
  const open = useFonte();
  if (erro) return <div className="text-rose-700">{erro}</div>;
  if (!t) return <div className="text-slate-500">Carregando…</div>;
  const avisos = t.gatilhos.filter((g: any) => ["POUCOS-CASOS", "CONFLITO-REGISTROS", "INSUFICIENTE"].includes(g.id));
  return (
    <div>
      <div className="flex justify-between items-center"><Voltar to={t.caso_id ? `/casos/${t.caso_id}` : "/nova"} />
        <button onClick={() => open("relato", t.id)} className="btn-ghost text-xs"><FileText className="w-4 h-4" /> Ver detalhes do caso</button>
      </div>
      <h1 className="text-3xl font-bold mt-6">Resultados da busca</h1>
      <p className="text-slate-700 mt-2">Encontramos {t.casos_semelhantes.length} casos semelhantes{t.caso_id && <> ao caso #{t.caso_id}</>}:</p>
      <div className="mt-2 text-sm text-slate-500 italic">“{t.campos.resumo}”</div>
      {avisos.map((g: any) => (
        <div key={g.id} className="mt-3 rounded-xl border border-amber-200 bg-amber-50 p-3 text-sm flex gap-2"><AlertTriangle className="w-4 h-4 text-amber-600 mt-0.5 shrink-0" />
          <div>{g.mensagem}<div className="mt-1 flex gap-1 flex-wrap">{(g.casos || []).map((c: string) => <FonteChip key={c} id={`caso:${c}`} />)}</div></div></div>
      ))}
      <div className="space-y-4 mt-5">
        {t.casos_semelhantes.map((c: any) => (
          <div role="button" key={c.id} onClick={() => open(c.fonte)} className="cursor-pointer card w-full text-left p-5 flex gap-4 hover:border-brand-200">
            <span className="w-11 h-11 rounded-full bg-brand-50 text-brand-600 grid place-items-center shrink-0"><FileText className="w-5 h-5" /></span>
            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-2 flex-wrap"><span className="font-semibold">Caso #{c.id}</span><SituacaoBadge situacao={c.situacao} resultado={c.resultado} rotulo={c.resultado_rotulo} /></div>
              <div className="text-sm text-slate-600">{c.titulo}</div>
              <div className="text-[13px] text-slate-500 mt-1">{c.resumo}</div>
              <div className="mt-3 text-xs"><div className="font-semibold text-slate-600 mb-1">Por que foi recuperado</div>
                <ul className="flex flex-wrap gap-1.5">{c.motivos.map((m: string) => <li key={m} className="text-emerald-700 bg-emerald-50 rounded px-1.5 py-0.5">✓ {m}</li>)}
                  {c.diverge.map((m: string) => <li key={m} className="text-amber-700 bg-amber-50 rounded px-1.5 py-0.5">≠ {m}</li>)}</ul></div>
              <div className="mt-3 grid sm:grid-cols-2 gap-x-4 text-xs text-slate-500">
                <div><b>Encaminhamento:</b> {c.encaminhamento || "—"}</div>
                <div><b>Responsáveis:</b> {c.responsaveis.map((r: any) => `${r.nome} (${r.papel.toLowerCase()})`).join(", ")}</div>
                <div className="sm:col-span-2"><b>Fonte do dado:</b> {c.registro?.sistema} · {c.registro?.registro} · {fmtData(c.registro?.data_registro)}</div>
              </div>
              <div className="flex flex-wrap gap-2 mt-3 items-center">
                {c.tags.map((g: string) => <span key={g} className="chip">{g}</span>)}
                <span className="ml-auto text-xs text-slate-400">índice de semelhança {Math.round(c.similaridade * 100)}%</span>
              </div>
            </div>
            <ChevronRight className="w-5 h-5 text-slate-400 self-center" />
          </div>
        ))}
      </div>
      <div className="mt-6 flex items-center justify-between gap-4 flex-wrap">
        <Semaforo s={t.semaforo} />
        <Link to={`/triagem/${t.id}/orientacao`} className="btn">Ver orientação recomendada <ArrowRight className="w-4 h-4" /></Link>
      </div>
    </div>
  );
}
