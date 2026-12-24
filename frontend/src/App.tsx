import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AppLayout } from "./components/AppLayout";
import { ApplyPage } from "./pages/ApplyPage";
import { DocumentsPage } from "./pages/DocumentsPage";
import { EligibilityPage } from "./pages/EligibilityPage";
import { FollowUpPage } from "./pages/FollowUpPage";
import { NeedIntakePage } from "./pages/NeedIntakePage";
import { SchemeDetailPage } from "./pages/SchemeDetailPage";
import { SchemesDiscoveryPage } from "./pages/SchemesDiscoveryPage";
import { ServiceDetailPage } from "./pages/ServiceDetailPage";
import { ServicesDiscoveryPage } from "./pages/ServicesDiscoveryPage";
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
        <Route path="/documents" element={<DocumentsPage />} />
        <Route path="/apply" element={<ApplyPage />} />
        <Route path="/follow-up" element={<FollowUpPage />} />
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
