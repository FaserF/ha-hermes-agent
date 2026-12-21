import { html } from "lit";

export interface VoiceState {
  active: boolean;
  muted: boolean;
  status: string;
}

export function renderVoiceBar(
  state: VoiceState,
  onAction: (action: "start" | "stop" | "mute" | "unmute") => void,
) {
  return html`
    <div class="ha-glass-card" style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:8px;padding:8px 12px;flex-wrap:wrap">
      <div style="display:flex;align-items:center;gap:8px;font-size:0.88rem">
        <strong>Voice</strong>
        <span style="opacity:.8">${state.status || (state.active ? "Active" : "Idle")}</span>
      </div>
      <div style="display:flex;gap:6px">
        ${state.active
          ? html`
              <button class="ha-ui-btn" @click=${() => onAction(state.muted ? "unmute" : "mute")}>${state.muted ? "Unmute" : "Mute"}</button>
              <button class="ha-ui-btn" @click=${() => onAction("stop")}>End Call</button>
            `
          : html`<button class="ha-ui-btn primary" @click=${() => onAction("start")}>Start Voice</button>`}
      </div>
    </div>
  `;
}
