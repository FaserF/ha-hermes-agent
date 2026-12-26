import { LitElement, html, nothing, svg } from "lit";
import { customElement, property, state } from "lit/decorators.js";
import repoMeta from "virtual:ha-repo-meta";
import {
  extractFlowValues,
  fetchOpenGitHubIssues,
  haAboutStyles,
  haChartStyles,
  haChatStyles,
  haConfigStyles,
  haControlStyles,
  haPanelShellStyles,
  haUiPrimitiveStyles,
  haUiTokens,
  isFlowDirty,
  loadIntegrationOptionsFlow,
  navigateToHaPath,
  reloadIntegrationConfigEntry,
  renderAboutView,
  renderAsyncView,
  renderChatComposer,
  renderChatThread,
  renderConfigView,
  renderConnectionPulse,
  renderHaNav,
  renderHaTopBar,
  renderToast,
  resolveInitialPanelRoute,
  submitIntegrationOptionsFlow,
  syncPanelUrl,
  type AboutViewState,
  type ConfigHassApi,
  type ConfigViewState,
  type HaChatMessage,
  type HaNavItem,
} from "@faserf/ha-ui";
import type { HassLike, HermesSnapshot } from "../../types";
import { appendHistoryPoint, findNumericState } from "./helpers";
import { renderJobsTab } from "./jobs-tab";
import { renderOverviewTab } from "./overview-tab";
import { hermesPanelStyles } from "./styles";

type TabId = "chat" | "overview" | "jobs" | "system";

@customElement("hermes-agent-panel")
export class HermesAgentPanel extends LitElement {
  static styles = [
    haUiTokens,
    haPanelShellStyles,
    haUiPrimitiveStyles,
    haControlStyles,
    haChartStyles,
    haAboutStyles,
    haConfigStyles,
    ...haChatStyles,
    hermesPanelStyles,
  ];

  @property({ attribute: false }) public hass?: HassLike & ConfigHassApi;
  @state() private _tab: TabId = "overview";
  @state() private _sysTab: "config" | "about" = "config";
  @state() private _snap?: HermesSnapshot;
  @state() private _prompt = "";
  @state() private _messages: HaChatMessage[] = [];
  @state() private _jobFilter = "all";
  @state() private _jobQuery = "";
  @state() private _busy = false;
  @state() private _loadAttempted = false;
  @state() private _sending = false;
  @state() private _msg = "";
  @state() private _err = "";
  @state() private _selectedDonut: number | null = null;
  @state() private _latencyHistory: number[] = [];
  @state() private _jobsHistory: number[] = [];
  @state() private _sessionsHistory: number[] = [];
  @state() private _about: AboutViewState = {
    subTab: "overview",
    readmeSectionId: repoMeta.readmeSections[0]?.id ?? "overview",
  };
  @state() private _cfg: ConfigViewState = { values: {} };
  @state() private _preferredEntryId?: string;

  connectedCallback(): void {
    super.connectedCallback();
    const initial = resolveInitialPanelRoute(repoMeta.panelConfig);
    if (initial.tab === "system") {
      this._tab = "system";
      this._sysTab = initial.sysTab;
      this._preferredEntryId = initial.entryId;
    } else if (initial.tab === "overview") {
      this._tab = "overview";
    }
  }

  willUpdate(changed: Map<string, unknown>): void {
    if (changed.has("hass") && this.hass && this._tab === "system" && this._sysTab === "config" && !this._cfg.entries && !this._cfg.loading) {
      void this._loadConfig(this._preferredEntryId);
    }
    if (changed.has("hass") && this.hass && !this._snap && !this._busy && !this._loadAttempted) {
      void this._load();
    }
  }

  private async _load(): Promise<void> {
    if (!this.hass) return;
    this._loadAttempted = true;
    this._busy = true;
    this._err = "";
    try {
      const snap = await this.hass.callWS<HermesSnapshot>({ type: "hermes_agent/snapshot" });
      this._snap = snap;
      this._jobsHistory = appendHistoryPoint(this._jobsHistory, snap.jobs.length);
      this._sessionsHistory = appendHistoryPoint(this._sessionsHistory, snap.sessions.length);
      const lat = findNumericState(this.hass, "_latency_ms");
      if (lat !== null) {
        this._latencyHistory = appendHistoryPoint(this._latencyHistory, lat);
      }
    } catch (err) {
      this._err = err instanceof Error ? err.message : String(err);
    } finally {
      this._busy = false;
    }
  }

