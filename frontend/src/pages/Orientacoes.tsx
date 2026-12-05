import { useEffect, useState } from "react";
import { BookOpen, Upload, RotateCcw } from "lucide-react";
import { api, fmtData } from "../api";
import { useFonte } from "../components/Fonte";
import { Simulado } from "../components/ui";
import { useAuth } from "../auth";

const ST: Record<string, string> = { vigente: "bg-emerald-50 text-emerald-700", revogada: "bg-slate-100 text-slate-500", rascunho: "bg-amber-50 text-amber-700" };

export default function Orientacoes() {
  const [ori, setOri] = useState<any[]>([]);
  const [erro, setErro] = useState("");
  const open = useFonte();
  const { pode } = useAuth();
  const pub = (f: () => Promise<any>) => f().then(setOri).catch((e) => setErro(e.message));
  useEffect(() => { api.orientacoes().then(setOri); }, []);
  const st = (o: any) => (o.status === "rascunho" ? "rascunho" : o.revogada_em ? "revogada" : "vigente");
  return (
    <div>
      <div className="flex items-center gap-3"><h1 className="text-3xl font-bold">Orientações internas</h1><Simulado /></div>
      <p className="text-slate-700 mt-2">Orientações simuladas do DJ, versionadas. Só a versão vigente na data da triagem é aplicada.</p>
      <div className="flex items-center justify-between mt-8"><h2 className="font-semibold text-lg flex items-center gap-2"><BookOpen className="w-5 h-5" /> Versões</h2>
        <button disabled={!pode("publicar_orientacao")} onClick={() => pub(api.resetar)} className="btn-ghost text-xs disabled:opacity-40"><RotateCcw className="w-3.5 h-3.5" /> Restaurar estado da demo</button></div>
      {erro && <div className="mt-3 text-sm text-rose-700 bg-rose-50 rounded-lg p-3">{erro}</div>}
      <div className="card mt-3 divide-y">
        {ori.map((o) => (
          <div key={o.id + o.versao} className="p-4 flex items-center gap-4 flex-wrap">
            <button onClick={() => open(`orientacao:${o.id}@${o.versao}`)} className="flex-1 text-left min-w-[220px]">
              <div className="font-medium text-sm">{o.id} <span className="text-slate-500">{o.versao}</span> — {o.titulo}</div>
              <div className="text-xs text-slate-500 mt-0.5">{o.vigente_desde ? `Vigente desde ${fmtData(o.vigente_desde)}` : "Não publicada"}{o.revogada_em && ` · revogada em ${fmtData(o.revogada_em)}`}</div>
            </button>
            <span className={`text-xs rounded-md px-2 py-1 font-medium ${ST[st(o)]}`}>{st(o)}</span>
            {o.status === "rascunho" && <button disabled={!pode("publicar_orientacao")} title={pode("publicar_orientacao") ? "" : "Seu perfil não pode publicar orientações"} onClick={() => pub(() => api.publicar(o.id, o.versao))} className="btn text-xs py-1.5"><Upload className="w-3.5 h-3.5" /> Publicar</button>}
          </div>
        ))}
      </div>
    </div>
  );
}
