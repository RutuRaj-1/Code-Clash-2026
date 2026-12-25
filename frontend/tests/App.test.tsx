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
  it("opens 7-language onboarding modal on first visit and shows no translation warning for reviewed locales", async () => {
    render(<App />);

    expect(
      screen.getByRole("dialog", { name: /Choose your preferred language/i })
    ).toBeInTheDocument();

    // Select Bengali (reviewed locale)
    fireEvent.click(screen.getByRole("button", { name: /বাংলা/i }));

    await waitFor(() => {
      expect(window.localStorage.getItem(LOCALE_STORAGE_KEY)).toBe("bn-IN");
    });

    expect(screen.queryByTestId("unreviewed-locale-banner")).not.toBeInTheDocument();
    expect(screen.queryByText(/Machine-assisted/i)).not.toBeInTheDocument();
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

  it("handles microphone permission denial with accessible alert and working text fallback", async () => {
    window.localStorage.setItem(LOCALE_STORAGE_KEY, "en-IN");
    const mockSession = {
      session_id: "sess_voice_1",
      locale: "en-IN",
      consent_accepted: true,
      current_stage: "need_intake",
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
      expires_at: new Date(Date.now() + 86400_000).toISOString(),
    };
    vi.spyOn(globalThis, "fetch").mockImplementation((input) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url.endsWith("/api/v1/sessions")) {
        return Promise.resolve(
          new Response(JSON.stringify({ session: mockSession, guest_token: "tok_voice_1" }), {
            status: 201,
            headers: { "Content-Type": "application/json" },
          })
        );
      }
      if (url.endsWith("/api/v1/discovery/query")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              status: "MATCHES_FOUND",
              intent: {
                classification: "SCHEME_DISCOVERY",
                sectors: ["energy_ev"],
                beneficiary_types: [],
                keywords: ["solar"],
                potential_facts: [
                  {
                    fact_key: "state_of_residence",
                    value: "MH",
                    confidence: "medium",
                    explicit_confirmation: false,
                  },
                ],
                missing_information: [],
                provider_used: "sarvam",
              },
              schemes: [
                {
                  record_type: "scheme",
                  record_id: "sch_syn_solar",
                  canonical_slug: "pm-surya-ghar",
                  title: { "en-IN": "PM Surya Ghar Muft Bijli Yojana" },
                  summary: { "en-IN": "Rooftop solar subsidy." },
                  sector_or_category: "energy_ev",
                  jurisdiction_state: "ALL",
                  lifecycle_status: "WORKFLOW_READY",
                  verification_status: "REVIEWED",
                  source_ids: ["src_1"],
                  official_urls: ["https://pmsuryaghar.gov.in/"],
                  relevance_score: 4.5,
                  relevance_reasons: ["Matches sector: energy_ev"],
                  related_service_ids: [],
                },
              ],
              services: [],
              notice: "Preliminary discovery only.",
            }),
            { status: 200, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      return Promise.resolve(
        new Response(JSON.stringify(mockSession), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        })
      );
    });

    Object.defineProperty(navigator, "mediaDevices", {
      configurable: true,
      value: {
        getUserMedia: vi.fn().mockRejectedValue(Object.assign(new Error("denied"), { name: "NotAllowedError" })),
      },
    });
    vi.stubGlobal("MediaRecorder", class {} as unknown as typeof MediaRecorder);

    render(<App />);

    fireEvent.click(screen.getByRole("checkbox"));
    fireEvent.click(screen.getByRole("button", { name: /Accept & Start Session/i }));
    await waitFor(() => {
      expect(screen.getByText("Session active")).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("button", { name: /Speak \(Voice Dictation\)/i }));
    await waitFor(() => {
      expect(screen.getByRole("alert")).toHaveTextContent(/Microphone access was denied/i);
    });

    // Text fallback still works
    const textarea = screen.getByRole("textbox");
    fireEvent.change(textarea, { target: { value: "Need senior citizen pension" } });
    fireEvent.click(screen.getByRole("button", { name: "Send" }));
    await waitFor(() => {
      expect(screen.getByText("Need senior citizen pension")).toBeInTheDocument();
    });
  });

  it("records voice dictation into editable transcript and supports TTS audio playback", async () => {
    window.localStorage.setItem(LOCALE_STORAGE_KEY, "en-IN");
    const mockSession = {
      session_id: "sess_voice_2",
      locale: "en-IN",
      consent_accepted: true,
      current_stage: "need_intake",
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
      expires_at: new Date(Date.now() + 86400_000).toISOString(),
    };

    const fetchMock = vi.spyOn(globalThis, "fetch").mockImplementation((input) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url.endsWith("/api/v1/sessions")) {
        return Promise.resolve(
          new Response(JSON.stringify({ session: mockSession, guest_token: "tok_voice_2" }), {
            status: 201,
            headers: { "Content-Type": "application/json" },
          })
        );
      }
      if (url.endsWith("/api/v1/speech/transcribe")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              transcript: "Mujhe PM Surya Ghar subsidy chahiye",
              language_code: "hi-IN",
              mode: "codemix",
              provider: "sarvam",
              model: "saaras:v4",
              empty_audio_or_noise: false,
            }),
            { status: 200, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      if (url.endsWith("/api/v1/speech/synthesize")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              audio_base64: "SUQz",
              mime_type: "audio/mpeg",
              language_code: "en-IN",
              provider: "sarvam",
              model: "bulbul:v3",
              text_char_count: 25,
            }),
            { status: 200, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      if (url.endsWith("/api/v1/discovery/query")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              status: "MATCHES_FOUND",
              intent: {
                classification: "SCHEME_DISCOVERY",
                sectors: ["energy_ev"],
                beneficiary_types: [],
                keywords: ["solar"],
                potential_facts: [
                  {
                    fact_key: "state_of_residence",
                    value: "MH",
                    confidence: "medium",
                    explicit_confirmation: false,
                  },
                ],
                missing_information: [],
                provider_used: "sarvam",
              },
              schemes: [
                {
                  record_type: "scheme",
                  record_id: "sch_syn_solar",
                  canonical_slug: "pm-surya-ghar",
                  title: { "en-IN": "PM Surya Ghar Muft Bijli Yojana" },
                  summary: { "en-IN": "Rooftop solar subsidy." },
                  sector_or_category: "energy_ev",
                  jurisdiction_state: "ALL",
                  lifecycle_status: "WORKFLOW_READY",
                  verification_status: "REVIEWED",
                  source_ids: ["src_1"],
                  official_urls: ["https://pmsuryaghar.gov.in/"],
                  relevance_score: 4.5,
                  relevance_reasons: ["Matches sector: energy_ev"],
                  related_service_ids: [],
                },
              ],
              services: [],
              notice: "Preliminary discovery only.",
            }),
            { status: 200, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      return Promise.resolve(
        new Response(JSON.stringify(mockSession), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        })
      );
    });

    const stopTrack = vi.fn();
    Object.defineProperty(navigator, "mediaDevices", {
      configurable: true,
      value: {
        getUserMedia: vi.fn().mockResolvedValue({
          getTracks: () => [{ stop: stopTrack }],
        }),
      },
    });

    class FakeMediaRecorder {
      static isTypeSupported = () => true;
      state: "inactive" | "recording" = "inactive";
      mimeType = "audio/webm;codecs=opus";
      ondataavailable: ((e: { data: Blob }) => void) | null = null;
      onstop: (() => void) | null = null;
      start() {
        this.state = "recording";
      }
      stop() {
        this.state = "inactive";
        this.ondataavailable?.({ data: new Blob(["fake-opus"], { type: "audio/webm" }) });
        this.onstop?.();
      }
    }
    vi.stubGlobal("MediaRecorder", FakeMediaRecorder);

    const playMock = vi.fn().mockResolvedValue(undefined);
    vi.stubGlobal(
      "Audio",
      class {
        play = playMock;
        pause = vi.fn();
        src = "";
        onended: (() => void) | null = null;
        onerror: (() => void) | null = null;
      }
    );

    render(<App />);

    fireEvent.click(screen.getByRole("checkbox"));
    fireEvent.click(screen.getByRole("button", { name: /Accept & Start Session/i }));
    await waitFor(() => {
      expect(screen.getByText("Session active")).toBeInTheDocument();
    });

    // Start & stop mic recording
    fireEvent.click(screen.getByRole("button", { name: /Speak \(Voice Dictation\)/i }));
    await waitFor(() => {
      expect(screen.getByRole("button", { name: /Stop \(/i })).toBeInTheDocument();
    });
    fireEvent.click(screen.getByRole("button", { name: /Stop \(/i }));

    await waitFor(() => {
      expect(screen.getByRole("textbox")).toHaveValue("Mujhe PM Surya Ghar subsidy chahiye");
    });
    expect(stopTrack).toHaveBeenCalled();

    // Submit & verify grounded discovery card + unconfirmed facts + play assistant audio
    fireEvent.click(screen.getByRole("button", { name: "Send" }));
    await waitFor(() => {
      expect(screen.getByText("PM Surya Ghar Muft Bijli Yojana")).toBeInTheDocument();
      expect(screen.getByText(/AI-suggested details \(not yet confirmed\)/i)).toBeInTheDocument();
      expect(screen.getByRole("button", { name: "Listen" })).toBeInTheDocument();
    });
    fireEvent.click(screen.getByRole("button", { name: "Listen" }));
    await waitFor(() => {
      expect(playMock).toHaveBeenCalled();
    });
    expect(fetchMock).toHaveBeenCalled();
  });

  it("renders /eligibility adaptive questionnaire, confirms MCQ fact, and shows tri-state shortlist", async () => {
    window.localStorage.setItem(LOCALE_STORAGE_KEY, "en-IN");
    const mockSession = {
      session_id: "sess_elig_ui",
      locale: "en-IN",
      consent_accepted: true,
      current_stage: "eligibility",
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
      expires_at: new Date(Date.now() + 86400_000).toISOString(),
    };
    window.localStorage.setItem(
      "jansetu.session.v1",
      JSON.stringify({ session_id: mockSession.session_id, guest_token: "tok_elig_ui" })
    );

    vi.spyOn(globalThis, "fetch").mockImplementation((input, init) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url.includes("/api/v1/sessions/")) {
        return Promise.resolve(
          new Response(JSON.stringify(mockSession), {
            status: 200,
            headers: { "Content-Type": "application/json" },
          })
        );
      }
      if (url.includes("/api/v1/eligibility/questionnaire")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              session_id: mockSession.session_id,
              eligible: [],
              needs_info: [
                {
                  scheme_id: "sch_1",
                  scheme_version_id: "v1",
                  title: { "en-IN": "Synthetic Pension" },
                  lifecycle_status: "WORKFLOW_READY",
                  verdict: "UNKNOWN",
                  is_discovery_only: false,
                  satisfied_rules: [],
                  unmet_rules: [],
                  unknown_rules: [{ rule_id: "r1", operator: "EQ", verdict: "UNKNOWN", fact_key: "state_of_residence", explanation: "Missing state" }],
                  disclaimer: "Preliminary screening only.",
                },
              ],
              unmet: [],
              discovery_only: [
                {
                  scheme_id: "sch_disc",
                  scheme_version_id: "v2",
                  title: { "en-IN": "Discovery Only Program" },
                  lifecycle_status: "REVIEWED_DISCOVERY",
                  verdict: "UNKNOWN",
                  is_discovery_only: true,
                  satisfied_rules: [],
                  unmet_rules: [],
                  unknown_rules: [],
                  disclaimer: "Preliminary screening only.",
                },
              ],
              next_questions: [
                {
                  fact_key: "state_of_residence",
                  input_type: "multiple_choice",
                  prompt: { "en-IN": "Which state do you live in?" },
                  help_text: {},
                  options: [{ value: "MH", label: { "en-IN": "Maharashtra" } }],
                  high_impact_confirmation: true,
                  used_by_scheme_ids: ["sch_1"],
                },
              ],
              confirmed_facts: [],
              skipped_fact_keys: [],
              disclaimer: "Preliminary screening only.",
            }),
            { status: 200, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      if (url.endsWith("/api/v1/eligibility/facts") && init?.method === "POST") {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              session_id: mockSession.session_id,
              eligible: [
                {
                  scheme_id: "sch_1",
                  scheme_version_id: "v1",
                  title: { "en-IN": "Synthetic Pension" },
                  lifecycle_status: "WORKFLOW_READY",
                  verdict: "PASS",
                  is_discovery_only: false,
                  satisfied_rules: [{ rule_id: "r1", operator: "EQ", verdict: "PASS", fact_key: "state_of_residence", explanation: "Observed MH -> PASS" }],
                  unmet_rules: [],
                  unknown_rules: [],
                  disclaimer: "Preliminary screening only.",
                },
              ],
              needs_info: [],
              unmet: [],
              discovery_only: [],
              next_questions: [],
              confirmed_facts: [
                {
                  fact_id: "f1",
                  session_id: mockSession.session_id,
                  fact_key: "state_of_residence",
                  value: "MH",
                  value_type: "string",
                  provenance: "user_mcq",
                  explicit_confirmation: true,
                  confirmed_at: new Date().toISOString(),
                },
              ],
              skipped_fact_keys: [],
              disclaimer: "Preliminary screening only.",
            }),
            { status: 200, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      return Promise.resolve(new Response("{}", { status: 200 }));
    });

    render(<App />);
    fireEvent.click(screen.getByRole("link", { name: "Eligibility" }));

    await waitFor(() => {
      expect(screen.getByText("Which state do you live in?")).toBeInTheDocument();
      expect(screen.getByText("Discovery Only Program")).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("button", { name: "Maharashtra" }));
    await waitFor(() => {
      expect(screen.getByText(/Potentially Eligible \(Preliminary Screening\)/i)).toBeInTheDocument();
      expect(screen.getByText("Synthetic Pension")).toBeInTheDocument();
    });
  });

  it("navigates to scheme detail view, displays linked service, and persists scheme selection", async () => {
    window.localStorage.setItem(LOCALE_STORAGE_KEY, "en-IN");
    const mockSession = {
      session_id: "sess_det_1",
      locale: "en-IN",
      consent_accepted: true,
      current_stage: "scheme_details",
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
      expires_at: new Date(Date.now() + 86400_000).toISOString(),
    };
    window.localStorage.setItem(
      "jansetu.session.v1",
      JSON.stringify({ session_id: mockSession.session_id, guest_token: "tok_det_1" })
    );

    vi.spyOn(globalThis, "fetch").mockImplementation((input, init) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url.includes("/api/v1/sessions/")) {
        return Promise.resolve(
          new Response(JSON.stringify(mockSession), {
            status: 200,
            headers: { "Content-Type": "application/json" },
          })
        );
      }
      if (url.includes("/api/v1/catalogue/schemes?") || url.endsWith("/api/v1/catalogue/schemes")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              items: [
                {
                  id: "sch_1",
                  scheme_id: "sch_1",
                  canonical_slug: "shravan-bal",
                  sector: "social_welfare",
                  lifecycle_status: "WORKFLOW_READY",
                  title: { translations: { "en-IN": "Shravan Bal Seva" } },
                  short_description: { translations: { "en-IN": "Monthly pension." } },
                },
              ],
              total_returned: 1,
              published_only: true,
            }),
            { status: 200, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      if (url.includes("/api/v1/catalogue/schemes/sch_1") || (url.endsWith("/api/v1/shortlist/select") && init?.method === "POST")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              scheme_id: "sch_1",
              canonical_slug: "shravan-bal",
              sector: "social_welfare",
              title: { "en-IN": "Shravan Bal Seva" },
              short_description: { "en-IN": "Monthly pension for senior citizens." },
              jurisdiction: { level: "state", state_code: "MH" },
              beneficiaries: ["senior_citizen"],
              benefit: { amount_status: "published", amount_inr: 1500 },
              application_channels: ["official_portal"],
              application_steps: [],
              required_doc_group_ids: [],
              linked_services: [
                {
                  service_id: "svc_inc_1",
                  canonical_slug: "income-cert",
                  title: { "en-IN": "Income Certificate" },
                  service_category: "certificates",
                  lifecycle_status: "REVIEWED_DISCOVERY",
                },
              ],
              sources: [
                {
                  source_id: "src_1",
                  authority: "Govt of Maharashtra",
                  official_url: "https://maharashtra.gov.in/",
                  verification_status: "APPROVED",
                },
              ],
              active_version_id: "ver_1",
              lifecycle_status: "WORKFLOW_READY",
              is_discovery_only: false,
              disclaimer: "Informational civic guidance only.",
            }),
            { status: 200, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      return Promise.resolve(new Response("{}", { status: 200 }));
    });

    render(<App />);
    fireEvent.click(screen.getByRole("link", { name: "Schemes" }));
    await waitFor(() => {
      expect(screen.getByRole("link", { name: "View Details" })).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("link", { name: "View Details" }));
    await waitFor(() => {
      expect(screen.getByText("INR 1500 (published)")).toBeInTheDocument();
      expect(screen.getByRole("link", { name: "Income Certificate" })).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("button", { name: "Select This Scheme" }));
    await waitFor(() => {
      expect(screen.getByText(/Saved "Shravan Bal Seva" to your session/i)).toBeInTheDocument();
    });
  });

  it("uploads a synthetic document on /documents, allows editing candidate facts, and confirms them", async () => {
    window.localStorage.setItem(LOCALE_STORAGE_KEY, "en-IN");
    const mockSession = {
      session_id: "sess_doc_1",
      locale: "en-IN",
      consent_accepted: true,
      current_stage: "document_resolution",
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
      expires_at: new Date(Date.now() + 86400_000).toISOString(),
    };
    window.localStorage.setItem(
      "jansetu.session.v1",
      JSON.stringify({ session_id: mockSession.session_id, guest_token: "tok_doc_1" })
    );

    vi.spyOn(globalThis, "fetch").mockImplementation((input, init) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url.includes("/api/v1/sessions/")) {
        return Promise.resolve(
          new Response(JSON.stringify(mockSession), {
            status: 200,
            headers: { "Content-Type": "application/json" },
          })
        );
      }
      if (url.endsWith("/api/v1/documents/analyze") && init?.method === "POST") {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              check_id: "chk_1",
              document_type: "synthetic_income_notice",
              readability: "partial",
              recapture_guidance: "Bottom corner is slightly shadowed.",
              summary_explanation: "Synthetic notice showing income limit.",
              relevant_text_excerpt: "Income 180000",
              scheme_or_service_mentions: ["Income Certificate"],
              extracted_dates: [],
              extracted_requirements: [],
              candidate_facts: [
                {
                  fact_key: "annual_income_inr",
                  value: 180000,
                  value_type: "number",
                  confidence: "medium",
                  explicit_confirmation: false,
                },
              ],
              provider_used: "gemini",
              notice: "Unverified until confirmed.",
            }),
            { status: 200, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      if (url.endsWith("/api/v1/documents/confirm") && init?.method === "POST") {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              session_id: mockSession.session_id,
              eligible: [],
              needs_info: [],
              unmet: [],
              discovery_only: [],
              next_questions: [],
              confirmed_facts: [],
              skipped_fact_keys: [],
              disclaimer: "Preliminary screening only.",
            }),
            { status: 200, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      return Promise.resolve(new Response("{}", { status: 200 }));
    });

    render(<App />);
    fireEvent.click(screen.getByRole("link", { name: "Documents" }));
    await waitFor(() => {
      expect(screen.getByText(/Privacy Notice:/i)).toBeInTheDocument();
    });

    const input = screen.getByLabelText("Upload Image or PDF") as HTMLInputElement;
    const file = new File(["%PDF-1.4"], "synthetic.pdf", { type: "application/pdf" });
    fireEvent.change(input, { target: { files: [file] } });

    await waitFor(() => {
      expect(screen.getByText(/Readability: partial/i)).toBeInTheDocument();
      expect(screen.getByText(/Bottom corner is slightly shadowed/i)).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("button", { name: /Confirm Selected Facts/i }));
    await waitFor(() => {
      expect(screen.getByText(/Confirmed facts saved to your session/i)).toBeInTheDocument();
    });
  });

  it("generates application plan on /apply, completes prerequisite, shares helper checklist, and records /follow-up", async () => {
    window.localStorage.setItem(LOCALE_STORAGE_KEY, "en-IN");
    const mockSession = {
      session_id: "sess_plan_ui",
      locale: "en-IN",
      consent_accepted: true,
      current_stage: "application_guide",
      selected_scheme_id: "sch_1",
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
      expires_at: new Date(Date.now() + 86400_000).toISOString(),
    };
    window.localStorage.setItem(
      "jansetu.session.v1",
      JSON.stringify({ session_id: mockSession.session_id, guest_token: "tok_plan_ui" })
    );

    const basePlan = {
      plan: {
        plan_id: "p1",
        session_id: mockSession.session_id,
        scheme_id: "sch_1",
        scheme_version_id: "v1",
        revision: 1,
        status: "BLOCKED",
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
      },
      target_type: "scheme",
      target_id: "sch_1",
      target_title: { "en-IN": "Shravan Bal Plan" },
      is_discovery_only: false,
      tasks: [
        {
          task_id: "t1",
          plan_id: "p1",
          step_number: 1,
          task_kind: "prerequisite_service",
          title: { "en-IN": "Obtain Income Certificate" },
          description: {},
          is_mandatory: true,
          prerequisite_task_ids: [],
          status: "PENDING",
          status_reason: "Resolves income proof.",
        },
        {
          task_id: "t2",
          plan_id: "p1",
          step_number: 2,
          task_kind: "application_step",
          title: { "en-IN": "Submit on Aaple Sarkar" },
          description: {},
          portal_url: "https://aaplesarkar.mahaonline.gov.in/",
          is_mandatory: true,
          prerequisite_task_ids: ["t1"],
          status: "BLOCKED",
          status_reason: "Blocked until prerequisite completed.",
        },
      ],
      ready_for_submission: false,
      readiness_blockers: ["2 mandatory preparation or application step(s) are not yet completed."],
      status_events: [],
      disclaimer: "JANSETU AI prepares your action plan only.",
    };

    let currentPlan: typeof basePlan | null = null;

    vi.spyOn(globalThis, "fetch").mockImplementation((input, init) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url.includes("/api/v1/sessions/")) {
        return Promise.resolve(
          new Response(JSON.stringify(mockSession), {
            status: 200,
            headers: { "Content-Type": "application/json" },
          })
        );
      }
      if (url.includes("/api/v1/plans/current")) {
        if (!currentPlan) return Promise.resolve(new Response("{}", { status: 404 }));
        return Promise.resolve(
          new Response(JSON.stringify(currentPlan), {
            status: 200,
            headers: { "Content-Type": "application/json" },
          })
        );
      }
      if (url.endsWith("/api/v1/plans/generate") && init?.method === "POST") {
        currentPlan = basePlan;
        return Promise.resolve(
          new Response(JSON.stringify(currentPlan), {
            status: 200,
            headers: { "Content-Type": "application/json" },
          })
        );
      }
      if (url.includes("/api/v1/plans/tasks/t1") && init?.method === "PATCH") {
        currentPlan = {
          ...basePlan,
          tasks: [
            { ...basePlan.tasks[0], status: "COMPLETED" },
            { ...basePlan.tasks[1], status: "PENDING" },
          ],
        };
        return Promise.resolve(
          new Response(JSON.stringify(currentPlan), {
            status: 200,
            headers: { "Content-Type": "application/json" },
          })
        );
      }
      if (url.includes("/api/v1/plans/share")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              target_title: "Shravan Bal Plan",
              scheme_version_id: "v1",
              checklist_items: [{ step: "1", title: "Obtain Income Certificate", status: "COMPLETED" }],
              official_portal_urls: ["https://aaplesarkar.mahaonline.gov.in/"],
              disclaimer: "Non-sensitive preparation checklist only.",
            }),
            { status: 200, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      if (url.endsWith("/api/v1/plans/follow-up") && init?.method === "POST") {
        currentPlan = {
          ...(currentPlan ?? basePlan),
          status_events: [
            {
              event_id: "evt_1",
              session_id: mockSession.session_id,
              plan_id: "p1",
              status: "SUBMISSION_REPORTED",
              provenance: "citizen_self_reported",
              masked_reference_number: "****7654",
              recorded_at: new Date().toISOString(),
            },
          ] as never[],
        };
        return Promise.resolve(
          new Response(JSON.stringify(currentPlan), {
            status: 200,
            headers: { "Content-Type": "application/json" },
          })
        );
      }
      return Promise.resolve(new Response("{}", { status: 200 }));
    });

    render(<App />);
    fireEvent.click(screen.getByRole("link", { name: "Plan" }));

    await waitFor(() => {
      expect(screen.getByRole("button", { name: "Generate Action Plan" })).toBeInTheDocument();
    });
    fireEvent.click(screen.getByRole("button", { name: "Generate Action Plan" }));

    await waitFor(() => {
      expect(screen.getByText(/Not Ready for Submission/i)).toBeInTheDocument();
      expect(screen.getByText(/Obtain Income Certificate/i)).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("button", { name: "Mark Completed" }));
    await waitFor(() => {
      expect(screen.getByText(/1 \/ 2 steps completed/i)).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("button", { name: "Share Checklist for Helper" }));
    await waitFor(() => {
      expect(screen.getByText("Non-Sensitive Helper Checklist")).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("link", { name: "Follow-up" }));
    await waitFor(() => {
      expect(screen.getByRole("button", { name: "Save Self-Reported Update" })).toBeInTheDocument();
    });
    fireEvent.click(screen.getByRole("button", { name: "Save Self-Reported Update" }));
    await waitFor(() => {
      expect(screen.getByText(/Ref: \*\*\*\*7654/i)).toBeInTheDocument();
    });
  });

  it("opens shared CopilotDrawer across stages and renders grounded reply with citations", async () => {
    window.localStorage.setItem(LOCALE_STORAGE_KEY, "en-IN");
    const mockSession = {
      session_id: "sess_cop_ui",
      locale: "en-IN",
      consent_accepted: true,
      current_stage: "eligibility",
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
      expires_at: new Date(Date.now() + 86400_000).toISOString(),
    };
    window.localStorage.setItem(
      "jansetu.session.v1",
      JSON.stringify({ session_id: mockSession.session_id, guest_token: "tok_cop_ui" })
    );

    vi.spyOn(globalThis, "fetch").mockImplementation((input, init) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url.includes("/api/v1/sessions/")) {
        return Promise.resolve(
          new Response(JSON.stringify(mockSession), {
            status: 200,
            headers: { "Content-Type": "application/json" },
          })
        );
      }
      if (url.includes("/api/v1/copilot/history")) {
        return Promise.resolve(
          new Response("[]", { status: 200, headers: { "Content-Type": "application/json" } })
        );
      }
      if (url.endsWith("/api/v1/copilot/message") && init?.method === "POST") {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              turn_id: "turn_1",
              session_id: mockSession.session_id,
              stage: "need_intake",
              reply: "Matched Shravan Bal Seva on the official Maharashtra portal.",
              tool_used: "unified_discovery",
              citations: [
                {
                  label: "Shravan Bal Seva",
                  record_id: "sch_1",
                  official_url: "https://maharashtra.gov.in/",
                },
              ],
              abstained: false,
              provider_used: "sarvam",
              disclaimer: "Grounded informational guidance only.",
            }),
            { status: 200, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      return Promise.resolve(new Response("{}", { status: 200 }));
    });

    render(<App />);
    await waitFor(() => {
      expect(screen.getByRole("button", { name: "Ask Copilot" })).toBeInTheDocument();
    });
    fireEvent.click(screen.getByRole("button", { name: "Ask Copilot" }));

    const input = screen.getByLabelText("Ask Copilot");
    fireEvent.change(input, { target: { value: "Which portal should I use?" } });
    fireEvent.submit(input.closest("form")!);

    await waitFor(() => {
      expect(
        screen.getByText("Matched Shravan Bal Seva on the official Maharashtra portal.")
      ).toBeInTheDocument();
      expect(screen.getByRole("link", { name: /Shravan Bal Seva/i })).toBeInTheDocument();
    });
  });

  it("enforces public offline cache TTL expiry and shows cached directory notice on network failure", async () => {
    const { writePublicSnapshot, readPublicSnapshot, PUBLIC_CACHE_TTL_MS } = await import(
      "../src/utils/offlineCache"
    );
    window.localStorage.setItem(LOCALE_STORAGE_KEY, "en-IN");

    writePublicSnapshot("schemes", [
      {
        id: "sch_cached_1",
        canonical_slug: "cached-pension",
        sector: "social_welfare",
        lifecycle_status: "WORKFLOW_READY",
        title: { translations: { "en-IN": "Cached Senior Pension" } },
      },
    ]);

    const fresh = readPublicSnapshot("schemes");
    expect(fresh?.isExpired).toBe(false);
    expect(fresh?.items).toHaveLength(1);

    // Expired snapshot must never be returned as current
    const expired = readPublicSnapshot("schemes", Date.now() + PUBLIC_CACHE_TTL_MS + 10_000);
    expect(expired?.isExpired).toBe(true);
    expect(expired?.items).toEqual([]);

    // Re-seed fresh cache and simulate offline network failure on /schemes
    writePublicSnapshot("schemes", [
      {
        id: "sch_cached_1",
        canonical_slug: "cached-pension",
        sector: "social_welfare",
        lifecycle_status: "WORKFLOW_READY",
        title: { translations: { "en-IN": "Cached Senior Pension" } },
      },
    ]);
    vi.spyOn(globalThis, "fetch").mockRejectedValue(new Error("Network offline"));

    render(<App />);
    fireEvent.click(screen.getByRole("link", { name: "Schemes" }));
    await waitFor(() => {
      expect(screen.getByText("Cached Senior Pension")).toBeInTheDocument();
      expect(screen.getByText(/Showing cached public directory/i)).toBeInTheDocument();
    });
  });
});