  private async _refreshGateway(): Promise<void> {
    if (!this.hass) return;
    this._busy = true;
    this._err = "";
    try {
      if (this.hass.callService) {
        await this.hass.callService("hermes_agent", "refresh_status");
      }
      this._msg = "Gateway refresh requested.";
      await this._load();
    } catch (err) {
      this._err = err instanceof Error ? err.message : String(err);
    } finally {
      this._busy = false;
    }
  }

  private async _toggleEntity(entityId: string): Promise<void> {
    if (!this.hass?.callService) return;
    this._busy = true;
    this._err = "";
    try {
      await this.hass.callService("switch", "toggle", { entity_id: entityId });
      this._msg = `Toggled ${entityId}.`;
      await this._load();
    } catch (err) {
      this._err = err instanceof Error ? err.message : String(err);
    } finally {
      this._busy = false;
    }
  }

  private async _runPrompt(): Promise<void> {
    const prompt = this._prompt.trim();
    if (!this.hass || !prompt || this._sending) return;
    const now = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
    const msgId = `u-${Date.now()}`;
    this._messages = [...this._messages, { id: msgId, role: "user", author: "You", text: prompt, timestamp: now, status: "sending" }];
    this._prompt = "";
    this._sending = true;
    this._err = "";
    try {
      const res = await this.hass.callWS<{ response: string }>({ type: "hermes_agent/run_prompt", prompt });
      this._messages = [
        ...this._messages.map((m) => (m.id === msgId ? { ...m, status: "sent" as const } : m)),
        { id: `a-${Date.now()}`, role: "assistant", author: "Hermes", text: res.response || "Done.", timestamp: now },
      ];
    } catch (err) {
      this._messages = this._messages.map((m) => (m.id === msgId ? { ...m, status: "error" } : m));
      this._err = err instanceof Error ? err.message : String(err);
    } finally {
      this._sending = false;
    }
  }

  private async _job(jobId: string, action: "run" | "pause" | "resume"): Promise<void> {
    if (!this.hass) return;
    this._busy = true;
    try {
      await this.hass.callWS({ type: "hermes_agent/job_action", job_id: jobId, action });
      this._msg = `Job ${action} triggered.`;
      await this._load();
    } catch (err) {
      this._err = err instanceof Error ? err.message : String(err);
    } finally {
      this._busy = false;
    }
  }

  private _openSystem(sub: "config" | "about" = "config"): void {
    this._tab = "system";
    this._sysTab = sub;
    if (sub === "config" && this.hass && !this._cfg.entries && !this._cfg.loading) void this._loadConfig();
    if (sub === "about" && this._about.subTab === "issues" && !this._about.issues && !this._about.issuesLoading) void this._loadIssues();
  }

  private async _loadConfig(entryId?: string): Promise<void> {
    if (!this.hass) return;
    this._cfg = { ...this._cfg, loading: true, error: "", savedMsg: "" };
    try {
      this._cfg = { ...this._cfg, ...(await loadIntegrationOptionsFlow(this.hass, repoMeta.domain, entryId)) };
    } catch (err) {
      this._cfg = { ...this._cfg, loading: false, error: err instanceof Error ? err.message : String(err) };
    }
  }

  private async _saveConfig(overrideValues?: Record<string, unknown>): Promise<void> {
    const flowId = this._cfg.flow?.flow_id;
    if (!this.hass || !flowId) return;
    this._cfg = { ...this._cfg, saving: true, error: "", savedMsg: "" };
    try {
      const next = await submitIntegrationOptionsFlow(this.hass as any, flowId, overrideValues ?? this._cfg.values);
      if (next.type === "form" || next.type === "menu") {
        const hist = [...(this._cfg.stepHistory ?? []), next.step_id || next.type];
        this._cfg = {
          ...this._cfg,
          saving: false,
          flow: next,
          stepHistory: hist,
          values: next.type === "form" ? extractFlowValues(next) : this._cfg.values,
        };
      } else {
        this._cfg = { ...this._cfg, saving: false, flow: next, savedMsg: "Options saved." };
      }
    } catch (err) {
      this._cfg = { ...this._cfg, saving: false, error: err instanceof Error ? err.message : String(err) };
    }
  }

