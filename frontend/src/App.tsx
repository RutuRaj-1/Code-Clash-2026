import { useCallback, useEffect, useState } from "react";
import { fetchHealth } from "./api/health";
import { DEFAULT_SECTORS, PLATFORM_TARGETS } from "./config/sectors";
import type { HealthResponse } from "./types/health";

type ConnectionState = "checking" | "connected" | "error";

export function App() {
  const [connectionState, setConnectionState] = useState<ConnectionState>("checking");
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const checkConnectivity = useCallback(async (signal?: AbortSignal) => {
    setConnectionState("checking");
    setErrorMessage(null);
    try {
      const payload = await fetchHealth(signal);
      setHealth(payload);
      setConnectionState("connected");
    } catch (error) {
      if (error instanceof DOMException && error.name === "AbortError") {
        return;
      }
      setHealth(null);
      setConnectionState("error");
      setErrorMessage(
        error instanceof Error ? error.message : "Unable to reach backend API"
      );
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    void checkConnectivity(controller.signal);
    return () => controller.abort();
  }, [checkConnectivity]);

  const sectors = health?.architecture.sectors ?? DEFAULT_SECTORS;
  const targetSchemes = health?.architecture.target_schemes ?? PLATFORM_TARGETS.schemes;
  const targetSectors = health?.architecture.target_sectors ?? PLATFORM_TARGETS.sectors;
  const targetServices = health?.architecture.target_services ?? PLATFORM_TARGETS.services;

  return (
    <div className="min-h-dvh bg-white text-[#1B365D]">
      <header className="sticky top-0 z-10 border-b border-[#CAD9E4] bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-[880px] items-center justify-between gap-4 px-4 py-3">
          <div>
            <span className="text-lg font-bold tracking-tight text-[#1B365D]">
              JANSETU AI 2.0
            </span>
            <p className="text-xs text-[#475569]">
              Code Clash 2026 — AI for Bharat
            </p>
          </div>
          <div className="flex items-center gap-2">
            <span
              data-testid="backend-status-badge"
              className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-semibold ${
                connectionState === "connected"
                  ? "border-[#0D6862]/30 bg-[#E3F2FD] text-[#0D6862]"
                  : connectionState === "error"
                    ? "border-[#B91C1C]/30 bg-[#FEE2E2] text-[#B91C1C]"
                    : "border-[#CAD9E4] bg-[#F5F9FC] text-[#475569]"
              }`}
            >
              {connectionState === "connected"
                ? `Backend Connected (${health?.version ?? "2.0.0"})`
                : connectionState === "error"
                  ? "Backend Offline"
                  : "Checking Backend..."}
            </span>
          </div>
        </div>
      </header>

      <main className="mx-auto flex max-w-[880px] flex-col gap-6 px-4 py-8">
        <section className="rounded-2xl border border-[#CAD9E4] bg-[#F5F9FC] p-6 shadow-[0_2px_10px_rgba(27,54,93,0.06)]">
          <p className="text-xs font-semibold uppercase tracking-wide text-[#075A92]">
            Prompt 01 — Foundation Shell
          </p>
          <h1 className="mt-1 text-2xl font-bold text-[#1B365D] sm:text-3xl">
            From Voice to Entitlements
          </h1>
          <p className="mt-2 max-w-2xl text-sm text-[#475569]">
            Modular monorepo foundation for multilingual citizen-to-entitlement
            guidance across {targetSchemes} government schemes, {targetSectors}{" "}
            sectors, and {targetServices} distinct government services.
          </p>

          <div className="mt-5 flex flex-wrap items-center gap-3">
            <button
              type="button"
              onClick={() => void checkConnectivity()}
              className="min-h-[44px] cursor-pointer rounded-xl bg-[#075A92] px-4 py-2 text-sm font-semibold text-white transition hover:bg-[#054673] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#075A92]"
            >
              Test Backend Connectivity
            </button>
            {health && (
              <span className="text-xs text-[#475569]">
                Environment: <strong>{health.environment}</strong> · Database:{" "}
                <strong>{health.database_mode}</strong>
              </span>
            )}
          </div>

          {errorMessage && (
            <p
              role="alert"
              className="mt-3 rounded-xl border border-[#B91C1C]/30 bg-[#FEE2E2] px-3 py-2 text-xs font-medium text-[#B91C1C]"
            >
              {errorMessage}
            </p>
          )}
        </section>

        <section aria-labelledby="capacity-heading" className="grid gap-4 sm:grid-cols-3">
          <div className="rounded-xl border border-[#CAD9E4] bg-white p-4">
            <p className="text-xs font-medium text-[#475569]">Target Schemes</p>
            <p className="mt-1 text-2xl font-bold text-[#075A92]">{targetSchemes}</p>
          </div>
          <div className="rounded-xl border border-[#CAD9E4] bg-white p-4">
            <p className="text-xs font-medium text-[#475569]">Target Sectors</p>
            <p className="mt-1 text-2xl font-bold text-[#075A92]">{targetSectors}</p>
          </div>
          <div className="rounded-xl border border-[#CAD9E4] bg-white p-4">
            <p className="text-xs font-medium text-[#475569]">Distinct Services</p>
            <p className="mt-1 text-2xl font-bold text-[#0D6862]">{targetServices}</p>
          </div>
        </section>

        <section aria-labelledby="sectors-heading">
          <h2 id="sectors-heading" className="text-base font-bold text-[#1B365D]">
            Configured 7-Sector Architecture
          </h2>
          <ul className="mt-3 grid gap-3 sm:grid-cols-2">
            {sectors.map((sector) => (
              <li
                key={sector.id}
                className="flex items-center justify-between rounded-xl border border-[#CAD9E4] bg-white px-4 py-3"
              >
                <span className="text-sm font-medium text-[#1B365D]">
                  {sector.name}
                </span>
                <span className="rounded-lg bg-[#E3F2FD] px-2.5 py-1 text-xs font-semibold text-[#075A92]">
                  {sector.target_scheme_count} schemes
                </span>
              </li>
            ))}
          </ul>
        </section>
      </main>
    </div>
  );
}

export default App;
