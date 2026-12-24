import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AppLayout } from "./components/AppLayout";
import { EligibilityPage } from "./pages/EligibilityPage";
import { NeedIntakePage } from "./pages/NeedIntakePage";
import { SchemeDetailPage } from "./pages/SchemeDetailPage";
import { SchemesDiscoveryPage } from "./pages/SchemesDiscoveryPage";
import { ServiceDetailPage } from "./pages/ServiceDetailPage";
import { ServicesDiscoveryPage } from "./pages/ServicesDiscoveryPage";
import { StagePlaceholderPage } from "./pages/StagePlaceholderPage";
import { SessionProvider } from "./state/SessionContext";

export function AppRoutes() {
  return (
    <AppLayout>
      <Routes>
        <Route path="/" element={<NeedIntakePage />} />
        <Route path="/need" element={<NeedIntakePage />} />
        <Route path="/schemes" element={<SchemesDiscoveryPage />} />
        <Route path="/schemes/:schemeId" element={<SchemeDetailPage />} />
        <Route path="/services" element={<ServicesDiscoveryPage />} />
        <Route path="/services/:serviceId" element={<ServiceDetailPage />} />
        <Route path="/eligibility" element={<EligibilityPage />} />
        <Route
          path="/documents"
          element={
            <StagePlaceholderPage
              titleKey="stages.documentsTitle"
              descKey="stages.documentsDesc"
            />
          }
        />
        <Route
          path="/apply"
          element={
            <StagePlaceholderPage
              titleKey="stages.applyTitle"
              descKey="stages.applyDesc"
            />
          }
        />
        <Route
          path="/follow-up"
          element={
            <StagePlaceholderPage
              titleKey="stages.followUpTitle"
              descKey="stages.followUpDesc"
            />
          }
        />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </AppLayout>
  );
}

export function App() {
  return (
    <BrowserRouter>
      <SessionProvider>
        <AppRoutes />
      </SessionProvider>
    </BrowserRouter>
  );
}

export default App;