  private async _reloadEntry(entryId: string): Promise<void> {
    if (!this.hass) return;
    this._cfg = { ...this._cfg, reloadingEntry: true, error: "" };
    try {
      await reloadIntegrationConfigEntry(this.hass as any, entryId);
      await this._loadConfig(entryId);
    } catch (err) {
      this._cfg = { ...this._cfg, error: err instanceof Error ? err.message : String(err) };
    } finally {
      this._cfg = { ...this._cfg, reloadingEntry: false };
    }
  }

  private async _loadIssues(): Promise<void> {
    this._about = { ...this._about, issuesLoading: true, issuesError: "" };
    try {
      this._about = { ...this._about, issues: await fetchOpenGitHubIssues(repoMeta.githubRepo), issuesLoading: false };
    } catch (err) {
      this._about = { ...this._about, issuesLoading: false, issuesError: err instanceof Error ? err.message : String(err) };
    }
  }

  private _renderAsyncSection(mode: "overview" | "jobs") {
    return renderAsyncView<HermesSnapshot>(
      {
        loading: this._busy && !this._snap,
        error: !this._snap && this._err ? this._err : undefined,
        data: this._snap,
        isEmpty: (s) => !s,
      },
      {
        skeletonCount: 4,
        skeletonHeight: "5.5rem",
        skeletonLabel: "Loading Hermes Agent status…",
        errorHeading: "Could not reach Hermes Agent",
        onRetry: () => void this._load(),
        renderData: (snap) =>
          mode === "overview"
            ? renderOverviewTab({
                snap,
                hass: this.hass,
                busy: this._busy,
                selectedDonut: this._selectedDonut,
                latencyHistory: this._latencyHistory,
                jobsHistory: this._jobsHistory,
                sessionsHistory: this._sessionsHistory,
                onSelectDonut: (idx) => (this._selectedDonut = idx),
                onOpenChat: () => (this._tab = "chat"),
                onOpenJobs: () => (this._tab = "jobs"),
                onRefreshGateway: () => void this._refreshGateway(),
                onToggleEntity: (eid) => void this._toggleEntity(eid),
              })
            : renderJobsTab({
                snap,
                jobQuery: this._jobQuery,
                jobFilter: this._jobFilter,
                busy: this._busy,
                onQueryChange: (v) => (this._jobQuery = v),
                onFilterChange: (c) => (this._jobFilter = c),
                onJobAction: (jid, act) => void this._job(jid, act),
              }),
      },
    );
  }

