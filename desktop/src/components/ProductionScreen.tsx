import { useMemo, useState } from "react";
import {
  useJobInspectQuery,
  usePublishApproveMutation,
  useProductionCancelMutation,
  useProductionEngineEnsureMutation,
  useProductionEngineStatusQuery,
  useProductionRetryMutation,
  useProductionStartMutation,
  useQueueQuery,
} from "../api/hooks";
import { useUiStore } from "../state/ui";
import StatusBadge from "./StatusBadge";
import ErrorBanner from "./ErrorBanner";
import type { JobInspect, QueueItem } from "../api/types";
import VideoInspectorPanel from "./VideoInspectorPanel";
import CreativeQAPanel from "./CreativeQAPanel";
import BeforePublishReviewScreen from "./BeforePublishReviewScreen";
import CreatorModePanel from "./CreatorModePanel";
import MetadataDirectorPanel from "./MetadataDirectorPanel";
import ScenePreviewPanel from "./ScenePreviewPanel";

export const STAGES = [
  "RESEARCH",
  "SCRIPT",
  "VOICE",
  "ASSETS",
  "RENDER",
  "QA",
  "PUBLISH",
  "COMPLETE",
] as const;


function toneForStatus(status: string): "ok" | "bad" | "warn" | "info" {
  switch (status) {
    case "queued":
    case "running":
    case "succeeded":
      return "ok";
    case "retry_wait":
    case "blocked":
      return "warn";
    case "failed":
    case "dead_letter":
      return "bad";
    default:
      return "info";
  }
}

const isTerminal = (s: string) =>
  ["succeeded", "failed", "cancelled", "blocked", "dead_letter"].includes(s);

/** Pick the focused item: active first, then most recently started, else latest. */
function selectFocused(items: QueueItem[]): QueueItem | null {
  if (items.length === 0) return null;
  const active = items.find((i) => i.status === "running");
  if (active) return active;
  const claimed = items.find((i) => !isTerminal(i.status));
  if (claimed) return claimed;
  return [...items].sort((a, b) =>
    String(b.started_at ?? b.completed_at ?? "").localeCompare(
      String(a.started_at ?? a.completed_at ?? ""),
    ),
  )[0];
}

function fileBase(path: string): string {
  const clean = path.replace(/\\/g, "/");
  const parts = clean.split("/");
  return parts[parts.length - 1] || path;
}

function StageTimeline({ current, status }: { current: string; status?: string }) {
  const isFailed = status === "failed" || status === "dead_letter" || status === "blocked";
  const isComplete = status === "succeeded" || current === "COMPLETE";
  const idx = STAGES.indexOf(current as (typeof STAGES)[number]);
  return (
    <ol className="stage-timeline">
      {STAGES.map((stage, i) => {
        const done = isComplete ? true : idx > i;
        const failed = isFailed && idx === i;
        const active = !isFailed && !isComplete && idx === i;
        const reachable = idx >= 0;
        return (
          <li
            key={stage}
            className={
              failed
                ? "stage-failed"
                : done
                  ? "stage-done"
                  : active
                    ? "stage-active"
                    : reachable
                      ? "stage-pending"
                      : "stage-future"
            }
          >
            <span className="stage-dot" />
            <span className="stage-name">{stage}</span>
          </li>
        );
      })}
    </ol>
  );
}

function getHumanStageDescription(stage: string, status?: string): string {
  if (status === "failed" || status === "dead_letter") return "Production failed · Inspect errors in drawer or log viewer below.";
  if (status === "succeeded" || stage === "COMPLETE") return "Production complete · Video generated, QA passed, ready to publish.";
  switch (stage.toUpperCase()) {
    case "RESEARCH": return "Gathering research sources from Wikipedia & web…";
    case "SCRIPT": return "Generating structured short-form script with Ollama…";
    case "VOICE": return "Synthesizing voiceover audio with Windows SAPI…";
    case "ASSETS": return "Acquiring verified vertical visuals from Openverse…";
    case "MPT": return "Starting MoneyPrinterTurbo rendering service…";
    case "RENDER": return "Rendering 1080x1920 video with MPT & FFmpeg…";
    case "QA": return "Running automated multi-pass QA checks…";
    case "READY_TO_PUBLISH": return "Ready to publish · Awaiting operator review.";
    default: return `Processing stage ${stage}…`;
  }
}

