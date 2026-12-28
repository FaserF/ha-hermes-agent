import { css } from "lit";

export const hermesPanelStyles = css`
  :host {
    --faserf-ok: oklch(0.72 0.16 150);
    --faserf-warn: oklch(0.78 0.16 75);
    --faserf-err: oklch(0.66 0.20 25);
    --faserf-info: oklch(0.68 0.15 240);
    --faserf-surface-2: color-mix(in oklch, var(--primary-text-color) 6%, var(--card-background-color));
    --faserf-accent-soft: color-mix(in oklch, var(--faserf-accent) 16%, transparent);
    --faserf-accent-300: color-mix(in oklch, var(--faserf-accent) 72%, var(--primary-text-color));
  }
  :host([data-faserf-theme="dark"]),
  :host([data-faserf-theme="oled"]) {
    --faserf-text: oklch(0.985 0 0);
    --faserf-text-muted: oklch(0.74 0.012 286);
  }
  svg text {
    fill: var(--faserf-text, var(--primary-text-color));
  }
  svg text[fill*="muted"] {
    fill: var(--faserf-text-muted, var(--secondary-text-color));
  }

  .hermes-stack {
    display: flex;
    flex-direction: column;
    gap: var(--faserf-space-md, 1rem);
  }

  .hermes-kpi-card {
    display: flex;
    flex-direction: column;
    gap: var(--faserf-space-xs, 0.375rem);
  }

  .hermes-kpi-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--faserf-space-xs, 0.5rem);
  }

  .hermes-kpi-value {
    font-size: var(--faserf-text-xl, 1.5rem);
    font-weight: 800;
    line-height: 1.15;
    color: var(--faserf-text);
    font-variant-numeric: tabular-nums;
  }

  .hermes-kpi-sub {
    font-size: var(--faserf-text-xs, 0.75rem);
    color: var(--faserf-text-muted);
    font-variant-numeric: tabular-nums;
  }

  .hermes-charts-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
    gap: var(--faserf-space-md, 1rem);
  }

  .hermes-section-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--faserf-space-sm, 0.75rem);
    margin-bottom: var(--faserf-space-sm, 0.75rem);
  }

  .hermes-section-title {
    margin: 0;
    font-size: var(--faserf-text-base, 1rem);
    font-weight: 700;
    color: var(--faserf-text);
  }

  .hermes-list {
    display: flex;
    flex-direction: column;
    gap: var(--faserf-space-xs, 0.5rem);
  }

  .hermes-row-card {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--faserf-space-sm, 0.75rem);
    flex-wrap: wrap;
  }

  .hermes-row-main {
    display: flex;
    flex-direction: column;
    gap: 2px;
    min-width: 0;
    flex: 1 1 180px;
  }

  .hermes-row-title {
    font-weight: 600;
    color: var(--faserf-text);
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .hermes-row-meta {
    font-size: var(--faserf-text-xs, 0.75rem);
    color: var(--faserf-text-muted);
    font-variant-numeric: tabular-nums;
  }

  .hermes-actions {
    display: flex;
    align-items: center;
    gap: var(--faserf-space-xs, 0.5rem);
    flex-wrap: wrap;
  }

  .hermes-diag-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
    gap: var(--faserf-space-sm, 0.75rem);
  }

  .hermes-diag-item {
    display: flex;
    flex-direction: column;
    gap: 6px;
    padding: var(--faserf-space-sm, 0.75rem);
    border-radius: var(--faserf-radius-md, 14px);
    background: var(--faserf-surface-2);
    border: 1px solid var(--faserf-border);
  }

  .hermes-diag-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 6px;
  }

  .hermes-diag-domain {
    font-size: var(--faserf-text-xs, 0.72rem);
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: var(--faserf-text-muted);
  }

  .hermes-diag-name {
    font-size: var(--faserf-text-sm, 0.875rem);
    font-weight: 600;
    color: var(--faserf-text);
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .hermes-diag-value {
    font-size: var(--faserf-text-base, 1rem);
    font-weight: 700;
    color: var(--faserf-text);
    font-variant-numeric: tabular-nums;
  }

  .hermes-pill-row {
    margin-top: 4px;
    display: flex;
    align-items: center;
    gap: 6px;
    flex-wrap: wrap;
  }

  .hermes-hero-actions {
    display: flex;
    gap: var(--faserf-space-xs, 0.5rem);
    flex-wrap: wrap;
  }

  button:focus-visible,
  a:focus-visible,
  input:focus-visible,
  select:focus-visible,
  textarea:focus-visible {
    outline: 2px solid var(--faserf-accent, var(--primary-color));
    outline-offset: 2px;
  }

  @media (prefers-reduced-motion: reduce) {
    *,
    *::before,
    *::after {
      animation-duration: 0.01ms !important;
      animation-iteration-count: 1 !important;
      transition-duration: 0.01ms !important;
      scroll-behavior: auto !important;
    }
  }
`;
