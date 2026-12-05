import { Link, useParams } from "react-router-dom";
import { FileText, Info, ArrowRight, CheckCircle2, Lightbulb, PlusCircle, MinusCircle } from "lucide-react";
import { useTriagem } from "../useTriagem";
import { FonteChip } from "../components/Fonte";
import { Semaforo, Voltar } from "../components/ui";

const ROT: Record<string, string> = {
  orientacao: "Orientação aplicada", documento_novo: "Novo documento", documento_status: "Documento", documento_removido: "Documento removido",
  passo_novo: "Novo passo", passo_removido: "Passo removido", alerta_novo: "Novo alerta", alerta_removido: "Alerta removido", semaforo: "Semáforo",
};

export default function Atualizada() {
  const { id } = useParams();
  const { t, erro } = useTriagem(id);
  if (erro) return <div className="text-rose-700">{erro}</div>;
  if (!t) return <div className="text-slate-500">Carregando…</div>;
  const a = t.anterior || { proximos_passos: [], gatilhos: [], checklist: [] };
  const mud = t.mudancas || [];
  return (
    <div>
      <div className="flex justify-between items-center"><Voltar to={`/triagem/${t.anterior_id}/orientacao`} />
        <Link to="/nova" className="btn-ghost text-xs"><FileText className="w-4 h-4" /> Nova busca</Link></div>
      <h1 className="text-3xl font-bold mt-6">Busca atualizada</h1>
      <p className="text-slate-700 mt-2">Com a informação adicional, a recomendação foi {mud.length ? "ajustada" : "mantida"}.</p>
      <div className="mt-5 rounded-xl bg-brand-50 border border-brand-100 p-4 flex items-center gap-3 text-sm">
        <Info className="w-5 h-5 text-brand-600" /> Você adicionou: <b>“{t.informacao_adicional}”</b>
      </div>
      <div className="grid grid-cols-2 gap-0 mt-5 card overflow-hidden">
        <div className="p-5 border-r border-slate-200">
          <div className="flex items-center justify-between"><h3 className="font-semibold">Antes</h3><Semaforo s={a.semaforo} compact /></div>
          <div className="text-xs text-slate-500 mt-1">{a.orientacao ? `${a.orientacao.id} ${a.orientacao.versao}` : "Sem orientação"}</div>
          <ul className="mt-3 space-y-2 text-sm list-disc pl-5 text-slate-700">
            {a.proximos_passos.map((p: any) => <li key={p.id + p.texto}>{p.texto}</li>)}
            {a.gatilhos.map((g: any) => <li key={g.id} className="text-rose-700">{g.mensagem}</li>)}
          </ul>
        </div>
        <div className="p-5 relative">
          <ArrowRight className="w-6 h-6 text-brand-600 absolute -left-3 top-1/2 bg-white rounded-full" />
          <div className="flex items-center justify-between"><h3 className="font-semibold">Agora</h3><Semaforo s={t.semaforo} compact /></div>
          <div className="text-xs text-slate-500 mt-1">{t.orientacao ? `${t.orientacao.id} ${t.orientacao.versao}` : "Sem orientação"}</div>
          <ul className="mt-3 space-y-2 text-sm">
            {mud.filter((m: any) => m.tipo !== "semaforo").map((m: any, i: number) => (
              <li key={i} className="flex gap-2">
                {m.tipo.endsWith("removido") ? <MinusCircle className="w-4 h-4 text-slate-400 shrink-0 mt-0.5" /> : m.tipo.startsWith("alerta") ? <PlusCircle className="w-4 h-4 text-rose-500 shrink-0 mt-0.5" /> : <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0 mt-0.5" />}
                <div><span className="text-xs text-slate-500">{ROT[m.tipo]}: </span><span className={m.tipo.endsWith("removido") ? "line-through text-slate-400" : ""}>{m.agora || m.antes}</span>
                  {m.fonte && <div className="mt-1"><FonteChip id={m.fonte} /></div>}</div>
              </li>
            ))}
            {!mud.length && <li className="text-slate-500">Nenhuma mudança: a informação não altera a orientação vigente.</li>}
          </ul>
        </div>
      </div>
      <div className="mt-5 rounded-xl bg-brand-50 border border-brand-100 p-5 flex gap-3">
        <Lightbulb className="w-6 h-6 text-brand-600 shrink-0" />
        <div><div className="font-semibold">Por que mudou?</div>
          <p className="text-sm text-slate-700 mt-1">{t.redacao.por_que_mudou || t.redacao.recomendacao}</p>
          <div className="mt-2 flex flex-wrap gap-1.5">{[...new Set(mud.map((m: any) => m.fonte).filter(Boolean))].map((f: any) => <FonteChip key={f} id={f} />)}</div></div>
      </div>
      <div className="flex justify-end mt-6"><Link to={`/triagem/${t.id}/orientacao`} className="btn">Ver orientação completa <ArrowRight className="w-4 h-4" /></Link></div>
    </div>
  );
}