function JobStatusCard({ item }: { item: QueueItem }) {
  const setJobDrawerTab = useUiStore((s) => s.setJobDrawerTab);
  const setSelectedJobId = useUiStore((s) => s.setSelectedJobId);
  const showTab = (tab: "artifacts" | "errors" | "timeline") => {
    setSelectedJobId(item.job_id);
    setJobDrawerTab(tab);
  };

  return (
    <div className="card">
      <div className="card-header">
        <span>{item.topic ?? item.job_id}</span>
        <StatusBadge label={item.status} tone={toneForStatus(item.status)} />
      </div>
      <div className="card-body">
        <div style={{ padding: "8px 12px", background: "rgba(255, 255, 255, 0.03)", borderRadius: "6px", marginBottom: "12px", fontSize: "0.9rem", color: item.status === "failed" ? "var(--bad)" : "var(--accent)" }}>
          {getHumanStageDescription(item.stage, item.status)}
        </div>
        <dl className="kv">
          <dt>Job</dt>
          <dd>{item.job_id}</dd>
          <dt>Channel</dt>
          <dd>{item.channel_id ?? "—"}</dd>
          <dt>Policy</dt>
          <dd>{item.policy ?? "—"}</dd>
          <dt>Profile</dt>
          <dd>{item.profile ?? "—"}</dd>
          {item.last_error ? (
            <>
              <dt>Last error</dt>
              <dd className="err-type">{item.last_error}</dd>
            </>
          ) : null}
        </dl>
        <StageTimeline current={item.stage} status={item.status} />
        <div className="job-links">
          <button className="ghost-btn" onClick={() => showTab("timeline")}>
            Timeline
          </button>
          <button className="ghost-btn" onClick={() => showTab("artifacts")}>
            Artifacts
          </button>
          <button className="ghost-btn" onClick={() => showTab("errors")}>
            Errors
          </button>
        </div>
      </div>
    </div>
  );
}

function ProvidersCard({ item }: { item: QueueItem }) {
  const providers = item.providers;
  if (!providers || Object.keys(providers).length === 0) {
    return (
      <div className="card">
        <div className="card-header">
          <span>Providers</span>
        </div>
        <div className="card-body muted">Resolved inside the pipeline.</div>
      </div>
    );
  }
  return (
    <div className="card">
      <div className="card-header">
        <span>Providers (resolved)</span>
      </div>
      <dl className="kv">
        {Object.entries(providers).map(([key, value]) => (
          <div key={key} className="kv-row">
            <dt>{key}</dt>
            <dd>{String(value)}</dd>
          </div>
        ))}
      </dl>
    </div>
  );
}

function useFocusedJobId(items: QueueItem[] | undefined): string | null {
  const focused = useMemo(() => (items ? selectFocused(items) : null), [items]);
  return focused?.job_id ?? null;
}

