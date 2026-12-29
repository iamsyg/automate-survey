import { useCallback, useEffect, useRef, useState } from "react";
import { surveyService } from "../services/surveyService";
import { voiceService } from "../services/voiceService";
import type { Survey } from "../types/survey";
import type { ConversationState, TurnResult, VoiceLanguage, VoiceMessage, VoiceSession } from "../types/voice";

type ConnectionStatus = "idle" | "connecting" | "connected" | "completed" | "error";

interface RecognitionResultLike {
  readonly length: number;
  readonly [index: number]: { readonly transcript: string };
}

interface RecognitionEventLike {
  readonly results: RecognitionResultLike;
}

interface BrowserSpeechRecognition {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  onresult: ((event: RecognitionEventLike) => void) | null;
  onerror: (() => void) | null;
  start(): void;
  stop(): void;
}

type SpeechRecognitionConstructor = new () => BrowserSpeechRecognition;
type SpeechRecognitionWindow = Window & {
  SpeechRecognition?: SpeechRecognitionConstructor;
  webkitSpeechRecognition?: SpeechRecognitionConstructor;
};

const STATE_LABELS: Record<ConversationState, string> = {
  INITIAL_GREETING: "Greeting",
  LANGUAGE_SELECTION: "Language selection",
  PURPOSE_AND_CONSENT: "Purpose & consent",
  QUESTIONNAIRE: "Questionnaire",
  ANSWER_CAPTURE: "Listening…",
  ANSWER_CONFIRMATION: "Confirming answer",
  COMPLETED: "Completed",
};

