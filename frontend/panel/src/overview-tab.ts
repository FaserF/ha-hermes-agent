import { html, nothing } from "lit";
import {
  fmtNumber,
  fmtRelative,
  renderBarComparison,
  renderDonutChartSvg,
  renderEmptyState,
  renderHeroCard,
  renderSparklineSvg,
  renderStatusPill,
} from "@faserf/ha-ui";
import type { HassLike, HermesSnapshot } from "../../types";
import {
  buildInventoryBars,
  buildJobDonutSegments,
  extractHermesDiagnostics,
  findNumericState,
} from "./helpers";

export interface OverviewTabProps {
  snap: HermesSnapshot;
  hass?: HassLike;
  busy: boolean;
  selectedDonut: number | null;
  latencyHistory: number[];
  jobsHistory: number[];
  sessionsHistory: number[];
  onSelectDonut: (idx: number | null) => void;
  onOpenChat: () => void;
  onOpenJobs: () => void;
  onRefreshGateway: () => void;
  onToggleEntity: (entityId: string) => void;
}

export function renderOverviewTab(props: OverviewTabProps) {
  const { snap, hass, busy } = props;
  const latencyMs = findNumericState(hass, "_latency_ms");
  const tokensToday = findNumericState(hass, "_tokens_today");
  const diagnostics = extractHermesDiagnostics(hass);
  const donutSegments = buildJobDonutSegments(snap);
  const inventoryBars = buildInventoryBars(snap);

  return html`
    <div class="ha-tab-enter hermes-stack">
      ${renderHeroCard({
        eyebrow: "Hermes Agent Daemon",
        value: snap.online ? "Online" : "Offline",
        subtitle: `${fmtNumber(snap.models_count)} models · ${fmtNumber(snap.skills_count)} skills · ${fmtNumber(snap.toolsets_count)} toolsets`,
        badge: renderStatusPill(snap.online ? "Healthy" : "Unreachable", snap.online ? "pos" : "neg"),
        actions: html`
          <div class="hermes-hero-actions">
            <button class="ha-ui-btn primary" @click=${props.onOpenChat}>Open Chat</button>
            <button class="ha-ui-btn" ?disabled=${busy} @click=${props.onRefreshGateway}>Refresh Gateway</button>
          </div>
        `,
      })}

      <div class="ha-kpi-grid">
        <div class="ha-glass-card hermes-kpi-card">
          <div class="hermes-kpi-top">
            <span class="ha-hero-eyebrow">Models</span>
            ${renderSparklineSvg([snap.models_count, snap.skills_count, snap.toolsets_count], {
              color: "var(--faserf-accent)",
              label: "Capabilities trend",
            }) ?? nothing}
          </div>
          <div class="hermes-kpi-value">${fmtNumber(snap.models_count)}</div>
          <div class="hermes-kpi-sub">${fmtNumber(snap.skills_count)} skills loaded</div>
        </div>

        <div class="ha-glass-card hermes-kpi-card">
          <div class="hermes-kpi-top">
            <span class="ha-hero-eyebrow">Sessions</span>
            ${renderSparklineSvg(props.sessionsHistory, {
              color: "var(--faserf-info)",
              label: "Sessions trend",
            }) ?? nothing}
          </div>
          <div class="hermes-kpi-value">${fmtNumber(snap.sessions.length)}</div>
          <div class="hermes-kpi-sub">${tokensToday !== null ? `${fmtNumber(tokensToday)} tokens today` : `${fmtNumber(snap.toolsets_count)} toolsets`}</div>
        </div>

        <div class="ha-glass-card hermes-kpi-card">
          <div class="hermes-kpi-top">
            <span class="ha-hero-eyebrow">Scheduled Jobs</span>
            ${renderSparklineSvg(props.jobsHistory, {
              color: "var(--faserf-ok)",
              label: "Jobs trend",
            }) ?? nothing}
          </div>
          <div class="hermes-kpi-value">${fmtNumber(snap.jobs.length)}</div>
          <div class="hermes-kpi-sub">${fmtNumber(snap.jobs.filter((j) => j.enabled !== false).length)} enabled</div>
        </div>

        <div class="ha-glass-card hermes-kpi-card">
          <div class="hermes-kpi-top">
            <span class="ha-hero-eyebrow">Latency</span>
            ${renderSparklineSvg(props.latencyHistory, {
              color: "var(--faserf-warn)",
              label: "Latency trend",
            }) ?? nothing}
          </div>
          <div class="hermes-kpi-value">${latencyMs !== null ? `${fmtNumber(latencyMs)} ms` : "—"}</div>
          <div class="hermes-kpi-sub">${snap.online ? "Gateway reachable" : "Check connection"}</div>
        </div>
      </div>

      <div class="hermes-charts-grid">
        <div class="ha-chart-card">
          <div class="ha-chart-header">
            <h3 class="ha-chart-title">Job Allocation</h3>
            <button class="ha-ui-btn" @click=${props.onOpenJobs}>Manage Jobs</button>
          </div>
          ${renderDonutChartSvg(donutSegments, {
            title: "Job Allocation",
            centerLabel: "Jobs",
            centerValue: fmtNumber(snap.jobs.length),
            selectedIndex: props.selectedDonut,
            onSelect: props.onSelectDonut,
            emptyHeading: "No jobs scheduled",
          })}
        </div>

        <div class="ha-chart-card">
          <div class="ha-chart-header">
            <h3 class="ha-chart-title">Capability Inventory</h3>
          </div>
          ${renderBarComparison(inventoryBars, {
            emptyHeading: "No inventory metrics yet",
          })}
        </div>
      </div>

      <div class="ha-glass-card">
        <div class="hermes-section-head">
          <h3 class="hermes-section-title">Recent Sessions</h3>
          <span class="hermes-row-meta">${fmtNumber(snap.sessions.length)} active</span>
        </div>
        ${snap.sessions.length === 0
          ? renderEmptyState({
              title: "No Active Sessions",
              subtitle: "Start a conversation in the Chat tab to create a session.",
            })
          : html`
              <div class="hermes-list">
                ${snap.sessions.slice(0, 6).map((sess) => {
                  const sid = sess.id || sess.session_id || "session";
                  return html`
                    <div class="hermes-row-card">
                      <div class="hermes-row-main">
                        <span class="hermes-row-title">${sess.title || sid}</span>
                        <span class="hermes-row-meta">${sess.updated_at ? fmtRelative(sess.updated_at) : sid}</span>
                      </div>
                      <button class="ha-ui-btn" @click=${props.onOpenChat}>Open</button>
                    </div>
                  `;
                })}
              </div>
            `}
      </div>

      ${diagnostics.length > 0
        ? html`
            <div class="ha-glass-card">
              <div class="hermes-section-head">
                <h3 class="hermes-section-title">Entity Diagnostics</h3>
                <span class="hermes-row-meta">${fmtNumber(diagnostics.length)} entities</span>
              </div>
              <div class="hermes-diag-grid">
                ${diagnostics.map(
                  (d) => html`
                    <div class="hermes-diag-item">
                      <div class="hermes-diag-head">
                        <span class="hermes-diag-domain">${d.domain}</span>
                        ${renderStatusPill(d.state, d.tone)}
                      </div>
                      <div class="hermes-diag-name" title=${d.entityId}>${d.name}</div>
                      <div class="hermes-diag-value">
                        ${d.unit ? `${d.state} ${d.unit}` : d.state}
                      </div>
                      ${d.isToggleable
                        ? html`
                            <button
                              class="ha-ui-btn"
                              ?disabled=${busy}
                              @click=${() => props.onToggleEntity(d.entityId)}
                            >
                              ${d.state === "on" ? "Turn Off" : "Turn On"}
                            </button>
                          `
                        : nothing}
                    </div>
                  `,
                )}
              </div>
            </div>
          `
        : nothing}
    </div>
  `;
}