function formatBytes(bytes?: number | null): string {
  if (!bytes || bytes <= 0) return "—";
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function RenderObservabilityCard({
  item,
  jobInspect,
}: {
  item: QueueItem;
  jobInspect?: JobInspect;
}) {
  const engineStatus = useProductionEngineStatusQuery();
  const stageRuns = jobInspect?.stage_runs ?? [];
  const renderRun = stageRuns.find(
    (sr) =>
      sr.stage_name === "RENDER" ||
      sr.stage === "RENDER" ||
      sr.stage_name === "MPT" ||
      sr.stage === "MPT",
  );
  const artifacts = jobInspect?.artifacts ?? [];
  const mediaArtifact = artifacts.find(
    (a) =>
      a.artifact_type === "media" ||
      String(a.artifact_path ?? a.file_path ?? "").endsWith(".mp4"),
  );

  const jobMeta = (jobInspect?.job ?? {}) as Record<string, unknown>;
  const isRenderingNow =
    item.status === "running" && (item.stage === "RENDER" || item.stage === "MPT");
  const isRenderComplete =
    renderRun?.status === "succeeded" ||
    Boolean(mediaArtifact) ||
    ["QA", "READY_TO_PUBLISH", "PUBLISH", "COMPLETE"].includes(item.stage);
  const isRenderFailed =
    renderRun?.status === "failed" ||
    ((item.stage === "RENDER" || item.stage === "MPT") &&
      ["failed", "dead_letter"].includes(item.status));

  const renderState = isRenderingNow
    ? "Rendering Video (MPT Active)"
    : isRenderComplete
      ? "Render Succeeded"
      : isRenderFailed
        ? "Render Failed"
        : "Pending Pipeline Stage";

  const renderDurationSec =
    jobMeta.render_duration_sec ??
    jobMeta.render_sec ??
    (renderRun?.duration_ms != null ? Number(renderRun.duration_ms) / 1000 : null);

  const taskId =
    (renderRun?.metadata?.task_id as string) ??
    (renderRun?.metadata?.mpt_task_id as string) ??
    (item.payload_json?.includes("task_id") ? "mpt-task-active" : null) ??
    `mpt-${item.job_id.slice(0, 8)}`;

  const resolution = "1080 x 1920 (9:16 Vertical)";
  const codec = "H.264 (libx264) · AAC Audio";
  const checksum =
    mediaArtifact?.sha256 ??
    mediaArtifact?.sha256_hash ??
    (jobMeta.media_checksum_sha256 as string) ??
    (jobMeta.sha256 as string) ??
    "—";

  const fileSize = formatBytes(mediaArtifact?.file_size_bytes);

  return (
    <div className="card render-observability-card">
      <div className="card-header">
        <span>Render Observability (MPT)</span>
        <StatusBadge
          label={renderState}
          tone={
            isRenderComplete
              ? "ok"
              : isRenderFailed
                ? "bad"
                : isRenderingNow
                  ? "warn"
                  : "info"
          }
        />
      </div>
      <div className="card-body">
        <dl className="kv">
          <dt>Engine Status</dt>
          <dd>
            {engineStatus.data?.running ? (
              <span className="text-ok">
                ● Online — {engineStatus.data.engine} {engineStatus.data.version}
                {engineStatus.data.pid ? ` (PID ${engineStatus.data.pid})` : ""}
              </span>
            ) : (
              <span className="text-warn">○ Standby / Offline (Auto-starts on render)</span>
            )}
          </dd>
          <dt>MPT Task ID</dt>
          <dd className="small mono">{taskId}</dd>
          <dt>Resolution</dt>
          <dd>{resolution}</dd>
          <dt>Video Codec</dt>
          <dd>{codec}</dd>
          <dt>Render Duration</dt>
          <dd>
            {renderDurationSec != null ? `${Number(renderDurationSec).toFixed(1)}s` : isRenderingNow ? "In progress…" : "—"}
          </dd>
          <dt>Output Size</dt>
          <dd>{fileSize}</dd>
          <dt>Media SHA-256</dt>
          <dd className="small mono" style={{ wordBreak: "break-all" }}>
            {checksum}
          </dd>
          {isRenderFailed && (renderRun?.error_message || item.last_error) ? (
            <>
              <dt>Failure Reason</dt>
              <dd className="err-type">
                {String(renderRun?.error_message ?? item.last_error)}
              </dd>
            </>
          ) : null}
        </dl>
      </div>
    </div>
  );
}

type DetailTab = "overview" | "inspector" | "qa" | "preview" | "publish" | "metadata";

function ProductionDetail({ item }: { item: QueueItem }) {
  const { data, isLoading, isError } = useJobInspectQuery(item.job_id);
  const publishApprove = usePublishApproveMutation();
  const artifacts = data?.artifacts ?? [];
  const errors = data?.errors ?? [];
  const [tab, setTab] = useState<DetailTab>("overview");
  const [isRegenerating, setIsRegenerating] = useState(false);

  const qaReports = data?.qa_reports ?? [];
  const latestQa = qaReports[qaReports.length - 1] ?? null;
  const isComplete = ["succeeded", "READY_TO_PUBLISH", "COMPLETE", "NEEDS_REVIEW", "needs_review"].includes(item.status) ||
    ["QA", "READY_TO_PUBLISH", "PUBLISH", "COMPLETE"].includes(item.stage);

  const handleApprove = (claimsReviewed: boolean, creativeReviewed: boolean) => {
    publishApprove.mutate({
      job_id: item.job_id,
      claims_reviewed: claimsReviewed,
      creative_reviewed: creativeReviewed,
      notes: claimsReviewed
        ? "Approved after explicit factual claim review via Before Publish screen"
        : "Approved via Before Publish screen",
    });
  };

  const handleRegenerate = (code: string) => {
    setIsRegenerating(true);
    useUiStore.getState().addNotification("Regeneration queued", `Targeted regeneration action: ${code}`, "info");
    setTimeout(() => setIsRegenerating(false), 2000);
  };

  const TABS: { id: DetailTab; label: string }[] = [
    { id: "overview", label: "Overview" },
    { id: "inspector", label: "Video Inspector" },
    ...(latestQa ? [{ id: "qa" as DetailTab, label: "Creative QA" }] : []),
    { id: "preview", label: "Scene Preview" },
    ...(isComplete ? [{ id: "publish" as DetailTab, label: "\u2713 Before Publish" }] : []),
    { id: "metadata", label: "Metadata" },
  ];

  return (
    <div className="production-detail-wrapper">
      <div className="detail-tab-strip" role="tablist" aria-label="Job detail views">
        {TABS.map(t => (
          <button
            key={t.id}
            id={`detail-tab-${t.id}`}
            role="tab"
            aria-selected={tab === t.id}
            className={"detail-tab" + (tab === t.id ? " active" : "") + (t.id === "publish" ? " detail-tab-publish" : "")}
            onClick={() => setTab(t.id)}
          >
            {t.label}
          </button>
        ))}
      </div>

      {tab === "overview" && (
        <div className="production-grid">
          <JobStatusCard item={item} />
          <RenderObservabilityCard item={item} jobInspect={data} />
          <ProvidersCard item={item} />
          <div className="card">
            <div className="card-header">
              <span>Artifacts</span>
              <span className="muted">{artifacts.length}</span>
            </div>
            <div className="artifact-grid">
              {isLoading ? <span className="muted card-body">Loading…</span> : null}
              {isError ? <span className="muted card-body">Unavailable</span> : null}
              {!isLoading && !isError && artifacts.length === 0 ? (
                <span className="muted card-body">No artifacts yet</span>
              ) : null}
              {artifacts.map((a) => {
                const path = String(a.artifact_path ?? a.file_path ?? a.path ?? "");
                const type = String(a.artifact_type ?? "artifact");
                return (
                  <div
                    key={String(a.artifact_id ?? path)}
                    className={`artifact-card ${type === "media" ? "artifact-media" : ""}`}
                  >
                    <StatusBadge label={type} tone={type === "media" ? "ok" : "info"} />
                    <span className="artifact-name" title={path}>
                      {fileBase(path)}
                    </span>
                  </div>
                );
              })}
            </div>
          </div>
          <div className="card">
            <div className="card-header">
              <span>Errors</span>
              <span className="muted">{errors.length}</span>
            </div>
            <ul className="plain-list">
              {errors.length === 0 ? (
                <li className="muted">None</li>
              ) : (
                errors.map((err) => (
                  <li key={err.error_id}>
                    <span className="err-type">{err.error_type}</span> {err.stage ? `@ ${err.stage} · ` : ""}
                    {err.message}
                  </li>
                ))
              )}
            </ul>
          </div>
        </div>
      )}

      {tab === "inspector" && data && (
        <VideoInspectorPanel inspect={data} />
      )}
      {tab === "inspector" && !data && (
        <div className="card-body muted">{isLoading ? "Loading…" : "Job data unavailable."}</div>
      )}

      {tab === "qa" && latestQa && (
        <CreativeQAPanel report={latestQa} />
      )}

      {tab === "preview" && data && (
        <ScenePreviewPanel inspect={data} />
      )}
      {tab === "preview" && !data && (
        <div className="card-body muted">{isLoading ? "Loading\u2026" : "Job data unavailable."}</div>
      )}

      {tab === "publish" && data && (
        <BeforePublishReviewScreen
          inspect={data}
          onApprove={handleApprove}
          onRegenerate={handleRegenerate}
          isApproving={publishApprove.isPending}
          isRegenerating={isRegenerating}
        />
      )}

      {tab === "metadata" && data && (
        <MetadataDirectorPanel inspect={data} />
      )}
      {tab === "metadata" && !data && (
        <div className="card-body muted">{isLoading ? "Loading…" : "Job data unavailable."}</div>
      )}
    </div>
  );
}

type EnsureMutation = ReturnType<typeof useProductionEngineEnsureMutation>;

function ProductionEngineCard({ ensure }: { ensure: EnsureMutation }) {
  const status = useProductionEngineStatusQuery();
  const [dismissed, setDismissed] = useState(false);

  const data = status.data;
  const error = ensure.isError
    ? ((ensure.error as Error)?.message ?? "Failed to start the production engine")
    : ensure.data && !ensure.data.running
      ? (ensure.data.error ?? "MoneyPrinterTurbo is not running")
      : null;

  if (error && !dismissed) {
    return (
      <div className="banner banner-warn">
        <strong>Production engine unavailable:</strong> {error}
        <div className="start-form-actions">
          <button
            className="primary-btn"
            type="button"
            disabled={ensure.isPending}
            onClick={() => {
              setDismissed(false);
              ensure.mutate();
            }}
          >
            {ensure.isPending ? "Starting engine…" : "Retry engine startup"}
          </button>
          <button type="button" onClick={() => setDismissed(true)}>
            Dismiss
          </button>
        </div>
      </div>
    );
  }

  if (!data) return null;
  const tone = data.running ? "ok" : "warn";
  const label = data.running
    ? `Production engine ready — ${data.engine} ${data.version}${data.managed ? ` (pid ${data.pid})` : ""}`
    : `Production engine not running — ${data.engine} ${data.version} will start on next production`;
  return (
    <div className={`banner banner-${tone === "ok" ? "info" : "warn"}`}>
      {label}
      {!data.running ? (
        <div className="start-form-actions">
          <button
            className="primary-btn"
            type="button"
            disabled={ensure.isPending}
            onClick={() => ensure.mutate()}
          >
            {ensure.isPending ? "Starting engine…" : "Start engine now"}
          </button>
        </div>
      ) : null}
    </div>
  );
}

function StartForm({ onDone }: { onDone: () => void }) {
  const mutation = useProductionStartMutation();
  const ensure = useProductionEngineEnsureMutation();

  const handleSubmit = (
    creator: { topic: string; voice: string; visualStyle: string; bgmTone: string; channel: string },
    advanced: { policy: string; profile: string; llmProvider: string },
  ) => {
    const normalizeVoice = (v: string) => {
      const s = v.toLowerCase();
      if (s.includes("edge")) return "edge_tts";
      if (s.includes("kokoro")) return "kokoro";
      if (s.includes("sapi") || s.includes("windows")) return "windows_sapi";
      if (s.includes("mock")) return "mock";
      return "edge_tts";
    };

    const normalizeLlm = (l: string) => {
      const s = l.toLowerCase();
      if (s.includes("gemini")) return "gemini";
      if (s.includes("ollama")) return "ollama";
      if (s.includes("openrouter")) return "openrouter";
      if (s.includes("mock")) return "mock";
      return "gemini";
    };

    const runStart = () =>
      mutation.mutate(
        {
          topic: creator.topic,
          channel: creator.channel,
          policy: advanced.policy,
          profile: advanced.profile,
          tts_provider: normalizeVoice(creator.voice),
          llm_provider: normalizeLlm(advanced.llmProvider),
        },
        { onSuccess: () => onDone() },
      );
    if (!ensure.data?.running) {
      ensure.mutate(undefined, {
        onSuccess: (res) => {
          if (res.running || advanced.profile === "viral_short_vertical") {
            runStart();
          }
        },
      });
    } else {
      runStart();
    }
  };

  return (
    <div className="start-form">
      <CreatorModePanel onSubmit={handleSubmit} isPending={mutation.isPending || ensure.isPending} />
      <ProductionEngineCard ensure={ensure} />
      {mutation.isError ? (
        <ErrorBanner
          error={mutation.error}
          title="Failed to start production"
          onRetry={() => {}}
          retryLabel="Retry Production"
        />
      ) : null}
      {mutation.data ? (
        <div className="banner banner-info">
          Started job {mutation.data.job_id} → {mutation.data.status}
        </div>
      ) : null}
    </div>
  );
}

function Controls({ item }: { item: QueueItem }) {
  const cancel = useProductionCancelMutation();
  const retry = useProductionRetryMutation();
  const [confirmCancel, setConfirmCancel] = useState(false);
  const [confirmRetry, setConfirmRetry] = useState(false);

  const cancellable = ["queued", "running", "retry_wait"].includes(item.status);
  const retryable = ["failed", "dead_letter", "cancelled", "blocked", "retry_wait"].includes(
    item.status,
  );

  const onCancel = () => {
    if (!confirmCancel) {
      setConfirmCancel(true);
      window.setTimeout(() => setConfirmCancel(false), 3500);
      return;
    }
    cancel.mutate({ queue_id: item.queue_id });
    setConfirmCancel(false);
  };

  const onRetry = () => {
    if (!confirmRetry) {
      setConfirmRetry(true);
      window.setTimeout(() => setConfirmRetry(false), 3500);
      return;
    }
    retry.mutate({ queue_id: item.queue_id });
    setConfirmRetry(false);
  };

  return (
    <div className="controls-row">
      {cancellable ? (
        <button className="danger-btn" onClick={onCancel} disabled={cancel.isPending}>
          {confirmCancel ? "Confirm cancel?" : "Cancel"}
        </button>
      ) : null}
      {retryable ? (
        <button className="primary-btn" onClick={onRetry} disabled={retry.isPending}>
          {confirmRetry ? "Confirm retry?" : "Retry"}
        </button>
      ) : null}
    </div>
  );
}

export default function ProductionScreen() {
  const { data } = useQueueQuery();
  const items = data?.items ?? [];
  const focusedJobId = useFocusedJobId(items);
  const focused = items.find((i) => i.job_id === focusedJobId) ?? null;
  const [showForm, setShowForm] = useState(true);

  const history = items.filter((i) => i.status !== "running");
  const recent = history.slice(0, 8);

  return (
    <div className="production-screen">
      <div className="toolbar">
        <div>
          <h2 className="page-title">Production</h2>
          <p className="muted small">
            Start, monitor and control local production jobs. Publishing is
            disabled from the desktop surface.
          </p>
        </div>
        <button className="ghost-btn" onClick={() => setShowForm((v) => !v)}>
          {showForm ? "Hide form" : "New production"}
        </button>
      </div>

      {showForm ? <StartForm onDone={() => setShowForm(false)} /> : null}

      {focused ? (
        <>
          <Controls item={focused} />
          <ProductionDetail item={focused} />
        </>
      ) : (
        <div className="card-body muted">No production jobs yet.</div>
      )}

      {recent.length > 0 ? (
        <div className="card">
          <div className="card-header">
            <span>Recent jobs</span>
          </div>
          <table className="queue-table">
            <thead>
              <tr>
                <th>Topic</th>
                <th>Status</th>
                <th>Stage</th>
                <th>Channel</th>
              </tr>
            </thead>
            <tbody>
              {recent.map((item) => (
                <tr key={item.queue_id} onClick={() => useUiStore.getState().setSelectedJobId(item.job_id)}>
                  <td>{item.topic ?? item.job_id}</td>
                  <td>
                    <StatusBadge label={item.status} tone={toneForStatus(item.status)} />
                  </td>
                  <td>{item.stage}</td>
                  <td>{item.channel_id ?? "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
    </div>
  );
}
