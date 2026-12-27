"use client";

import {
  AgentState,
  AuthenticationError,
  BrowserAudioInterface,
  ConversationAgent,
  ForbiddenError,
  InteractionType,
  NotFoundError,
  RateLimitError,
  ServerError,
  type AudioLevel,
  type ServerTranscriptMsg,
} from "@sarvam/voice-agents-sdk/browser";
import { Mic, MicOff, PhoneOff, RefreshCw } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import { aiApi, type SamvaadConfig } from "@/lib/aiProducts";
import { ApiError } from "@/lib/api";

export type VoiceLanguageMode = "ta" | "tanglish" | "en";

interface TranscriptEntry {
  id: string;
  role: "user" | "bot";
  content: string;
  lang: "ta" | "en";
}

interface Props {
  /** Optional extracted passage text passed to the agent via agent_variables. */
  context?: string;
}

const LANGUAGE_MODE_LABELS: Record<VoiceLanguageMode, string> = {
  ta: "தமிழ் (Tamil)",
  tanglish: "Tanglish (Tamil + English)",
  en: "English",
};

const STATE_LABELS: Record<AgentState, string> = {
  [AgentState.IDLE]: "Ready",
  [AgentState.CONNECTING]: "Connecting…",
  [AgentState.CONNECTED]: "Connected",
  [AgentState.LISTENING]: "Listening…",
  [AgentState.SPEAKING]: "Speaking…",
  [AgentState.ERROR]: "Error",
};

function friendlyError(err: unknown): string {
  const name = (err as { name?: string } | null)?.name;
  if (name === "NotAllowedError" || name === "SecurityError") {
    return "Microphone permission was denied. Allow microphone access in your browser settings and try again.";
  }
  if (name === "NotFoundError" || name === "OverconstrainedError") {
    return "No microphone was found on this device.";
  }
  if (name === "NotReadableError") {
    return "The microphone is currently in use by another application.";
  }
  if (err instanceof AuthenticationError) {
    return "Voice agent authentication failed. Check SARVAM_API_KEY on the server.";
  }
  if (err instanceof ForbiddenError) {
    return "Access to this voice agent was denied. Check agent permissions and server configuration.";
  }
  if (err instanceof NotFoundError) {
    return "Voice agent not found. Check SARVAM_ORG_ID, SARVAM_WORKSPACE_ID, SARVAM_APP_ID, and that the agent has a committed version.";
  }
  if (err instanceof RateLimitError) {
    return `Voice agent is rate-limited. Try again in ${err.retryAfter ?? 60} seconds.`;
  }
  if (err instanceof ServerError) {
    return "Sarvam Voice Agent service returned a server error. Try reconnecting.";
  }
  if (err instanceof ApiError) {
    return err.message;
  }
  if (err instanceof Error && err.message) {
    return err.message;
  }
  return "Could not connect to the voice agent.";
}

function isSecureForMic(): boolean {
  if (typeof window === "undefined") return true;
  if (window.isSecureContext) return true;
  return window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1";
}

function initialLanguageName(mode: VoiceLanguageMode): "Tamil" | "English" {
  return mode === "en" ? "English" : "Tamil";
}

/**
 * Native Oryva Voice Assistant powered by the official `@sarvam/voice-agents-sdk/browser`
 * (`ConversationAgent` + `BrowserAudioInterface`).
 *
 * Security: `apiKey` is always empty in the browser; `baseUrl: "/api/sarvam/"` routes signed-URL
 * requests through Oryva's authenticated FastAPI proxy, which injects `SARVAM_API_KEY` server-side.
 */
