import { useEffect, useState } from "react";
import { api } from "./api";

export function useTriagem(id?: string) {
  const [t, setT] = useState<any>(null);
  const [erro, setErro] = useState("");
  useEffect(() => {
    if (!id) return;
    setT(null);
    api.getTriagem(id).then(setT).catch((e) => setErro(e.message));
  }, [id]);
  return { t, erro };
}
