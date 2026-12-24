import { useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useParams } from "react-router-dom";
import { fetchServiceDetail, type ServiceDetailResponse } from "../api/shortlist";
import { synthesizeSpeech } from "../api/speech";
import { useSession } from "../state/SessionContext";

function resolveMap(map: Record<string, string>, locale: string, fallback = ""): string {
  return map[locale] || map["en-IN"] || Object.values(map)[0] || fallback;
}

export function ServiceDetailPage() {
  const { serviceId = "" } = useParams<{ serviceId: string }>();
  const { t } = useTranslation();
  const { session, guestToken, locale } = useSession();

  const [detail, setDetail] = useState<ServiceDetailResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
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

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);
    fetchServiceDetail(serviceId)
      .then((res) => {
        if (active) setDetail(res);
      })
      .catch((err) => {
        if (active) setError(err instanceof Error ? err.message : "Failed to load service");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [serviceId]);

  const handleListen = async () => {
    if (!detail || !session || !guestToken) return;
    if (playing && audioRef.current) {
      audioRef.current.pause();
      setPlaying(false);
      return;
    }
    const text = `${resolveMap(detail.title, locale, detail.canonical_slug)}. ${resolveMap(
      detail.purpose,
      locale,
      ""
    )}`;
    try {
      const synth = await synthesizeSpeech(session.session_id, guestToken, text, {
        languageCode: locale,
        outputAudioCodec: "mp3",
      });
      const audio = new Audio(`data:${synth.mime_type};base64,${synth.audio_base64}`);
      audioRef.current = audio;
      setPlaying(true);
      audio.onended = () => setPlaying(false);
      await audio.play();
    } catch {
      setPlaying(false);
    }
  };

  if (loading) {
    return <p className="text-sm text-[#475569]">{t("discovery.loading")}</p>;
  }
  if (error || !detail) {
    return (
      <div role="alert" className="rounded-xl border border-[#B91C1C]/30 bg-red-50 p-4 text-sm text-[#B91C1C]">
        {error ?? "Published government service not found."}
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-5">
      <section className="rounded-2xl border border-[#CAD9E4] bg-[#F5F9FC] p-4 sm:p-6">
        <span className="rounded-full border border-[#0D6862]/25 bg-white px-2.5 py-0.5 text-xs font-semibold text-[#0D6862]">
          {detail.lifecycle_status} · {detail.service_category}
        </span>
        <h1 className="mt-2 text-xl font-bold text-[#1B365D] sm:text-2xl">
          {resolveMap(detail.title, locale, detail.canonical_slug)}
        </h1>
        <p className="mt-2 text-sm text-[#475569]">
          {resolveMap(detail.purpose, locale, "Purpose pending verification.")}
        </p>

        <div className="mt-4 flex flex-wrap gap-2">
          {session && guestToken && (
            <button
              type="button"
              onClick={() => void handleListen()}
              className="min-h-[44px] cursor-pointer rounded-xl border border-[#0D6862]/30 bg-white px-4 text-xs font-semibold text-[#0D6862]"
            >
              {playing ? t("needIntake.stopAudio") : t("needIntake.playAudio")}
            </button>
          )}
          <Link
            to="/services"
            className="inline-flex min-h-[44px] items-center rounded-xl border border-[#CAD9E4] bg-white px-4 text-xs font-semibold text-[#1B365D]"
          >
            Back to Services
          </Link>
        </div>

        <div className="mt-5 grid gap-4 sm:grid-cols-2">
          <div className="rounded-xl border border-[#CAD9E4] bg-white p-4">
            <h2 className="text-sm font-bold text-[#1B365D]">Fees & Processing Time</h2>
            <p className="mt-1 text-xs text-[#475569]">
              Fees:{" "}
              {detail.fees?.amount_inr !== undefined && detail.fees?.amount_inr !== null
                ? `INR ${String(detail.fees.amount_inr)}`
                : "Unknown / varies by authority"}
            </p>
            <p className="mt-1 text-xs text-[#475569]">
              Processing:{" "}
              {detail.processing_time?.days_min !== undefined
                ? `${String(detail.processing_time.days_min)}–${String(detail.processing_time.days_max ?? detail.processing_time.days_min)} days`
                : "Unknown / varies by authority"}
            </p>
          </div>
          <div className="rounded-xl border border-[#CAD9E4] bg-white p-4">
            <h2 className="text-sm font-bold text-[#1B365D]">Department & Channels</h2>
            <p className="mt-1 text-xs text-[#475569]">
              {detail.department || "Department not specified"}
            </p>
            <p className="mt-1 text-xs text-[#475569]">
              Channels:{" "}
              {detail.official_channels.length > 0
                ? detail.official_channels.join(", ")
                : "Not specified"}
            </p>
          </div>
        </div>

        {detail.sources.length > 0 && (
          <div className="mt-4 rounded-xl border border-[#CAD9E4] bg-white p-4">
            <h2 className="text-sm font-bold text-[#1B365D]">Official Source Evidence</h2>
            <ul className="mt-2 flex flex-col gap-1 text-xs text-[#475569]">
              {detail.sources.map((src) => (
                <li key={src.source_id}>
                  <span className="font-semibold text-[#1B365D]">{src.authority || src.source_id}</span>
                  {src.official_url && (
                    <>
                      {" · "}
                      <a
                        href={src.official_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="font-semibold text-[#075A92] underline"
                      >
                        {src.official_url} ↗
                      </a>
                    </>
                  )}
                </li>
              ))}
            </ul>
          </div>
        )}

        <p className="mt-4 text-xs text-[#475569]">{detail.disclaimer}</p>
      </section>
    </div>
  );
}
