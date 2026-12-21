import { html, nothing } from "lit";
import { renderEmptyState, renderStatusPill } from "@faserf/ha-ui";

export interface QueueTopoState {
  loading: boolean;
  queue: Array<{ id?: string; title?: string; status?: string; priority?: string; target?: string }>;
  topoNodes: Array<{ id?: string; label?: string; kind?: string; status?: string }>;
  offline: boolean;
}

export function renderQueueTopologyView(state: QueueTopoState, onRefresh: () => void) {
  return html`
    <div class="ha-tab-enter" style="display:flex;flex-direction:column;gap:12px">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">
        <div>
          <div class="ha-hero-eyebrow">Smart Queue & Mesh</div>
          <div style="font-size:1.15rem;font-weight:700">Queue & Topology</div>
        </div>
        <button class="ha-ui-btn primary" ?disabled=${state.loading} @click=${onRefresh}>Refresh</button>
      </div>

      ${state.offline
        ? renderEmptyState({
            title: "Queue & Topology Unavailable",
            subtitle: "Could not reach Jarvis Hub API.",
          })
        : nothing}

      <div style="font-weight:700">Smart Queue (${state.queue.length})</div>
      ${state.queue.length === 0
        ? renderEmptyState({ title: "Queue Empty", subtitle: "No queued or blocked tasks." })
        : state.queue.map(
            (q) => html`
              <div class="ha-glass-card" style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">
                <div>
                  <strong>${q.title || q.id || "Task"}</strong>
                  <div style="font-size:0.82rem;opacity:.75;margin-top:3px">
                    ${q.target ? `Target: ${q.target}` : ""}${q.priority ? ` · Priority: ${q.priority}` : ""}
                  </div>
                </div>
                ${renderStatusPill(q.status || "queued", q.status === "blocked" ? "warn" : "pos")}
              </div>
            `,
          )}

      <div style="font-weight:700;margin-top:6px">Topology Nodes (${state.topoNodes.length})</div>
      ${state.topoNodes.length === 0
        ? renderEmptyState({ title: "No Topology Data", subtitle: "Topology graph nodes appear once Hub responds." })
        : html`
            <div class="ha-kpi-grid">
              ${state.topoNodes.map(
                (n) => html`
                  <div class="ha-glass-card">
                    <div class="ha-hero-eyebrow">${n.kind || "node"}</div>
                    <div style="font-weight:700;margin:4px 0">${n.label || n.id}</div>
                    ${renderStatusPill(n.status || "online", n.status === "offline" ? "neg" : "pos")}
                  </div>
                `,
              )}
            </div>
          `}
    </div>
  `;
}