export function SamvaadVoiceAssistant({ context = "" }: Props) {
  const [config, setConfig] = useState<SamvaadConfig | null>(null);
  const [configLoading, setConfigLoading] = useState(true);
  const [languageMode, setLanguageMode] = useState<VoiceLanguageMode>("ta");
  const [agentState, setAgentState] = useState<AgentState>(AgentState.IDLE);
  const [muted, setMuted] = useState(false);
  const [speakingLevel, setSpeakingLevel] = useState(0);
  const [transcripts, setTranscripts] = useState<TranscriptEntry[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [statusNote, setStatusNote] = useState("");
  const [interactionId, setInteractionId] = useState<string | null>(null);

  const agentRef = useRef<ConversationAgent | null>(null);
  const mountedRef = useRef(true);
  const transcriptHeadingRef = useRef<HTMLHeadingElement>(null);
  const seqRef = useRef(0);

  useEffect(() => {
    mountedRef.current = true;
    aiApi
      .samvaadConfig()
      .then((cfg) => {
        if (!mountedRef.current) return;
        setConfig(cfg);
      })
      .catch((err) => {
        if (!mountedRef.current) return;
        setError(friendlyError(err));
      })
      .finally(() => {
        if (mountedRef.current) setConfigLoading(false);
      });

    return () => {
      mountedRef.current = false;
      const active = agentRef.current;
      agentRef.current = null;
      if (active) void active.stop().catch(() => undefined);
    };
  }, []);

  const stopSession = useCallback(async () => {
    const active = agentRef.current;
    agentRef.current = null;
    if (active) {
      try {
        await active.stop();
      } catch {
        /* ignore cleanup errors */
      }
    }
    if (mountedRef.current) {
      setMuted(false);
      setSpeakingLevel(0);
      setAgentState(AgentState.IDLE);
      setStatusNote("Voice session stopped.");
    }
  }, []);

  const startSession = useCallback(async () => {
    setError(null);
    if (!config?.configured) {
      setError("Voice agent is not configured on this server (check SARVAM_API_KEY and SARVAM_ORG_ID/WORKSPACE_ID/APP_ID).");
      return;
    }
    if (!isSecureForMic()) {
      setError("Microphone access requires HTTPS (or localhost). Open Oryva over HTTPS to start a voice conversation.");
      return;
    }
    if (!navigator.mediaDevices?.getUserMedia) {
      setError("This browser does not support microphone capture.");
      return;
    }

    // Stop any previous session cleanly before starting/reconnecting.
    if (agentRef.current) {
      await stopSession();
    }

    setAgentState(AgentState.CONNECTING);
    setStatusNote("Requesting microphone permission and connecting to Sarvam Voice Agent…");
    setMuted(false);
    setSpeakingLevel(0);

    try {
      const audioInterface = new BrowserAudioInterface(16000, {
        outputLevelCallback: (level) => {
          if (mountedRef.current) setSpeakingLevel(Math.min(1, level.rms * 4));
        },
      });

      const agentVariables: Record<string, string> = {
        conversation_language:
          languageMode === "tanglish" ? "Tanglish (natural Tamil and English mix)" : initialLanguageName(languageMode),
        preserve_context: "true",
      };
      const trimmedContext = context.trim().slice(0, 1500);
      if (trimmedContext) {
        agentVariables.passage_context = trimmedContext;
      }

      const agent = new ConversationAgent({
        // Never put SARVAM_API_KEY in the browser. FastAPI injects it at `/api/sarvam/...`.
        apiKey: "",
        baseUrl: "/api/sarvam/",
        audioInterface,
        config: {
          org_id: config.org_id,
          workspace_id: config.workspace_id,
          app_id: config.app_id,
          user_identifier: config.user_identifier,
          user_identifier_type: "custom",
          interaction_type: InteractionType.CALL,
          input_sample_rate: 16000,
          output_sample_rate: 16000,
          initial_language_name: initialLanguageName(languageMode) as never,
          agent_variables: agentVariables,
        },
        stateCallback: (next) => {
          if (!mountedRef.current) return;
          setAgentState(next);
          if (next === AgentState.LISTENING) setStatusNote("Listening. Speak in Tamil, Tanglish, or English.");
          if (next === AgentState.SPEAKING) setStatusNote("Agent is speaking.");
          if (next === AgentState.ERROR) setStatusNote("Connection error.");
        },
        audioLevelCallback: (level: AudioLevel) => {
          if (!mountedRef.current) return;
          if (level.direction === "output") {
            setSpeakingLevel(Math.min(1, level.rms * 4));
          }
        },
        transcriptCallback: async (msg: ServerTranscriptMsg) => {
          if (!mountedRef.current || !msg.content?.trim()) return;
          const id = `${Date.now()}-${++seqRef.current}`;
          setTranscripts((prev) => [
            ...prev,
            {
              id,
              role: msg.role === "user" ? "user" : "bot",
              content: msg.content.trim(),
              lang: languageMode === "en" ? "en" : "ta",
            },
          ]);
        },
        eventCallback: async (event) => {
          if (!mountedRef.current) return;
          if (event.type === "server.action.interaction_connected") {
            setInteractionId(agent.getInteractionId() ?? null);
          }
          if (event.type === "server.action.interaction_end") {
            setAgentState(AgentState.IDLE);
            setStatusNote("Voice session ended.");
            agentRef.current = null;
          }
        },
        endCallback: async () => {
          if (!mountedRef.current) return;
          setMuted(false);
          setSpeakingLevel(0);
          setAgentState(AgentState.IDLE);
        },
      });

      agentRef.current = agent;
      await agent.start();
      const connected = await agent.waitForConnect(15);
      if (!connected) {
        await stopSession();
        if (mountedRef.current) {
          setAgentState(AgentState.ERROR);
          setError("Timed out connecting to the Sarvam Voice Agent. Check credentials and try reconnecting.");
        }
        return;
      }
      if (mountedRef.current) {
        setInteractionId(agent.getInteractionId() ?? null);
        setStatusNote("Connected. Start speaking.");
        queueMicrotask(() => transcriptHeadingRef.current?.focus());
      }
    } catch (err) {
      await stopSession();
      if (mountedRef.current) {
        setAgentState(AgentState.ERROR);
        setError(friendlyError(err));
        setStatusNote("");
      }
    }
  }, [config, context, languageMode, stopSession]);

  function toggleMute() {
    const active = agentRef.current;
    if (!active) return;
    if (active.isMuted()) {
      active.unmute();
      setMuted(false);
      setStatusNote("Microphone unmuted.");
    } else {
      active.mute();
      setMuted(true);
      setStatusNote("Microphone muted.");
    }
  }

  const active =
    agentState === AgentState.CONNECTING ||
    agentState === AgentState.CONNECTED ||
    agentState === AgentState.LISTENING ||
    agentState === AgentState.SPEAKING;

  return (
    <section className="card" aria-labelledby="samvaad-assistant-heading">
      <h2 id="samvaad-assistant-heading">3. Voice assistant (Sarvam Voice Agent)</h2>
      <p className="muted">
        Real-time voice conversation in Tamil (default), Tanglish, or English using the official Sarvam Voice Agents
        SDK. Credentials stay strictly on the server.
        {context.trim() ? " Extracted document text is attached as conversation context." : ""}
      </p>

      <div className="field">
        <label htmlFor="samvaad-lang-mode">Conversation language</label>
        <select
          id="samvaad-lang-mode"
          value={languageMode}
          disabled={active}
          onChange={(e) => setLanguageMode(e.target.value as VoiceLanguageMode)}
        >
          {(Object.keys(LANGUAGE_MODE_LABELS) as VoiceLanguageMode[]).map((mode) => (
            <option key={mode} value={mode}>
              {LANGUAGE_MODE_LABELS[mode]}
            </option>
          ))}
        </select>
      </div>

      <p role="status" aria-live="polite" className="muted">
        Status: <strong>{STATE_LABELS[agentState]}</strong>
        {interactionId ? ` · Session ${interactionId}` : ""}
        {statusNote ? ` — ${statusNote}` : ""}
      </p>

      {agentState === AgentState.LISTENING ? (
        <p className="hint" aria-live="polite">
          {muted ? "Microphone is muted (sending silence)." : "Listening for your voice…"}
        </p>
      ) : null}
      {agentState === AgentState.SPEAKING ? (
        <div className="field">
          <label htmlFor="samvaad-level">Agent speaking level</label>
          <progress id="samvaad-level" value={speakingLevel} max={1} />
        </div>
      ) : null}

      {configLoading ? <p className="muted">Checking voice agent configuration…</p> : null}
      {!configLoading && config && !config.configured ? (
        <p role="alert" className="error-text">
          Voice agent is not configured on this server. Set SARVAM_API_KEY, SARVAM_ORG_ID, SARVAM_WORKSPACE_ID, and
          SARVAM_APP_ID in your server environment.
        </p>
      ) : null}
      {error ? (
        <p role="alert" className="error-text">
          {error}
        </p>
      ) : null}

      <div className="actions">
        {!active ? (
          <button
            type="button"
            className="btn primary"
            disabled={configLoading || !config?.configured}
            onClick={() => void startSession()}
          >
            <Mic size={20} strokeWidth={1.75} aria-hidden="true" />
            <span>{agentState === AgentState.ERROR ? "Reconnect" : "Start voice conversation"}</span>
          </button>
        ) : (
          <>
            <button type="button" className="btn" onClick={toggleMute} aria-pressed={muted}>
              {muted ? (
                <MicOff size={20} strokeWidth={1.75} aria-hidden="true" />
              ) : (
                <Mic size={20} strokeWidth={1.75} aria-hidden="true" />
              )}
              <span>{muted ? "Unmute" : "Mute"}</span>
            </button>
            <button type="button" className="btn" onClick={() => void stopSession()}>
              <PhoneOff size={20} strokeWidth={1.75} aria-hidden="true" />
              <span>Stop</span>
            </button>
            <button type="button" className="btn ghost" onClick={() => void startSession()}>
              <RefreshCw size={20} strokeWidth={1.75} aria-hidden="true" />
              <span>Reconnect</span>
            </button>
          </>
        )}
      </div>

      <div className="stack">
        <h3 ref={transcriptHeadingRef} tabIndex={-1}>
          Live transcript
        </h3>
        {transcripts.length === 0 ? (
          <p className="muted">Conversation transcripts will appear here once you start talking.</p>
        ) : (
          <ol className="stack">
            {transcripts.map((entry) => (
              <li key={entry.id}>
                <strong>{entry.role === "user" ? "You" : "Oryva"}:</strong>{" "}
                <span lang={entry.lang}>{entry.content}</span>
              </li>
            ))}
          </ol>
        )}
      </div>
    </section>
  );
}
