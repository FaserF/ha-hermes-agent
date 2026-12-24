import { html } from "lit";
import {
  renderEmptyState,
  renderSearchFilterBar,
  renderStatusPill,
} from "@faserf/ha-ui";
import type { HermesSnapshot } from "../../types";

export interface JobsTabProps {
  snap: HermesSnapshot;
  jobQuery: string;
  jobFilter: string;
  busy: boolean;
  onQueryChange: (query: string) => void;
  onFilterChange: (filter: string) => void;
  onJobAction: (jobId: string, action: "run" | "pause" | "resume") => void;
}

export function renderJobsTab(props: JobsTabProps) {
  const jobs = props.snap.jobs ?? [];
  const q = props.jobQuery.trim().toLowerCase();
  const filtered = jobs.filter((j) => {
    const enabled = j.enabled !== false;
    if (props.jobFilter === "active" && !enabled) return false;
    if (props.jobFilter === "paused" && enabled) return false;
    if (!q) return true;
    return `${j.name || ""} ${j.id || ""} ${j.job_id || ""}`.toLowerCase().includes(q);
  });

  const enabledCount = jobs.filter((j) => j.enabled !== false).length;
  const pausedCount = jobs.filter((j) => j.enabled === false).length;

  return html`
    <div class="ha-tab-enter hermes-stack">
      ${renderSearchFilterBar({
        query: props.jobQuery,
        placeholder: "Filter scheduled jobs...",
        onQueryChange: props.onQueryChange,
        activeChip: props.jobFilter,
        onChipChange: props.onFilterChange,
        chips: [
          { id: "all", label: "All", count: jobs.length },
          { id: "active", label: "Enabled", count: enabledCount },
          { id: "paused", label: "Paused", count: pausedCount },
        ],
      })}

      ${filtered.length === 0
        ? renderEmptyState({
            title: "No Jobs Found",
            subtitle: "No scheduled Hermes jobs match your filter.",
          })
        : html`
            <div class="hermes-list">
              ${filtered.map((j) => {
                const jid = j.id || j.job_id || "";
                const paused = j.enabled === false;
                return html`
                  <div class="ha-glass-card interactive hermes-row-card">
                    <div class="hermes-row-main">
                      <span class="hermes-row-title">${j.name || jid}</span>
                      <div class="hermes-pill-row">
                        ${renderStatusPill(j.status || (paused ? "Paused" : "Enabled"), paused ? "warn" : "pos")}
                        <span class="hermes-row-meta">${jid}</span>
                      </div>
                    </div>
                    <div class="hermes-actions">
                      <button class="ha-ui-btn primary" ?disabled=${props.busy} @click=${() => props.onJobAction(jid, "run")}>
                        Run
                      </button>
                      <button class="ha-ui-btn" ?disabled=${props.busy} @click=${() => props.onJobAction(jid, paused ? "resume" : "pause")}>
                        ${paused ? "Resume" : "Pause"}
                      </button>
                    </div>
                  </div>
                `;
              })}
            </div>
          `}
    </div>
  `;
}
