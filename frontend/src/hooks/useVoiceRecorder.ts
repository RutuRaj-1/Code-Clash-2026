import { useCallback, useEffect, useRef, useState } from "react";

export const MAX_RECORDING_SECONDS = 28;
const PREFERRED_MIME_TYPES = [
  "audio/webm;codecs=opus",
  "audio/webm",
  "audio/mp4",
  "audio/ogg;codecs=opus",
  "audio/ogg",
];

export type RecorderErrorCode =
  | "mic_denied"
  | "mic_not_found"
  | "unsupported_browser"
  | "capture_failed";

export interface RecordedAudio {
  blob: Blob;
  durationSeconds: number;
}

function selectSupportedMimeType(): string | undefined {
  if (typeof MediaRecorder === "undefined") return undefined;
  if (typeof MediaRecorder.isTypeSupported !== "function") return undefined;
  return PREFERRED_MIME_TYPES.find((mime) => MediaRecorder.isTypeSupported(mime));
}

export function useVoiceRecorder() {
  const [isRecording, setIsRecording] = useState(false);
  const [elapsedSeconds, setElapsedSeconds] = useState(0);
  const [errorCode, setErrorCode] = useState<RecorderErrorCode | null>(null);

  const recorderRef = useRef<MediaRecorder | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const timerRef = useRef<number | null>(null);
  const startedAtRef = useRef<number>(0);
  const resolveStopRef = useRef<((audio: RecordedAudio | null) => void) | null>(null);

  const cleanupMedia = useCallback(() => {
    if (timerRef.current !== null) {
      window.clearInterval(timerRef.current);
      timerRef.current = null;
    }
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
    recorderRef.current = null;
    setIsRecording(false);
  }, []);

  useEffect(() => cleanupMedia, [cleanupMedia]);

  const stopRecording = useCallback((): Promise<RecordedAudio | null> => {
    const recorder = recorderRef.current;
    if (!recorder || recorder.state === "inactive") {
      cleanupMedia();
      return Promise.resolve(null);
    }
    return new Promise((resolve) => {
      resolveStopRef.current = resolve;
      recorder.stop();
    });
  }, [cleanupMedia]);

  const startRecording = useCallback(async (): Promise<boolean> => {
    setErrorCode(null);
    if (
      typeof navigator === "undefined" ||
      !navigator.mediaDevices ||
      typeof navigator.mediaDevices.getUserMedia !== "function" ||
      typeof MediaRecorder === "undefined"
    ) {
      setErrorCode("unsupported_browser");
      return false;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
        },
      });
      streamRef.current = stream;
      chunksRef.current = [];

      const mimeType = selectSupportedMimeType();
      const options: MediaRecorderOptions = { audioBitsPerSecond: 24000 };
      if (mimeType) options.mimeType = mimeType;

      const recorder = new MediaRecorder(stream, options);
      recorderRef.current = recorder;
      startedAtRef.current = Date.now();
      setElapsedSeconds(0);
      setIsRecording(true);

      recorder.ondataavailable = (event: BlobEvent) => {
        if (event.data && event.data.size > 0) {
          chunksRef.current.push(event.data);
        }
      };

      recorder.onstop = () => {
        const durationSeconds = Math.max(0.2, (Date.now() - startedAtRef.current) / 1000);
        const blobType = recorder.mimeType || mimeType || "audio/webm";
        const blob = new Blob(chunksRef.current, { type: blobType });
        chunksRef.current = [];
        cleanupMedia();
        const resolver = resolveStopRef.current;
        resolveStopRef.current = null;
        if (resolver) {
          resolver(blob.size > 0 ? { blob, durationSeconds } : null);
        }
      };

      recorder.onerror = () => {
        setErrorCode("capture_failed");
        cleanupMedia();
        const resolver = resolveStopRef.current;
        resolveStopRef.current = null;
        if (resolver) resolver(null);
      };

      recorder.start(250);
      timerRef.current = window.setInterval(() => {
        const secs = Math.floor((Date.now() - startedAtRef.current) / 1000);
        setElapsedSeconds(secs);
        if (secs >= MAX_RECORDING_SECONDS && recorderRef.current?.state === "recording") {
          recorderRef.current.stop();
        }
      }, 250);

      return true;
    } catch (err) {
      cleanupMedia();
      const name = err instanceof Error ? err.name : "";
      if (name === "NotAllowedError" || name === "PermissionDeniedError") {
        setErrorCode("mic_denied");
      } else if (name === "NotFoundError" || name === "DevicesNotFoundError") {
        setErrorCode("mic_not_found");
      } else {
        setErrorCode("capture_failed");
      }
      return false;
    }
  }, [cleanupMedia]);

  return {
    isRecording,
    elapsedSeconds,
    maxSeconds: MAX_RECORDING_SECONDS,
    errorCode,
    clearError: () => setErrorCode(null),
    startRecording,
    stopRecording,
  };
}
