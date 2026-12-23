import { Navigate, Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { LaboratorioPage } from "./pages/LaboratorioPage";
import { GestaoPage } from "./pages/GestaoPage";
import { DocumentoPage } from "./pages/DocumentoPage";

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/" element={<GestaoPage key="overview" page="overview" />} />
        <Route path="/laboratorio" element={<LaboratorioPage />} />
        <Route path="/laboratorio/documento" element={<DocumentoPage />} />
        <Route path="/aplicacoes" element={<GestaoPage key="apps" page="apps" />} />
        <Route path="/verificacoes" element={<GestaoPage key="sessions" page="sessions" />} />
        <Route path="/configuracoes" element={<GestaoPage key="settings" page="settings" />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}
