import { useEffect, useRef, useState, type ChangeEvent } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import {
  analyzeDocumentUpload,
  confirmDocumentFacts,
  type CandidateDocumentFact,
  type DocumentAnalysisResponse,
} from "../api/documents";
import { synthesizeSpeech } from "../api/speech";
import { useSession } from "../state/SessionContext";

export function DocumentsPage() {
  const { t } = useTranslation();
  const { session, guestToken, locale } = useSession();

  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [fileName, setFileName] = useState<string | null>(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [analysis, setAnalysis] = useState<DocumentAnalysisResponse | null>(null);
  const [editableFacts, setEditableFacts] = useState<CandidateDocumentFact[]>([]);
  const [confirmNotice, setConfirmNotice] = useState<string | null>(null);
  const [playing, setPlaying] = useState(false);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  useEffect(() => {
    return () => {
      if (audioRef.current) {
        audioRef.current.pause();
        audioRef.current = null;
      }
    };
  }, []);

  const handleFileChange = async (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file || !session || !guestToken) return;

    setError(null);
    setConfirmNotice(null);
    setFileName(file.name);
    if (file.type.startsWith("image/") && typeof URL.createObjectURL === "function") {
      setPreviewUrl(URL.createObjectURL(file));
    } else {
      setPreviewUrl(null);
    }

    setAnalyzing(true);
    try {
      const res = await analyzeDocumentUpload(session.session_id, guestToken, file, locale);
      setAnalysis(res);
      setEditableFacts(res.candidate_facts);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not analyze document.");
    } finally {
      setAnalyzing(false);
    }
  };

  const handleListen = async () => {
    if (!analysis || !session || !guestToken) return;
    if (playing && audioRef.current) {
      audioRef.current.pause();
      setPlaying(false);
      return;
    }
    try {
      const synth = await synthesizeSpeech(
        session.session_id,
        guestToken,
        analysis.summary_explanation,
        { languageCode: locale, outputAudioCodec: "mp3" }
      );
      const audio = new Audio(`data:${synth.mime_type};base64,${synth.audio_base64}`);
      audioRef.current = audio;
      setPlaying(true);
      audio.onended = () => setPlaying(false);
      await audio.play();
    } catch {
      setPlaying(false);
    }
  };

  const handleConfirmFacts = async () => {
    if (!session || !guestToken || editableFacts.length === 0) return;
    setError(null);
    try {
      await confirmDocumentFacts(
        session.session_id,
        guestToken,
        editableFacts.map((f) => ({
          fact_key: f.fact_key,
          value: f.value,
          value_type: f.value_type,
        }))
      );
      setConfirmNotice(
        "Confirmed facts saved to your session and eligibility screening has been updated."
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to confirm extracted facts.");
    }
  };

  if (!session) {
    return (
      <section className="rounded-2xl border border-[#CAD9E4] bg-[#F5F9FC] p-6">
        <h1 className="text-xl font-bold text-[#1B365D]">{t("stages.documentsTitle")}</h1>
        <p className="mt-2 text-sm text-[#475569]">{t("stages.documentsDesc")}</p>
        <Link
          to="/"
          className="mt-4 inline-flex min-h-[44px] items-center rounded-xl bg-[#075A92] px-4 text-sm font-semibold text-white"
        >
          {t("nav.need")}
        </Link>
      </section>
    );
  }

  return (
    <div className="flex flex-col gap-5">
      <section className="rounded-2xl border border-[#CAD9E4] bg-[#F5F9FC] p-4 sm:p-6">
        <h1 className="text-xl font-bold text-[#1B365D] sm:text-2xl">
          {t("stages.documentsTitle")}
        </h1>
        <div className="mt-2 rounded-xl border border-[#F59E0B]/40 bg-amber-50 px-3.5 py-2.5 text-xs text-[#92400E]">
          <strong>Privacy Notice:</strong> Do not upload real Aadhaar numbers, banking credentials,
          OTPs, or sensitive medical records. Use public government notices, forms, or clearly
          labelled synthetic samples. Raw uploads are never stored.
        </div>

        <div className="mt-4 flex flex-wrap gap-3">
          <label className="inline-flex min-h-[48px] cursor-pointer items-center rounded-xl bg-[#075A92] px-4 text-sm font-semibold text-white hover:bg-[#054673]">
            <span>Upload Image or PDF</span>
            <input
              type="file"
              accept="image/jpeg,image/png,image/webp,application/pdf"
              onChange={(e) => void handleFileChange(e)}
              className="sr-only"
            />
          </label>
          <label className="inline-flex min-h-[48px] cursor-pointer items-center rounded-xl border border-[#0D6862]/40 bg-white px-4 text-sm font-semibold text-[#0D6862]">
            <span>Take Photo (Camera)</span>
            <input
              type="file"
              accept="image/*"
              capture="environment"
              onChange={(e) => void handleFileChange(e)}
              className="sr-only"
            />
          </label>
        </div>

        {fileName && (
          <div className="mt-3 text-xs text-[#475569]">
            Selected: <strong className="text-[#1B365D]">{fileName}</strong>
          </div>
        )}

        {previewUrl && (
          <div className="mt-3">
            <img
              src={previewUrl}
              alt="Uploaded document preview"
              className="max-h-56 rounded-xl border border-[#CAD9E4] object-contain"
            />
          </div>
        )}

        {analyzing && (
          <p role="status" className="mt-4 text-sm font-medium text-[#075A92]">
            Interpreting document ephemerally...
          </p>
        )}

        {error && (
          <div
            role="alert"
            className="mt-4 rounded-xl border border-[#B91C1C]/30 bg-red-50 px-3.5 py-2.5 text-xs font-medium text-[#B91C1C]"
          >
            {error}
          </div>
        )}

        {analysis && (
          <div className="mt-5 flex flex-col gap-4 rounded-xl border border-[#CAD9E4] bg-white p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="text-sm font-bold text-[#1B365D]">
                Type: {analysis.document_type}
              </span>
              <span
                className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                  analysis.readability === "clear"
                    ? "bg-emerald-50 text-emerald-800"
                    : analysis.readability === "partial"
                      ? "bg-amber-50 text-amber-800"
                      : "bg-red-50 text-red-800"
                }`}
              >
                Readability: {analysis.readability}
              </span>
            </div>

            {analysis.recapture_guidance && (
              <div
                role="alert"
                className="rounded-xl border border-[#B91C1C]/30 bg-red-50 px-3 py-2 text-xs text-[#B91C1C]"
              >
                <strong>Recapture Guidance:</strong> {analysis.recapture_guidance}
              </div>
            )}

            <div>
              <p className="text-sm text-[#1B365D]">{analysis.summary_explanation}</p>
              <button
                type="button"
                onClick={() => void handleListen()}
                className="mt-2 min-h-[36px] cursor-pointer rounded-lg border border-[#0D6862]/30 bg-[#F5F9FC] px-3 text-xs font-semibold text-[#0D6862]"
              >
                {playing ? t("needIntake.stopAudio") : t("needIntake.playAudio")}
              </button>
            </div>

            {analysis.extracted_dates.length > 0 && (
              <div className="text-xs text-[#475569]">
                <p className="font-bold text-[#1B365D]">
                  Document-Extracted Dates (Not Catalogue-Verified)
                </p>
                <ul className="mt-1 list-disc pl-5">
                  {analysis.extracted_dates.map((d, idx) => (
                    <li key={`${d.label}_${idx}`}>
                      {d.label}: <strong>{d.value}</strong> ({d.confidence} confidence)
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {editableFacts.length > 0 && (
              <div className="flex flex-col gap-2 border-t border-[#CAD9E4] pt-3">
                <p className="text-xs font-bold text-[#1B365D]">
                  Review & Edit Extracted Candidate Facts Before Confirming
                </p>
                {editableFacts.map((fact, idx) => (
                  <div key={`${fact.fact_key}_${idx}`} className="flex flex-wrap items-center gap-2">
                    <span className="min-w-[140px] text-xs font-semibold text-[#475569]">
                      {fact.fact_key}
                    </span>
                    <input
                      type="text"
                      value={String(fact.value ?? "")}
                      onChange={(e) => {
                        const val = e.target.value;
                        setEditableFacts((prev) =>
                          prev.map((item, i) => (i === idx ? { ...item, value: val } : item))
                        );
                      }}
                      aria-label={`Edit ${fact.fact_key}`}
                      className="min-h-[38px] flex-1 rounded-lg border border-[#CAD9E4] px-2.5 text-xs text-[#1B365D]"
                    />
                  </div>
                ))}
                <button
                  type="button"
                  onClick={() => void handleConfirmFacts()}
                  className="mt-1 min-h-[44px] self-start cursor-pointer rounded-xl bg-[#075A92] px-4 text-xs font-semibold text-white hover:bg-[#054673]"
                >
                  Confirm Selected Facts for Eligibility
                </button>
              </div>
            )}

            {confirmNotice && (
              <p className="rounded-lg bg-emerald-50 px-3 py-2 text-xs font-semibold text-emerald-800">
                {confirmNotice}
              </p>
            )}

            <p className="text-[11px] text-[#475569]">{analysis.notice}</p>
          </div>
        )}
      </section>
    </div>
  );
}