export default function VoiceTest({ initialSession, inviteToken }: { initialSession?: VoiceSession; inviteToken?: string }) {
  // Survey selection
  const [surveys, setSurveys] = useState<Survey[]>([]);
  const [surveyId, setSurveyId] = useState<number | "">("");

  // Session
  const [session, setSession] = useState<VoiceSession | null>(null);
  const [messages, setMessages] = useState<VoiceMessage[]>([]);
  const [state, setState] = useState<ConversationState>("INITIAL_GREETING");
  const [status, setStatus] = useState<ConnectionStatus>("idle");
  const [error, setError] = useState<string | null>(null);
  const [audioUrl, setAudioUrl] = useState<string | null>(null);
  const [playbackBlocked, setPlaybackBlocked] = useState(false);
  const [audioUnavailable, setAudioUnavailable] = useState(false);
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const completedRef = useRef(false);

  // Text fallback (testing without mic)
  const [textInput, setTextInput] = useState("");
  const [textSending, setTextSending] = useState(false);
  const [languages, setLanguages] = useState<VoiceLanguage[]>([]);
  const [selectedLanguage, setSelectedLanguage] = useState("");
  const [languageListError, setLanguageListError] = useState(false);

  // Microphone
  const [micPermission, setMicPermission] = useState<"unknown" | "granted" | "denied">("unknown");
  const [recording, setRecording] = useState(false);
  const [transcribing, setTranscribing] = useState(false);
  const [liveTranscript, setLiveTranscript] = useState("");
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const audioChunksRef = useRef<Blob[]>([]);
  const liveRecognitionRef = useRef<BrowserSpeechRecognition | null>(null);
  const discardRecordingRef = useRef(false);

  // WebSocket
  const wsRef = useRef<WebSocket | null>(null);
  const mountedRef = useRef(false);

  // Scroll
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (initialSession) return;
    surveyService.list(1, 100).then((r) => setSurveys(r.items)).catch(() => {});
  }, [initialSession]);

  useEffect(() => {
    voiceService.listLanguages().then(setLanguages).catch(() => setLanguageListError(true));
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
      // StrictMode may immediately remount effects. Release resources only on a real unmount.
      window.setTimeout(() => {
        if (mountedRef.current) return;
        liveRecognitionRef.current?.stop();
        if (mediaRecorderRef.current?.state === "recording") mediaRecorderRef.current.stop();
        wsRef.current?.close();
        wsRef.current = null;
        audioRef.current?.pause();
      }, 0);
    };
  }, []);

  useEffect(() => () => { if (audioUrl) URL.revokeObjectURL(audioUrl); }, [audioUrl]);

  useEffect(() => {
    if (!initialSession) return;
    // React development StrictMode mounts effects twice. Start after its cleanup.
    const timer = window.setTimeout(() => connectSession(initialSession), 0);
    return () => window.clearTimeout(timer);
  }, [initialSession?.id]);

  // ── Start session ────────────────────────────────────────────────────────

  async function startSession() {
    if (!surveyId) return;
    setError(null);
    setStatus("connecting");
    setMessages([]);
    setLiveTranscript("");

    try {
      const s = await voiceService.createSession(Number(surveyId));
      connectSession(s);
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { error?: string } } })?.response?.data?.error ??
        "Failed to start session.";
      setError(msg);
      setStatus("error");
    }
  }

  // ── Stop session ─────────────────────────────────────────────────────────

  async function stopSession() {
    const activeSession = session;
    discardRecordingRef.current = true;
    liveRecognitionRef.current?.stop();
    liveRecognitionRef.current = null;
    if (mediaRecorderRef.current?.state === "recording") mediaRecorderRef.current.stop();
    setRecording(false);
    setTranscribing(false);
    setLiveTranscript("");
    if (activeSession) {
      try {
        await voiceService.stopSession(activeSession.id, inviteToken);
      } catch {
        setError("The browser session ended, but the backend could not save its stopped status.");
      }
    }
    completedRef.current = true;
    wsRef.current?.close();
    wsRef.current = null;
    setStatus(inviteToken ? "completed" : "idle");
    setSession(null);
    if (!inviteToken) setMessages([]);
  }

  // ── Handle turn result ────────────────────────────────────────────────────

  const handleTurnResult = useCallback((result: TurnResult) => {
    setTranscribing(false);
    if (result.transcript) setLiveTranscript("");
    if (result.state) setState(result.state);
    if (result.language) setSession((previous) => previous ? { ...previous, language: result.language! } : previous);

    if (result.error) {
      setLiveTranscript("");
      setError(result.error);
      if (!result.retryable) setStatus("error");
      return;
    }
    setError(null);

    if (result.transcript) {
      setMessages((prev) => [
        ...prev,
        {
          id: Date.now(),
          role: "respondent",
          content: result.transcript!,
          question_key: null,
          created_at: new Date().toISOString(),
        },
      ]);
    }

    if (result.agent_text) {
      setMessages((prev) => {
        // The opening greeting is already included in the session response; the
        // WebSocket sends it again so the browser can play its audio.
        if (result.transcript === null && prev.some((message) => message.role === "agent" && message.content === result.agent_text)) {
          return prev;
        }
        return [
          ...prev,
          {
            id: Date.now() + 1,
            role: "agent",
            content: result.agent_text,
            question_key: null,
            created_at: new Date().toISOString(),
          },
        ];
      });
    }

    if (result.agent_audio_b64) {
      playAudio(result.agent_audio_b64);
    }
    setAudioUnavailable(Boolean(result.agent_text && !result.agent_audio_b64));

    if (result.completed) {
      completedRef.current = true;
      setStatus("completed");
      wsRef.current?.close();
    }
  }, []);

  function connectSession(s: VoiceSession) {
    if (wsRef.current && (wsRef.current.readyState === WebSocket.OPEN || wsRef.current.readyState === WebSocket.CONNECTING)) return;
    setError(null);
    completedRef.current = false;
    setSession(s);
    setState(s.state as ConversationState);
    setMessages(s.messages as VoiceMessage[]);
    setStatus("connecting");
    const ws = voiceService.openWebSocket(s.id, inviteToken);
    wsRef.current = ws;
    ws.onopen = () => {
      if (wsRef.current === ws) setStatus("connected");
    };
    ws.onmessage = (event) => {
      if (wsRef.current === ws) handleTurnResult(JSON.parse(event.data) as TurnResult);
    };
    ws.onerror = () => {
      if (wsRef.current !== ws) return;
      setError("WebSocket connection error.");
      setStatus("error");
    };
    ws.onclose = () => {
      if (wsRef.current !== ws) return;
      if (!completedRef.current) {
        setError("The voice connection closed. Return to the invitation or contact the survey operator.");
        setStatus("error");
      }
    };
  }

  // ── Audio playback ────────────────────────────────────────────────────────

  function playAudio(b64: string) {
    const binary = atob(b64);
    const bytes = new Uint8Array(binary.length);
    for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i);
    const blob = new Blob([bytes], { type: "audio/wav" });
    const url = URL.createObjectURL(blob);
    audioRef.current?.pause();
    const audio = new Audio(url);
    audioRef.current = audio;
    setAudioUrl(url);
    setPlaybackBlocked(false);
    audio.play().catch(() => setPlaybackBlocked(true));
  }

  function replayAudio() {
    if (!audioRef.current) return;
    audioRef.current.currentTime = 0;
    audioRef.current.play().then(() => setPlaybackBlocked(false)).catch(() => setPlaybackBlocked(true));
  }

  // ── Microphone ────────────────────────────────────────────────────────────

  async function requestMic() {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      stream.getTracks().forEach((track) => track.stop());
      setMicPermission("granted");
    } catch {
      setMicPermission("denied");
    }
  }

  async function startRecording() {
    if (mediaRecorderRef.current?.state === "recording") return;
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      if (!MediaRecorder.isTypeSupported("audio/webm")) {
        stream.getTracks().forEach((track) => track.stop());
        setError("This browser does not support WebM microphone recording. Try Chrome or Edge.");
        return;
      }
      const recorder = new MediaRecorder(stream, { mimeType: "audio/webm" });
      audioChunksRef.current = [];
      setLiveTranscript("");
      setTranscribing(false);
      recorder.ondataavailable = (e) => {
        if (e.data.size > 0) audioChunksRef.current.push(e.data);
      };
      recorder.onstop = async () => {
        liveRecognitionRef.current?.stop();
        liveRecognitionRef.current = null;
        if (discardRecordingRef.current) {
          discardRecordingRef.current = false;
          setRecording(false);
          stream.getTracks().forEach((t) => t.stop());
          return;
        }
        const blob = new Blob(audioChunksRef.current, { type: "audio/webm" });
        const buffer = await blob.arrayBuffer();
        if (wsRef.current?.readyState === WebSocket.OPEN) {
          wsRef.current.send(buffer);
          setTranscribing(true);
        } else {
          setError("The voice connection closed before the recording could be sent.");
        }
        setRecording(false);
        stream.getTracks().forEach((t) => t.stop());
      };
      recorder.start();
      discardRecordingRef.current = false;
      mediaRecorderRef.current = recorder;
      setRecording(true);

      const speechWindow = window as SpeechRecognitionWindow;
      const Recognition = speechWindow.SpeechRecognition ?? speechWindow.webkitSpeechRecognition;
      if (Recognition) {
        const recognition = new Recognition();
        recognition.lang = session?.language === "hinglish" ? "hi-IN" : session?.language ?? "en-IN";
        recognition.continuous = true;
        recognition.interimResults = true;
        recognition.onresult = (event) => {
          const text = Array.from({ length: event.results.length }, (_, index) => event.results[index].transcript).join(" ").trim();
          setLiveTranscript(text);
        };
        recognition.onerror = () => {};
        try {
          recognition.start();
          liveRecognitionRef.current = recognition;
        } catch {
          // Sarvam's final transcript remains available when browser live preview cannot start.
        }
      }
    } catch {
      setError("Could not access microphone.");
    }
  }

  function stopRecording() {
    if (mediaRecorderRef.current?.state === "recording") {
      mediaRecorderRef.current.stop();
      setRecording(false);
    }
  }

  // ── Text turn fallback ────────────────────────────────────────────────────

  async function sendTextTurn() {
    if (!session || !textInput.trim()) return;
    setTextSending(true);
    setError(null);
    try {
      const result = await voiceService.textTurn(session.id, textInput.trim(), inviteToken);
      if (!result.error) setTextInput("");
      handleTurnResult(result);
    } catch {
      setError("Failed to send message.");
    } finally {
      setTextSending(false);
    }
  }

  async function chooseLanguage() {
    if (!session || !selectedLanguage || textSending) return;
    setTextSending(true);
    setError(null);
    try {
      const language = languages.find((item) => item.code === selectedLanguage);
      if (!language) return;
      const result = await voiceService.textTurn(session.id, language.name, inviteToken);
      handleTurnResult(result);
    } catch {
      setError("Could not select the language. Please try again.");
    } finally {
      setTextSending(false);
    }
  }

  // ── Render ────────────────────────────────────────────────────────────────

  const isActive = status === "connected";
  const speechWindow = window as SpeechRecognitionWindow;
  const liveTranscriptionAvailable = Boolean(speechWindow.SpeechRecognition ?? speechWindow.webkitSpeechRecognition);

  return (
    <div className="max-w-2xl space-y-5">
      <div>
        <h2 className="text-xl font-semibold">{inviteToken ? "Survey session" : "Voice Test"}</h2>
        <p className="text-sm text-gray-500 mt-1">
          Browser-based voice conversation — no phone call required.
        </p>
      </div>

      {/* Config */}
      {!initialSession && status === "idle" && (
        <div className="bg-white border border-gray-200 rounded-lg p-5 space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Survey</label>
            <select
              value={surveyId}
              onChange={(e) => setSurveyId(Number(e.target.value) || "")}
              className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <option value="">Select a survey…</option>
              {surveys.map((s) => (
                <option key={s.id} value={s.id}>{s.name}</option>
              ))}
            </select>
          </div>

          {micPermission === "unknown" && (
            <button
              onClick={requestMic}
              className="text-sm text-blue-600 hover:underline"
            >
              Grant microphone permission
            </button>
          )}
          {micPermission === "denied" && (
            <p className="text-sm text-yellow-600">
              Microphone denied — you can still use the text input below.
            </p>
          )}
          {micPermission === "granted" && (
            <p className="text-sm text-green-600">✓ Microphone ready</p>
          )}

          <button
            onClick={startSession}
            disabled={!surveyId}
            className="px-4 py-2 bg-blue-600 text-white text-sm font-medium rounded-md hover:bg-blue-700 disabled:opacity-50"
          >
            Start Voice Session
          </button>
        </div>
      )}

      {/* Status bar */}
      {status !== "idle" && (
        <div className="flex items-center justify-between bg-white border border-gray-200 rounded-lg px-4 py-3">
          <div className="flex items-center gap-3">
            <span className={`h-2.5 w-2.5 rounded-full ${
              status === "connected" ? "bg-green-500 animate-pulse" :
              status === "completed" ? "bg-blue-500" :
              status === "error" ? "bg-red-500" : "bg-gray-400"
            }`} />
            <span className="text-sm font-medium">
              {status === "connecting" ? "Connecting…" :
               status === "connected" ? STATE_LABELS[state] :
               status === "completed" ? "Session completed" :
               status === "error" ? "Error" : ""}
            </span>
          </div>
          <button
            onClick={stopSession}
            className="text-xs text-red-600 hover:text-red-800 border border-red-200 rounded px-2 py-1"
          >
            End session
          </button>
        </div>
      )}

      {/* Error */}
      {error && (
        <p role="alert" className="text-sm text-red-600 bg-red-50 border border-red-200 rounded px-3 py-2">
          {error}
        </p>
      )}
      {audioUrl && <div className="space-y-1 text-sm text-gray-600">
        {playbackBlocked && <p role="status">Audio playback was blocked. Press play to hear the assistant.</p>}
        <button type="button" onClick={replayAudio} className="rounded border border-gray-300 px-3 py-1.5">Replay assistant audio</button>
      </div>}
      {audioUnavailable && <p className="text-sm text-gray-600">Audio is unavailable for this turn. Read the assistant's message in the transcript.</p>}

      {/* Transcript */}
      {messages.length > 0 && (
        <div className="bg-white border border-gray-200 rounded-lg p-4 space-y-3 max-h-96 overflow-y-auto">
          {messages.map((m) => (
            <div
              key={m.id}
              className={`flex ${m.role === "respondent" ? "justify-end" : "justify-start"}`}
            >
              <div className={`max-w-sm rounded-lg px-3 py-2 text-sm ${
                m.role === "agent"
                  ? "bg-blue-50 text-blue-900"
                  : "bg-gray-100 text-gray-900"
              }`}>
                <p className="text-xs font-medium mb-1 opacity-60 capitalize">{m.role}</p>
                <p>{m.content}</p>
              </div>
            </div>
          ))}
          <div ref={bottomRef} />
        </div>
      )}

      {/* Controls */}
      {isActive && (
        <div className="space-y-3">
          {state === "LANGUAGE_SELECTION" && <div className="space-y-2 rounded-md border border-gray-200 bg-white p-3">
            <label htmlFor="survey-language" className="block text-sm font-medium">Survey language</label>
            <select id="survey-language" value={selectedLanguage} onChange={(event) => setSelectedLanguage(event.target.value)}
              className="w-full rounded-md border border-gray-300 px-3 py-2 text-sm">
              <option value="">Choose a language</option>
              {languages.map((language) => <option key={language.code} value={language.code}>
                {language.name} · {language.native_name}
              </option>)}
            </select>
            <button type="button" onClick={() => void chooseLanguage()} disabled={!selectedLanguage || textSending || recording || transcribing}
              className="rounded-md bg-blue-600 px-3 py-2 text-sm text-white disabled:opacity-50">Continue</button>
            {languageListError && <p className="text-xs text-red-600">Language list unavailable. You can type the language name.</p>}
          </div>}
          {micPermission === "unknown" && (
            <div className="space-y-2">
            <p className="text-sm text-gray-600">Enable your microphone to speak. Your browser will ask for permission. You can also type a response.</p>
            <button
              type="button"
              onClick={requestMic}
              className="rounded-md border border-blue-200 px-4 py-2 text-sm text-blue-700 hover:bg-blue-50"
            >
              Enable microphone
            </button>
            </div>
          )}
          {micPermission === "denied" && (
            <p className="text-sm text-amber-700">Microphone access was denied. Allow it in your browser settings, or use text responses below.</p>
          )}
          {/* Microphone controls */}
          {micPermission === "granted" && (
            <div className="space-y-2">
              <button
                type="button"
                onClick={() => recording ? stopRecording() : void startRecording()}
                disabled={transcribing}
                aria-pressed={recording}
                className={`rounded-md px-4 py-2 text-sm font-medium text-white ${recording ? "bg-red-600 hover:bg-red-700" : "bg-blue-600 hover:bg-blue-700"} disabled:opacity-50`}
              >
                {recording ? "Stop and send recording" : transcribing ? "Transcribing…" : "Start speaking"}
              </button>
              {recording && <p className="text-xs text-gray-500">Recording. Click “Stop and send recording” when you’re done.</p>}
              {(recording || transcribing) && <div aria-live="polite" className="rounded-md border border-gray-200 bg-gray-50 p-3 text-sm">
                <p className="text-xs font-medium text-gray-500">{recording && liveTranscriptionAvailable ? "Live transcript" : "Transcript"}</p>
                <p className="mt-1 min-h-5">{liveTranscript || (recording && liveTranscriptionAvailable ? "Speak now…" : transcribing ? "Waiting for the voice service…" : "The final transcript will appear here after you stop.")}</p>
                {recording && !liveTranscriptionAvailable && <p className="mt-1 text-xs text-gray-500">Live preview isn’t supported by this browser; the final Sarvam transcript will appear after you stop.</p>}
              </div>}
            </div>
          )}

          {/* Text fallback */}
          <div className="flex gap-2">
            <input
              type="text"
              value={textInput}
              onChange={(e) => setTextInput(e.target.value)}
              onKeyDown={(e) => { if (e.key === "Enter") sendTextTurn(); }}
              placeholder="Type a response (text fallback)…"
              className="flex-1 border border-gray-300 rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
            <button
              onClick={sendTextTurn}
              disabled={textSending || !textInput.trim()}
              className="px-3 py-2 bg-blue-600 text-white text-sm rounded-md hover:bg-blue-700 disabled:opacity-50"
            >
              {textSending ? "…" : "Send"}
            </button>
          </div>
        </div>
      )}

      {status === "completed" && (
        inviteToken ? <p role="status" className="rounded bg-green-50 p-3 text-sm text-green-800">Session ended. Thank you for your time.</p> : <button
          onClick={stopSession}
          className="px-4 py-2 bg-gray-100 border border-gray-300 text-gray-700 text-sm rounded-md hover:bg-gray-50"
        >
          Start a new session
        </button>
      )}
    </div>
  );
}
