import { useEffect, useState } from "react";
import { BookOpen, FileText, Upload, RotateCcw } from "lucide-react";
import { api, fmtData } from "../api";
import { useFonte } from "../components/Fonte";
import { Simulado } from "../components/ui";
import { useUsuario } from "../usuario";

const ST: Record<string, string> = { vigente: "bg-emerald-50 text-emerald-700", revogada: "bg-slate-100 text-slate-500", rascunho: "bg-amber-50 text-amber-700" };

export default function Base() {
  const [ori, setOri] = useState<any[]>([]);
  const [casos, setCasos] = useState<any[]>([]);
  const open = useFonte();
  const { pode } = useUsuario();
  const [erro, setErro] = useState("");
  const pub = (f: () => Promise<any>) => f().then(setOri).catch((e) => setErro(e.message));
  useEffect(() => { api.orientacoes().then(setOri); api.casos().then(setCasos); }, []);
  const st = (o: any) => (o.status === "rascunho" ? "rascunho" : o.revogada_em ? "revogada" : "vigente");
  return (
    <div>
      <div className="flex items-center gap-3"><h1 className="text-3xl font-bold">Base de conhecimento</h1><Simulado /></div>
      <p className="text-slate-700 mt-2">Fontes que o cérebro consulta: orientações internas versionadas e atendimentos anteriores.</p>
      <div className="flex items-center justify-between mt-8"><h2 className="font-semibold text-lg flex items-center gap-2"><BookOpen className="w-5 h-5" /> Orientações internas</h2>
        <button disabled={!pode("publicar_orientacao")} onClick={() => pub(api.resetar)} className="btn-ghost text-xs disabled:opacity-40"><RotateCcw className="w-3.5 h-3.5" /> Restaurar estado da demo</button></div>
      {erro && <div className="mt-3 text-sm text-rose-700 bg-rose-50 rounded-lg p-3">{erro}</div>}
      <div className="card mt-3 divide-y">
        {ori.filter((o) => o.id !== "OI-GERAL").concat(ori.filter((o) => o.id === "OI-GERAL")).map((o) => (
          <div key={o.id + o.versao} className="p-4 flex items-center gap-4">
            <button onClick={() => open(`orientacao:${o.id}@${o.versao}`)} className="flex-1 text-left">
              <div className="font-medium text-sm">{o.id} <span className="text-slate-500">{o.versao}</span> — {o.titulo}</div>
              <div className="text-xs text-slate-500 mt-0.5">{o.vigente_desde ? `Vigente desde ${fmtData(o.vigente_desde)}` : "Não publicada"}{o.revogada_em && ` · revogada em ${fmtData(o.revogada_em)}`}</div>
            </button>
            <span className={`text-xs rounded-md px-2 py-1 font-medium ${ST[st(o)]}`}>{st(o)}</span>
            {o.status === "rascunho" && <button disabled={!pode("publicar_orientacao")} title={pode("publicar_orientacao") ? "" : "Seu perfil não pode publicar orientações"} onClick={() => pub(() => api.publicar(o.id, o.versao))} className="btn text-xs py-1.5"><Upload className="w-3.5 h-3.5" /> Publicar</button>}
          </div>
        ))}
      </div>
      <h2 className="font-semibold text-lg flex items-center gap-2 mt-8"><FileText className="w-5 h-5" /> Atendimentos e decisões anteriores ({casos.length})</h2>
      <p className="text-xs text-slate-500 mt-1">{casos.filter((c) => c.origem === "publico").length} sentenças públicas do TJSP com atuação do DJ (partes anonimizadas) + {casos.filter((c) => c.origem !== "publico").length} casos fictícios de demonstração.</p>
      <div className="card mt-3 divide-y">
        {casos.map((c) => (
          <button key={c.id} onClick={() => open(`caso:${c.id}`)} className="w-full text-left p-4 flex items-center gap-4 hover:bg-slate-50">
            <div className="flex-1"><div className="font-medium text-sm">{c.origem === "publico" ? `Processo ${c.id}` : `Caso #${c.id}`} — {c.titulo}</div>
              <div className="text-xs text-slate-500">{c.area} · {c.tema || c.tipo_demanda} · lado do DJ: {c.polo_assistido} · {fmtData(c.data)}{c.retornos != null && ` · ${c.retornos} retorno(s)`}</div></div>
            <span className={`text-[10px] uppercase rounded px-1.5 py-0.5 font-semibold ${c.origem === "publico" ? "bg-sky-50 text-sky-700" : "bg-amber-100 text-amber-800"}`}>{c.origem === "publico" ? "Público" : "Fictício"}</span>
            <span className="chip">{c.status}</span>
          </button>
        ))}
      </div>
    </div>
  );
}
