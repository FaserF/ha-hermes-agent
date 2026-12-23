import { css } from "lit";

export const tvAmbientStyles = css`
  :host {
    display: block;
    position: fixed;
    inset: 0;
    z-index: 9;
    width: 100vw;
    height: 100vh;
    background: #020617;
    color: #f8fafc;
    overflow: hidden;
    font-family: system-ui, -apple-system, "Segoe UI", sans-serif;
  }
  .stage { position: relative; width: 100%; height: 100%; overflow: hidden; }
  .bg { position: absolute; inset: 0; background-size: cover; background-position: center; opacity: 0; transition: opacity 1.4s ease-in-out; will-change: transform, opacity; }
  .bg.show { opacity: 1; }
  .bg.kb { animation: kb 34s linear infinite alternate; }
  .bg.dim-art { filter: blur(6px) brightness(0.62) saturate(1.15); transform: scale(1.06); }
  @keyframes kb { from { transform: scale(1); } to { transform: scale(1.06); } }
  .vignette { position: absolute; inset: 0; background: linear-gradient(180deg, rgba(2,6,23,.44) 0%, rgba(2,6,23,.14) 42%, rgba(2,6,23,.62) 100%); pointer-events: none; }
  .vignette.night { background: radial-gradient(circle at 50% 45%, rgba(2,6,23,.55) 0%, rgba(2,6,23,.92) 85%); }
  .dim { position: absolute; inset: 0; background: #000; pointer-events: none; transition: opacity 1s ease; }
  .content { position: relative; z-index: 2; height: 100%; box-sizing: border-box; padding: 2.6rem 3.4rem 1.8rem; display: flex; flex-direction: column; justify-content: space-between; transition: transform 2s ease-in-out; }
  .top { display: flex; justify-content: space-between; align-items: flex-start; gap: 2rem; }
  .mode-badge { display: inline-flex; align-items: center; gap: 0.4rem; font-size: 0.72rem; letter-spacing: 0.1em; font-weight: 700; text-transform: uppercase; color: rgba(226,232,240,.82); background: rgba(15,23,42,.38); border: 1px solid rgba(255,255,255,.12); border-radius: 999px; padding: 0.2rem 0.65rem; margin-bottom: 0.55rem; backdrop-filter: blur(10px); }
  .clock-wrap { display: flex; align-items: baseline; gap: 0.25rem; line-height: 0.94; }
  .clock { font-size: clamp(4.2rem, 8.2vw, 7.2rem); font-weight: 700; letter-spacing: -0.04em; text-shadow: 0 4px 22px rgba(0,0,0,.55); }
  .clock.hero { font-size: clamp(6rem, 13vw, 11rem); font-weight: 300; letter-spacing: -0.05em; }
  .sec { font-size: clamp(1.8rem, 3vw, 2.8rem); font-weight: 500; color: rgba(203,213,225,.85); }
  .date { font-size: clamp(1.15rem, 1.9vw, 1.65rem); color: rgba(226,232,240,.92); margin-top: 0.4rem; font-weight: 500; text-shadow: 0 2px 10px rgba(0,0,0,.5); }
  .weather { text-align: right; max-width: 46%; }
  .w-main { font-size: clamp(2rem, 3.6vw, 3.1rem); font-weight: 700; text-shadow: 0 4px 18px rgba(0,0,0,.55); }
  .w-sub { font-size: clamp(0.96rem, 1.35vw, 1.2rem); color: rgba(226,232,240,.9); margin-top: 0.2rem; text-shadow: 0 2px 8px rgba(0,0,0,.5); }
  .chips { display: flex; flex-wrap: wrap; justify-content: flex-end; gap: 0.45rem; margin-top: 0.55rem; }
  .chip { background: rgba(15,23,42,.38); backdrop-filter: blur(12px); border: 1px solid rgba(255,255,255,.14); padding: 0.3rem 0.7rem; border-radius: 10px; font-size: 0.94rem; color: #f1f5f9; }
  .warn { background: rgba(185,28,28,.72); border-color: rgba(248,113,113,.75); color: #fff; font-weight: 700; }
  .mid { display: flex; flex-wrap: wrap; gap: 0.9rem; align-items: center; margin: auto 0 1.2rem; }
  .pill { background: rgba(11,17,32,.44); backdrop-filter: blur(14px); border: 1px solid rgba(56,189,248,.38); border-radius: 14px; padding: 0.7rem 1.25rem; font-size: clamp(1rem, 1.45vw, 1.22rem); font-weight: 600; color: #f8fafc; max-width: 48vw; }
  .pill.media { border-color: rgba(167,139,250,.55); }
  .pill.energy { border-color: rgba(52,211,153,.5); }
  .insights { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 1.15rem; margin-top: auto; margin-bottom: 1rem; }
  .insights.wide { grid-template-columns: repeat(3, minmax(0, 1fr)); }
  .card { background: rgba(11,17,32,.42); backdrop-filter: blur(16px); border: 1.2px solid rgba(56,189,248,.38); border-radius: 18px; padding: 1.05rem 1.35rem; }
  .card-row { display: flex; align-items: center; justify-content: space-between; gap: 1rem; }
  .card-body { flex: 1; min-width: 0; }
  .qr-box { flex-shrink: 0; display: flex; flex-direction: column; align-items: center; gap: 0.2rem; }
  .qr-img { width: 68px; height: 68px; border-radius: 8px; background: #fff; padding: 2px; box-shadow: 0 4px 12px rgba(0,0,0,.35); image-rendering: pixelated; }
  .qr-lbl { font-size: 0.62rem; letter-spacing: 0.06em; text-transform: uppercase; color: rgba(226,232,240,.72); font-weight: 700; }
  .cat { font-size: 0.78rem; letter-spacing: 0.08em; font-weight: 800; text-transform: uppercase; font-family: ui-monospace, monospace; }
  .ctitle { font-size: clamp(1.12rem, 1.65vw, 1.5rem); font-weight: 700; margin: 0.35rem 0 0.3rem; color: #fff; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
  .csub { font-size: clamp(0.9rem, 1.15vw, 1.06rem); color: rgba(226,232,240,.88); display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
  .media-hero { display: flex; align-items: center; gap: 2.2rem; margin: auto 0; background: rgba(11,17,32,.46); backdrop-filter: blur(18px); border: 1.2px solid rgba(167,139,250,.45); border-radius: 24px; padding: 1.8rem 2.2rem; max-width: 78vw; }
  .media-art { width: clamp(140px, 16vw, 220px); height: clamp(140px, 16vw, 220px); border-radius: 16px; object-fit: cover; box-shadow: 0 12px 32px rgba(0,0,0,.55); flex-shrink: 0; }
  .media-meta { flex: 1; min-width: 0; }
  .media-src { font-size: 0.85rem; text-transform: uppercase; letter-spacing: 0.1em; color: #c4b5fd; font-weight: 700; margin-bottom: 0.45rem; }
  .media-title { font-size: clamp(1.6rem, 2.8vw, 2.5rem); font-weight: 800; color: #fff; line-height: 1.12; }
  .media-sub { font-size: clamp(1.05rem, 1.5vw, 1.35rem); color: #cbd5e1; margin-top: 0.4rem; }
  .progress-wrap { height: 6px; border-radius: 999px; background: rgba(255,255,255,.18); margin-top: 1.1rem; overflow: hidden; }
  .progress-fill { height: 100%; background: linear-gradient(90deg, #38bdf8, #a78bfa); border-radius: 999px; transition: width 1s linear; }
  .night-center { margin: auto; text-align: center; }
  .energy-grid { display: grid; grid-template-columns: 1.1fr 1.6fr; gap: 1.4rem; margin: auto 0; }
  .power-big { font-size: clamp(3rem, 5.8vw, 5rem); font-weight: 800; color: #34d399; line-height: 1; margin: 0.5rem 0; }
  .list-pills { display: flex; flex-wrap: wrap; gap: 0.5rem; margin-top: 0.7rem; }
  .bottom { display: flex; justify-content: space-between; align-items: center; gap: 1rem; flex-wrap: wrap; }
  .kpi-groups { display: flex; align-items: center; gap: 0.9rem; flex-wrap: wrap; }
  .kpis { display: flex; flex-wrap: wrap; gap: 0.55rem; align-items: center; }
  .kpi { background: rgba(11,17,32,.42); backdrop-filter: blur(12px); border: 1px solid rgba(255,255,255,.14); border-radius: 11px; padding: 0.4rem 0.85rem; font-size: 0.98rem; font-weight: 600; color: #f1f5f9; white-space: nowrap; }
  .kpi.pinned { border-color: rgba(56,189,248,.32); background: rgba(11,17,32,.48); }
  .credit { font-size: 0.8rem; color: rgba(226,232,240,.72); white-space: nowrap; text-shadow: 0 1px 6px rgba(0,0,0,.6); }
  @media (max-width: 900px) {
    .content { padding: 1.4rem; }
    .insights, .insights.wide, .energy-grid { grid-template-columns: 1fr; }
    .weather { max-width: 100%; text-align: left; }
    .chips { justify-content: flex-start; }
    .top, .media-hero { flex-direction: column; max-width: 100%; }
  }
`;
