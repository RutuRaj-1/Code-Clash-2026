import { lazy, Suspense } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AppLayout } from "./components/AppLayout";
import { NeedIntakePage } from "./pages/NeedIntakePage";
import { SessionProvider } from "./state/SessionContext";

const SchemesDiscoveryPage = lazy(() =>
  import("./pages/SchemesDiscoveryPage").then((m) => ({ default: m.SchemesDiscoveryPage }))
);
const SchemeDetailPage = lazy(() =>
  import("./pages/SchemeDetailPage").then((m) => ({ default: m.SchemeDetailPage }))
);
const ServicesDiscoveryPage = lazy(() =>
  import("./pages/ServicesDiscoveryPage").then((m) => ({ default: m.ServicesDiscoveryPage }))
);
const ServiceDetailPage = lazy(() =>
  import("./pages/ServiceDetailPage").then((m) => ({ default: m.ServiceDetailPage }))
);
const EligibilityPage = lazy(() =>
  import("./pages/EligibilityPage").then((m) => ({ default: m.EligibilityPage }))
);
const DocumentsPage = lazy(() =>
  import("./pages/DocumentsPage").then((m) => ({ default: m.DocumentsPage }))
);
const ApplyPage = lazy(() =>
  import("./pages/ApplyPage").then((m) => ({ default: m.ApplyPage }))
);
const FollowUpPage = lazy(() =>
  import("./pages/FollowUpPage").then((m) => ({ default: m.FollowUpPage }))
);

function RouteLoadingFallback() {
  return (
    <div role="status" className="rounded-xl border border-[#CAD9E4] bg-[#F5F9FC] p-4 text-sm text-[#475569]">
      Loading...
    </div>
  );
}

export function AppRoutes() {
  return (
    <AppLayout>
      <Suspense fallback={<RouteLoadingFallback />}>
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
      </Suspense>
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
