import { useEffect, useRef, useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { useLocation } from "react-router-dom";
import {
  fetchCopilotHistory,
  sendCopilotMessage,
  type CopilotTurnResponse,
} from "../api/copilot";
import { synthesizeSpeech, transcribeAudio } from "../api/speech";
import { useVoiceRecorder } from "../hooks/useVoiceRecorder";
import { useSession } from "../state/SessionContext";

interface DrawerMsg {
  id: string;
  role: "citizen" | "assistant";
  text: string;
  meta?: Partial<CopilotTurnResponse>;
}

function inferStageFromPath(pathname: string): string {
  if (pathname.startsWith("/eligibility")) return "eligibility";
  if (pathname.startsWith("/documents")) return "document_resolution";
  if (pathname.startsWith("/apply")) return "application_guide";
  if (pathname.startsWith("/follow-up")) return "follow_up";
  if (pathname.startsWith("/schemes/")) return "scheme_details";
  return "need_intake";
}

export function CopilotDrawer() {
  const { t } = useTranslation();
  const { pathname } = useLocation();
  const { session, guestToken, locale } = useSession();
  const recorder = useVoiceRecorder();

  const [open, setOpen] = useState(false);
  const [messages, setMessages] = useState<DrawerMsg[]>([]);
  const [draft, setDraft] = useState("");
  const [sending, setSending] = useState(false);
  const [transcribing, setTranscribing] = useState(false);
  const [playingId, setPlayingId] = useState<string | null>(null);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  useEffect(() => {
    return () => {
      if (audioRef.current) {
        audioRef.current.pause();
        audioRef.current = null;
      }
    };
  }, []);

  useEffect(() => {
    if (!open || !session || !guestToken) return;
    fetchCopilotHistory(session.session_id, guestToken)
      .then((hist) => {
        if (hist.length > 0) {
          setMessages(
            hist.map((h) => ({
              id: h.turn_id,
              role: h.role,
              text: h.text,
              meta: { citations: h.citations, abstained: h.abstained, tool_used: h.tool_used ?? undefined },
            }))
          );
        }
      })
      .catch(() => {
        // ignore
      });
  }, [open, session, guestToken]);

  if (!session || !guestToken) return null;

  const handleMic = async () => {
    if (!recorder.isRecording) {
      await recorder.startRecording();
      return;
    }
    const rec = await recorder.stopRecording();
    if (!rec) return;
    setTranscribing(true);
    try {
      const stt = await transcribeAudio(session.session_id, guestToken, rec.blob, {
        languageCode: locale,
        mode: "codemix",
        durationSeconds: rec.durationSeconds,
      });
      if (stt.transcript.trim()) {
        setDraft(stt.transcript.trim());
      }
    } finally {
      setTranscribing(false);
    }
  };

  const handleListen = async (id: string, text: string) => {
    if (playingId === id && audioRef.current) {
      audioRef.current.pause();
      setPlayingId(null);
      return;
    }
    try {
      const synth = await synthesizeSpeech(session.session_id, guestToken, text, {
        languageCode: locale,
        outputAudioCodec: "mp3",
      });
      const audio = new Audio(`data:${synth.mime_type};base64,${synth.audio_base64}`);
      audioRef.current = audio;
      setPlayingId(id);
      audio.onended = () => setPlayingId(null);
      await audio.play();
    } catch {
      setPlayingId(null);
    }
  };

  const handleSend = async (e: FormEvent) => {
    e.preventDefault();
    const trimmed = draft.trim();
    if (!trimmed) return;
    setSending(true);
    setMessages((prev) => [...prev, { id: `u_${Date.now()}`, role: "citizen", text: trimmed }]);
    setDraft("");
    try {
      const res = await sendCopilotMessage(
        session.session_id,
        guestToken,
        trimmed,
        inferStageFromPath(pathname),
        locale
      );
      setMessages((prev) => [
        ...prev,
        { id: res.turn_id, role: "assistant", text: res.reply, meta: res },
      ]);
    } catch {
      setMessages((prev) => [
        ...prev,
        {
          id: `err_${Date.now()}`,
          role: "assistant",
          text: "Assistant is temporarily unavailable. Please use the stage controls on screen.",
        },
      ]);
    } finally {
      setSending(false);
    }
  };

  return (
    <>
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        className="fixed right-4 bottom-4 z-30 min-h-[48px] cursor-pointer rounded-full bg-[#0D6862] px-4 text-xs font-bold text-white shadow-lg hover:bg-[#094e4a]"
      >
        {open ? "Close Copilot" : "Ask Copilot"}
      </button>

      {open && (
        <aside
          aria-label="JANSETU AI Citizen Copilot"
          className="fixed right-4 bottom-20 z-30 flex max-h-[70vh] w-[min(92vw,380px)] flex-col rounded-2xl border border-[#CAD9E4] bg-white shadow-xl"
        >
          <div className="border-b border-[#CAD9E4] bg-[#F5F9FC] px-4 py-3">
            <h2 className="text-sm font-bold text-[#1B365D]">JANSETU AI Copilot</h2>
            <p className="text-[11px] text-[#475569]">
              Grounded guidance · Stage: {inferStageFromPath(pathname)}
            </p>
          </div>

          <div className="flex flex-1 flex-col gap-2 overflow-y-auto p-3 text-xs">
            {messages.length === 0 && (
              <p className="text-[#475569]">
                Ask about your eligibility, missing documents, prerequisite services, or next steps.
              </p>
            )}
            {messages.map((m) => (
              <div
                key={m.id}
                className={`rounded-xl p-2.5 ${
                  m.role === "citizen"
                    ? "ml-6 bg-[#E3F2FD] text-[#1B365D]"
                    : "mr-6 border border-[#CAD9E4] bg-[#F5F9FC] text-[#1B365D]"
                }`}
              >
                <p>{m.text}</p>
                {m.meta?.citations && m.meta.citations.length > 0 && (
                  <div className="mt-1.5 flex flex-wrap gap-2">
                    {m.meta.citations.map((c, idx) =>
                      c.official_url ? (
                        <a
                          key={idx}
                          href={c.official_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="text-[11px] font-semibold text-[#075A92] underline"
                        >
                          {c.label} ↗
                        </a>
                      ) : null
                    )}
                  </div>
                )}
                {m.role === "assistant" && (
                  <button
                    type="button"
                    onClick={() => void handleListen(m.id, m.text)}
                    className="mt-1.5 text-[11px] font-semibold text-[#0D6862] underline"
                  >
                    {playingId === m.id ? t("needIntake.stopAudio") : t("needIntake.playAudio")}
                  </button>
                )}
              </div>
            ))}
          </div>

          <form onSubmit={(e) => void handleSend(e)} className="flex gap-1.5 border-t border-[#CAD9E4] p-2.5">
            <input
              type="text"
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
              placeholder="Ask a question..."
              aria-label="Ask Copilot"
              className="min-h-[40px] flex-1 rounded-xl border border-[#CAD9E4] px-2.5 text-xs text-[#1B365D]"
            />
            <button
              type="button"
              disabled={transcribing}
              onClick={() => void handleMic()}
              className="min-h-[40px] cursor-pointer rounded-xl border border-[#0D6862]/40 px-2.5 text-xs font-semibold text-[#0D6862]"
            >
              {recorder.isRecording ? "Stop" : "Mic"}
            </button>
            <button
              type="submit"
              disabled={sending || !draft.trim()}
              className="min-h-[40px] cursor-pointer rounded-xl bg-[#075A92] px-3 text-xs font-semibold text-white disabled:opacity-50"
            >
              Send
            </button>
          </form>
        </aside>
      )}
    </>
  );
}
