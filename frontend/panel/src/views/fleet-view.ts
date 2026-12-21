import { html, nothing } from "lit";
import { renderEmptyState, renderStatusPill } from "@faserf/ha-ui";

export interface FleetState {
  loading: boolean;
  agents: Array<{ id?: string; name?: string; node?: string; status?: string; role?: string }>;
  nodes: Array<{ id?: string; name?: string; status?: string; load?: string }>;
  offline: boolean;
}

export function renderFleetView(
  state: FleetState,
  onRefresh: () => void,
  onAction: (action: "spawn" | "cancel" | "wake", target?: string, agentId?: string) => void,
) {
  return html`
    <div class="ha-tab-enter" style="display:flex;flex-direction:column;gap:12px">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">
        <div>
          <div class="ha-hero-eyebrow">OmniConductor & Workers</div>
          <div style="font-size:1.15rem;font-weight:700">Compute Fleet</div>
        </div>
        <div style="display:flex;gap:8px">
          <button class="ha-ui-btn" @click=${() => onAction("wake", "dell")}>Wake Dell</button>
          <button class="ha-ui-btn primary" ?disabled=${state.loading} @click=${onRefresh}>Refresh Fleet</button>
        </div>
      </div>

      ${state.offline
        ? renderEmptyState({
            title: "Hub Fleet Offline",
            subtitle: "Jarvis Hub is unreachable right now. Retry when online.",
          })
        : nothing}

      ${state.nodes.length > 0
        ? html`
            <div class="ha-kpi-grid">
              ${state.nodes.map(
                (n) => html`
                  <div class="ha-glass-card">
                    <div style="display:flex;justify-content:space-between;align-items:center;gap:8px">
                      <strong>${n.name || n.id || "Worker"}</strong>
                      ${renderStatusPill(n.status || "unknown", n.status === "online" ? "pos" : "warn")}
                    </div>
                    ${n.load ? html`<div style="margin-top:6px;font-size:0.85rem;opacity:.8">Load: ${n.load}</div>` : nothing}
                  </div>
                `,
              )}
            </div>
          `
        : nothing}

      <div style="font-weight:700;margin-top:4px">Active Agents (${state.agents.length})</div>
      ${state.agents.length === 0
        ? renderEmptyState({
            title: "No Active Agents",
            subtitle: "Spawn a task on Dell, Oracle, or HA when needed.",
          })
        : state.agents.map(
            (a) => html`
              <div class="ha-glass-card interactive" style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap">
                <div>
                  <strong>${a.name || a.id || "Agent"}</strong>
                  <div style="margin-top:4px;display:flex;gap:8px;align-items:center">
                    ${renderStatusPill(a.status || "running", a.status === "error" ? "neg" : "pos")}
                    ${a.node ? html`<span style="font-size:0.82rem;opacity:.8">${a.node}</span>` : nothing}
                    ${a.role ? html`<span style="font-size:0.82rem;opacity:.7">${a.role}</span>` : nothing}
                  </div>
                </div>
                ${a.id
                  ? html`<button class="ha-ui-btn" @click=${() => onAction("cancel", a.node, a.id)}>Cancel</button>`
                  : nothing}
              </div>
            `,
          )}
    </div>
  `;
}