  protected render() {
    const s = this._snap;
    const locale = (this.hass as any)?.locale?.language?.toLowerCase().startsWith("de") || (this.hass as any)?.language?.toLowerCase().startsWith("de") ? "de" : "en";
    const tabs: HaNavItem<"overview" | "chat" | "jobs">[] = [
      { id: "overview", label: "Overview", icon: svg`<svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor"><path d="M10 20v-6h4v6h5v-8h3L12 3 2 12h3v8z"/></svg>` },
      { id: "chat", label: "Chat", icon: svg`<svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor"><path d="M20 2H4c-1.1 0-2 .9-2 2v18l4-4h14c1.1 0 2-.9 2-2V4c0-1.1-.9-2-2-2z"/></svg>` },
      { id: "jobs", label: "Jobs", badge: s?.jobs.length || undefined, icon: svg`<svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor"><path d="M11.99 2C6.47 2 2 6.48 2 12s4.47 10 9.99 10C17.52 22 22 17.52 22 12S17.52 2 11.99 2zM12 20c-4.42 0-8-3.58-8-8s3.58-8 8-8 8 3.58 8 8-3.58 8-8 8zm.5-13H11v6l5.25 3.15.75-1.23-4.5-2.67z"/></svg>` },
    ];
    const icon = svg`<svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor"><path d="M12 2a2 2 0 0 1 2 2v2h4a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4V4a2 2 0 0 1 2-2z"/></svg>`;
    return html`
      ${renderHaTopBar({
        host: this,
        title: "Hermes Agent",
        icon,
        showBack: this._tab !== "overview",
        onBack: () => (this._tab = "overview"),
        actions: html`
          ${s ? renderConnectionPulse(s.online, s.online ? "Online" : "Offline") : nothing}
          <button class="ha-icon-btn" ?disabled=${this._busy} title="Refresh" aria-label="Refresh" @click=${() => this._load()}>
            <svg class=${this._busy ? "ha-spin" : ""} width="20" height="20" viewBox="0 0 24 24" fill="currentColor">
              <path d="M17.65 6.35A7.958 7.958 0 0 0 12 4c-4.42 0-7.99 3.58-7.99 8s3.57 8 7.99 8c3.73 0 6.84-2.55 7.73-6h-2.08A5.99 5.99 0 0 1 12 18c-3.31 0-6-2.69-6-6s2.69-6 6-6c1.66 0 3.14.69 4.22 1.78L13 11h7V4l-2.35 2.35z"/>
            </svg>
          </button>
        `,
      })}
      <div class="ha-content">
        ${this._tab === "chat"
          ? html`
              <div class="ha-tab-enter ha-chat-shell">
                ${renderChatThread(this._messages, "Hermes Agent Chat", "Send a prompt or task directly to Hermes.")}
                ${renderChatComposer({
                  value: this._prompt,
                  placeholder: "Ask Hermes to automate, inspect, or run a task...",
                  sending: this._sending,
                  sendLabel: "Send",
                  onInput: (v) => (this._prompt = v),
                  onSend: () => void this._runPrompt(),
                })}
              </div>
            `
          : this._tab === "overview"
            ? this._renderAsyncSection("overview")
            : this._tab === "jobs"
              ? this._renderAsyncSection("jobs")
              : html`
                  <div class="ha-subtabs">
                    <button class="ha-subtab ${this._sysTab === "config" ? "active" : ""}" @click=${() => this._openSystem("config")}>Integration Config</button>
                    <button class="ha-subtab ${this._sysTab === "about" ? "active" : ""}" @click=${() => this._openSystem("about")}>About & README</button>
                  </div>
                  ${this._sysTab === "config"
                    ? renderConfigView(repoMeta.domain, this._cfg, (k, v) => {
                        const nextValues = { ...this._cfg.values, [k]: v };
                        this._cfg = { ...this._cfg, values: nextValues, dirty: isFlowDirty(this._cfg.initialValues, nextValues) };
                      }, () => void this._saveConfig(), (eid) => void this._loadConfig(eid), this, {
                        meta: repoMeta,
                        hass: this.hass as any,
                        locale,
                        onToggleInfo: (key) => (this._cfg = { ...this._cfg, openInfoKeys: { ...this._cfg.openInfoKeys, [key]: !this._cfg.openInfoKeys?.[key] } }),
                        onToggleSecret: (key) => (this._cfg = { ...this._cfg, revealedSecrets: { ...this._cfg.revealedSecrets, [key]: !this._cfg.revealedSecrets?.[key] } }),
                        onSelectMenu: (nextStepId) => void this._saveConfig({ next_step_id: nextStepId }),
                        onBackStep: () => void this._loadConfig(this._cfg.selectedEntryId),
                        onOpenReadme: (sectionId) => {
                          this._about = { ...this._about, subTab: "readme", readmeSectionId: sectionId };
                          this._openSystem("about");
                        },
                        onReloadEntry: (eid) => void this._reloadEntry(eid),
                        onNavigateHa: (path) => navigateToHaPath(path),
                        onCopyDeepLink: (url) => { void navigator.clipboard?.writeText(url); },
                      })
                    : renderAboutView(repoMeta, this._about, (patch) => {
                        this._about = { ...this._about, ...patch };
                        syncPanelUrl({ tab: "system", sysTab: "about", aboutSubTab: this._about.subTab, readmeSectionId: this._about.readmeSectionId });
                        if (patch.subTab === "issues" && !this._about.issues && !this._about.issuesLoading) void this._loadIssues();
                      }, () => void this._loadIssues(), {
                        locale,
                        onNavigateHa: (path) => navigateToHaPath(path),
                        onCopyText: (text) => { void navigator.clipboard?.writeText(text); },
                        onOpenSettings: () => this._openSystem("config"),
                      })}
                `}
      </div>
      ${renderHaNav(tabs, this._tab === "system" ? "overview" : this._tab, (id) => (this._tab = id), "Hermes sections", {
        active: this._tab === "system",
        label: "Config & About",
        onClick: () => this._openSystem(this._sysTab),
      })}
      ${renderToast(this._err || this._msg, this._err ? "err" : "ok", undefined, undefined, () => {
        this._err = "";
        this._msg = "";
      })}
    `;
  }
}
