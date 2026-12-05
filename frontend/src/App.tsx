import { Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import { FonteProvider } from "./components/Fonte";
import Inicio from "./pages/Inicio";
import NovaDemanda from "./pages/NovaDemanda";
import Resultados from "./pages/Resultados";
import Orientacao from "./pages/Orientacao";
import Atualizada from "./pages/Atualizada";
import Historico from "./pages/Historico";
import Base from "./pages/Base";
import Gestao from "./pages/Gestao";

export default function App() {
  return (
    <FonteProvider>
      <Routes>
        <Route element={<Layout />}>
          <Route index element={<Inicio />} />
          <Route path="nova" element={<NovaDemanda />} />
          <Route path="triagem/:id" element={<Resultados />} />
          <Route path="triagem/:id/orientacao" element={<Orientacao />} />
          <Route path="triagem/:id/atualizada" element={<Atualizada />} />
          <Route path="historico" element={<Historico />} />
          <Route path="base" element={<Base />} />
          <Route path="gestao" element={<Gestao />} />
        </Route>
      </Routes>
    </FonteProvider>
  );
}
