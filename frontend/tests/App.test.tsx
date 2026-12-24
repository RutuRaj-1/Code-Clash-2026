import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../src/App";
import i18n from "../src/i18n";
import { LOCALE_STORAGE_KEY } from "../src/i18n/locales";

beforeEach(() => {
  window.localStorage.clear();
  window.history.pushState({}, "", "/");
  void i18n.changeLanguage("en-IN");
});

afterEach(() => {
  vi.restoreAllMocks();
});

describe("JANSETU AI 2.0 Mobile-First Multilingual Citizen Experience", () => {
  it("opens 7-language onboarding modal on first visit and labels unreviewed locales honestly", async () => {
    render(<App />);

    expect(
      screen.getByRole("dialog", { name: /Choose your preferred language/i })
    ).toBeInTheDocument();

    // Select Bengali (unreviewed machine-assisted locale)
    fireEvent.click(screen.getByRole("button", { name: /বাংলা/i }));

    await waitFor(() => {
      expect(window.localStorage.getItem(LOCALE_STORAGE_KEY)).toBe("bn-IN");
    });

    expect(screen.getByTestId("unreviewed-locale-banner")).toBeInTheDocument();
  });

  it("enforces consent gate, creates guest session, and deletes session", async () => {
    window.localStorage.setItem(LOCALE_STORAGE_KEY, "en-IN");

    const fetchMock = vi.spyOn(globalThis, "fetch").mockImplementation((input, init) => {
      const url = String(input);
      if (url.endsWith("/api/v1/sessions") && init?.method === "POST") {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              session: {
                session_id: "sess_test_123",
                locale: "en-IN",
                consent_accepted: true,
                stage: "need_intake",
                candidate_scheme_ids: [],
                skipped_fact_keys: [],
                created_at: "2026-12-24T08:00:00Z",
                updated_at: "2026-12-24T08:00:00Z",
                expires_at: "2026-12-25T08:00:00Z",
              },
              guest_token: "tok_secret_abc",
            }),
            { status: 201, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      if (url.includes("/api/v1/sessions/sess_test_123") && init?.method === "DELETE") {
        return Promise.resolve(
          new Response(JSON.stringify({ deleted: true }), { status: 200 })
        );
      }
      return Promise.resolve(
        new Response(JSON.stringify({ items: [], total_returned: 0, published_only: true }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        })
      );
    });

    render(<App />);

    // Try starting without consent
    fireEvent.click(screen.getByRole("button", { name: /Accept & Start Session/i }));
    expect(screen.getByRole("alert")).toHaveTextContent(/accept the informational notice/i);

    // Check consent and start
    fireEvent.click(screen.getByRole("checkbox"));
    fireEvent.click(screen.getByRole("button", { name: /Accept & Start Session/i }));

    await waitFor(() => {
      expect(screen.getByText("Session active")).toBeInTheDocument();
    });

    // Delete session
    fireEvent.click(screen.getByRole("button", { name: /Delete Session/i }));
    await waitFor(() => {
      expect(screen.queryByText("Session active")).not.toBeInTheDocument();
    });
    expect(fetchMock).toHaveBeenCalled();
  });

  it("renders independent Scheme and Government Service discovery routes with empty DRAFT-safe state", async () => {
    window.localStorage.setItem(LOCALE_STORAGE_KEY, "en-IN");
    vi.spyOn(globalThis, "fetch").mockImplementation(() =>
      Promise.resolve(
        new Response(JSON.stringify({ items: [], total_returned: 0, published_only: true }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        })
      )
    );

    render(<App />);

    fireEvent.click(screen.getByRole("link", { name: "Schemes" }));
    await waitFor(() => {
      expect(screen.getByText(/No published schemes match right now/i)).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("link", { name: "Services" }));
    await waitFor(() => {
      expect(screen.getByText(/No published services match right now/i)).toBeInTheDocument();
    });
  });
});
