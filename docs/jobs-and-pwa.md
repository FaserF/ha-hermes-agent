# Cron / Job CRUD, Calendar & PWA Support

`ha-hermes-agent` turns Home Assistant `2026.12.2+` into your primary daily control center for Hermes Agent while keeping heavy backend daemons headless on the agent host.

## New Services (Cron / Job CRUD)

- `hermes_agent.create_job` (`name`, `schedule`, `prompt`, optional `enabled`, `channel`, `model`)
- `hermes_agent.update_job` (`job_id`, optional `name`, `schedule`, `prompt`, `enabled`, `channel`, `model`)
- `hermes_agent.delete_job` (`job_id`)
- `hermes_agent.list_jobs` (returns `count` and `jobs`)

All 4 services support optional response data (`SupportsResponse.OPTIONAL`) and automatically refresh the coordinator after mutations.

## Native Calendar Entity

- `calendar.<entry>_scheduled_jobs` exposes upcoming non-paused Hermes Cron runs natively in Home Assistant Calendar and Halcyon's `Agenda` card.

## Optional `ha-omniroute` Synergy

- `hermes_agent/snapshot` and `hermes_agent/omniroute_briefing` WebSocket commands automatically include the live `sensor.omniroute_*_home_briefing` summary, priority, suggested actions, and anomalies when `ha-omniroute` is installed (gracefully `null` otherwise).

## PWA Support

- Static panel assets include `manifest.webmanifest` (`display: standalone`, `start_url: /hermes-agent`) and a safe `sw.js` that caches only versioned files under `/api/hermes_agent/static/` (never authenticated API or WebSocket traffic).
