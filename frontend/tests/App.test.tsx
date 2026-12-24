import { render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import App from "../src/App";
import type { HealthResponse } from "../src/types/health";

const MOCK_HEALTH: HealthResponse = {
  status: "ok",
  service: "JANSETU AI 2.0",
  version: "2.0.0",
  environment: "test",
  timestamp_utc: "2026-12-24T06:00:00Z",
  database_mode: "unconfigured",
  architecture: {
    target_schemes: 350,
    target_sectors: 7,
    target_services: 100,
    sectors: [
      { id: "social_welfare", name: "Social Welfare & Senior Citizen Support", target_scheme_count: 50 },
      { id: "energy_ev", name: "Energy & Electric Mobility", target_scheme_count: 50 },
      { id: "finance_banking", name: "Finance, Banking & Credit", target_scheme_count: 50 },
      { id: "education", name: "Education & Scholarships", target_scheme_count: 50 },
      { id: "women_empowerment", name: "Women & Child Empowerment", target_scheme_count: 50 },
      { id: "agriculture_rural", name: "Agriculture & Rural Development", target_scheme_count: 50 },
      { id: "healthcare_insurance", name: "Healthcare & Public Insurance", target_scheme_count: 50 },
    ],
    supported_locales: ["en-IN", "hi-IN", "mr-IN"],
  },
};

afterEach(() => {
  vi.restoreAllMocks();
});

describe("JANSETU AI 2.0 Frontend Shell", () => {
  it("connects to /api/v1/health and displays architecture targets", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify(MOCK_HEALTH), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      })
    );

    render(<App />);

    await waitFor(() => {
      expect(screen.getByTestId("backend-status-badge")).toHaveTextContent(
        "Backend Connected (2.0.0)"
      );
    });

    expect(fetchSpy).toHaveBeenCalledWith(
      "/api/v1/health",
      expect.objectContaining({ method: "GET" })
    );
    expect(screen.getByText("350")).toBeInTheDocument();
    expect(screen.getByText("7")).toBeInTheDocument();
    expect(screen.getByText("100")).toBeInTheDocument();
  });

  it("renders offline state cleanly when backend is unreachable", async () => {
    vi.spyOn(globalThis, "fetch").mockRejectedValue(new Error("Network down"));

    render(<App />);

    await waitFor(() => {
      expect(screen.getByTestId("backend-status-badge")).toHaveTextContent(
        "Backend Offline"
      );
    });
    expect(screen.getByRole("alert")).toHaveTextContent("Network down");
  });
});
