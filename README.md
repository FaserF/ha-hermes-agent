<!-- readme:header-start -->
<!-- ha-marketplace:exclude-start -->
<p align="center">
  <img src="https://opengraph.githubassets.com/1/FaserF/ha-hermes-agent" alt="Hermes Agent Banner" width="100%">
</p>
<!-- ha-marketplace:exclude-end -->

# Hermes Agent

<!-- ha-marketplace:exclude-start -->
[![CI](https://img.shields.io/github/actions/workflow/status/FaserF/ha-hermes-agent/ci.yml?label=CI&style=flat-square)](https://github.com/FaserF/ha-hermes-agent/actions/workflows/ci.yml)
[![Downloads](https://img.shields.io/github/downloads/FaserF/ha-hermes-agent/latest/hermes_agent.zip?label=Downloads&style=flat-square)](https://github.com/FaserF/ha-hermes-agent/releases)
[![GitHub Release](https://img.shields.io/github/v/release/FaserF/ha-hermes-agent?style=flat-square)](https://github.com/FaserF/ha-hermes-agent/releases)
[![License](https://img.shields.io/github/license/FaserF/ha-hermes-agent?style=flat-square)](LICENSE)
[![Home Assistant Marketplace](https://img.shields.io/badge/HA-Marketplace-blue?style=flat-square)](https://my.home-assistant.io/redirect/marketplace_repository/?repository=FaserF/ha-hermes-agent&category=integration)
[![Add to Home Assistant](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=hermes_agent)
[![Documentation](https://img.shields.io/badge/docs-Documentation-blue?style=flat-square)](https://faserf.github.io/ha-hermes-agent/)
<!-- ha-marketplace:exclude-end -->

Homeassistant custom integration to integrate your Hermes Agent instance

## 🧭 Quick Links

[📖 Docs](https://faserf.github.io/ha-hermes-agent/) · [🚀 Quickstart](#-quickstart) · [📦 Installation](#-installation) · [🐛 Issues](https://github.com/FaserF/ha-hermes-agent/issues) · [🏠 All HA Projects](https://faserf.github.io/hassio-addons/store/) · [🤝 Contributing](#-contributing) · [❤️ Support](#-support-this-project) · [📄 License](#-license)
<!-- readme:header-end -->

<!-- readme:docs-start -->
## 📖 Website, Live Demo & Documentation

> Explore the documentation at **[https://faserf.github.io/ha-hermes-agent/](https://faserf.github.io/ha-hermes-agent/)** — configuration guides, usage examples, and troubleshooting.

[🛡️ Security](https://faserf.github.io/ha-hermes-agent/security/) · [📄 Jobs And Pwa](https://faserf.github.io/ha-hermes-agent/jobs-and-pwa/)
<!-- readme:docs-end -->

<!-- readme:auto-start -->

## 🏗️ Overview

Homeassistant custom integration to integrate your Hermes Agent instance

- **Home Assistant Domain:** `hermes_agent` (`local_polling`)

## 📋 Prerequisites

- Home Assistant `2025.1.0+`
- HACS / Home Assistant Marketplace (recommended) or manual copy

## 🚀 Quickstart

1. Install via **Home Assistant Marketplace** or copy `custom_components/hermes_agent` into your HA `/config/custom_components/`.
2. Restart Home Assistant.
3. Go to **Settings → Devices & Services → Add Integration** and select **Hermes Agent**.

## ⚙️ Configuration

| Key | Scope | Type | Description |
| :--- | :--- | :--- | :--- |
| `api_url` | `config:user, config:reconfigure` | `string/auto` | API URL |
| `api_key` | `config:user, config:reconfigure, config:reauth_confirm` | `string/auto` | API Key (optional) |
| `privacy_accepted` | `config:privacy` | `string/auto` | I understand and accept this data processing |
| `sentinel_issues_opt_in` | `config:privacy` | `string/auto` | Optional: Share redacted error & diagnostic reports via HA Sentinel |
| `sentinel_analytics_opt_in` | `config:privacy` | `string/auto` | Optional: Share anonymous usage counters via HA Sentinel |
| `chat_model` | `options:init` | `option` | Conversation Model |
| `prompt` | `options:init` | `option` | Assist System Prompt |
| `temperature` | `options:init` | `option` | Assist Temperature |
| `top_p` | `options:init` | `option` | Assist Top P |
| `max_tokens` | `options:init` | `option` | Assist Max Tokens |
| `llm_hass_api` | `options:init` | `option` | Assist LLM API (Tool Calling) |
| `ai_task_model` | `options:init` | `option` | AI Task Model |
| `ai_task_prompt` | `options:init` | `option` | AI Task System Prompt |
| `ai_task_temperature` | `options:init` | `option` | AI Task Temperature |
| `ai_task_max_tokens` | `options:init` | `option` | AI Task Max Tokens |
| `scan_interval` | `options:init` | `option` | Poll Interval (seconds) |
| `enable_fleet_event_bridge` | `options:init` | `option` | Enable Fleet Event Bridge |
| `fleet_event_bridge_domains` | `options:init` | `option` | Fleet Event Bridge Domains |
| `plugin_api_url` | `options:init` | `option` | Hermes Plugin / Dashboard URL (optional) |
| `dual_ai_enabled` | `options:init` | `option` | Enable System 1 Fast Pre-Router |
| `sys1_api_url` | `options:init` | `option` | System 1 API URL (OmniRoute) |
| `sys1_api_key` | `options:init` | `option` | System 1 API Key (optional) |
| `sys1_model` | `options:init` | `option` | System 1 Router Cascade / Model |
| `sys1_prompt` | `options:init` | `option` | System 1 Router Prompt |
| `sys1_temperature` | `options:init` | `option` | System 1 Temperature |
| `sys1_max_tokens` | `options:init` | `option` | System 1 Max Tokens |
| `sys1_timeout` | `options:init` | `option` | System 1 Timeout (seconds) |
| `dual_ai_exposed_only` | `options:init` | `option` | Assist-Exposed Entities Only (Security Filter) |
| `dual_ai_granularity` | `options:init` | `option` | Device Control Granularity |
| `dual_ai_max_choices` | `options:init` | `option` | Max Decision Choices (<= 255) |
| `dual_ai_fast_confirm` | `options:init` | `option` | Fast Local Confirmation (Skip Hermes Roundtrip) |

## 🔌 Services & Endpoints

**Home Assistant Services:** `hermes_agent.analyze_automation`, `hermes_agent.analyze_camera`, `hermes_agent.approve_run`, `hermes_agent.create_job`, `hermes_agent.create_session`, `hermes_agent.delete_job`, `hermes_agent.delete_session`, `hermes_agent.diagnose_logs`, `hermes_agent.execute_ai_task`, `hermes_agent.fork_session`, `hermes_agent.get_run_status`, `hermes_agent.list_jobs`, `hermes_agent.notify`, `hermes_agent.pause_job`, `hermes_agent.refresh_status`, `hermes_agent.resume_job`, `hermes_agent.run_job`, `hermes_agent.send_message`, `hermes_agent.start_run`, `hermes_agent.steer_run`, `hermes_agent.stop_run`, `hermes_agent.suggest_automations`, `hermes_agent.update_job`

## 🔌 Integrations & Protocols

| Integration | Protocol | Description |
| :--- | :--- | :--- |
| **Home Assistant Supervisor / Core** | `native` | Standardized `faserf-ha-templates` / `faserf-addon-sdk` lifecycle & repairs |

## 🛠️ Troubleshooting

- `cannot_connect`: Failed to connect to Hermes Agent gateway. Check URL and network.
- `invalid_auth`: Invalid API key or authentication token.
- `invalid_url`: Invalid URL format.
- `no_results`: No matching results found. Please adjust your search.
- `privacy_required`: Please confirm the data processing notice to continue.
- `timeout`: Connection timed out. Please try again.
- `unknown`: Unexpected error occurred.

<!-- readme:auto-end -->

<!-- readme:install-start -->
<!-- ha-marketplace:exclude-start -->
## 📦 Installation

### Home Assistant Marketplace (fka HACS) (Recommended)

1. Open **Home Assistant Marketplace** (or **HACS**) in Home Assistant.
2. Search for **ha-hermes-agent** (or add `https://github.com/FaserF/ha-hermes-agent` as a custom repository).
3. Download the integration and restart Home Assistant.
4. Add the integration via **Settings → Devices & Services → Add Integration** (`hermes_agent`).

> 💡 **Browse all FaserF Home Assistant integrations & add-ons:** [https://faserf.github.io/hassio-addons/store/](https://faserf.github.io/hassio-addons/store/)

<!-- ha-marketplace:exclude-end -->
<!-- readme:install-end -->

<!-- readme:ecosystem-start -->
## 🌐 FaserF Ecosystem

Part of the **FaserF Home Assistant Ecosystem** — discover more integrations and Supervisor apps in the **[Unified HA Store](https://faserf.github.io/hassio-addons/store/)**.

[Store Listing](https://faserf.github.io/hassio-addons/store/ha-hermes-agent/) · [Browse All HA Apps & Integrations](https://faserf.github.io/hassio-addons/store/) · [Optional: HA Sentinel Docs](https://faserf.github.io/ha-sentinel/)
<!-- readme:ecosystem-end -->

<!-- readme:support-start -->
## ❤️ Support This Project

> I maintain this project in my **free time** — bug hunting, new features, and testing on real hardware. Every donation helps keep open-source projects independent and 100% free.

<div align="center">

[![GitHub Sponsors](https://img.shields.io/badge/Sponsor%20on-GitHub-%23EA4AAA?style=for-the-badge&logo=github-sponsors&logoColor=white)](https://github.com/sponsors/FaserF)&nbsp;&nbsp;
[![PayPal](https://img.shields.io/badge/Donate%20via-PayPal-%2300457C?style=for-the-badge&logo=paypal&logoColor=white)](https://paypal.me/FaserF)

</div>

More sponsorship options: [https://github.com/sponsors/FaserF](https://github.com/sponsors/FaserF)
<!-- readme:support-end -->

<!-- readme:footer-start -->
## 🤝 Contributing

Contributions, issues, and feature requests are welcome via the [issues page](https://github.com/FaserF/ha-hermes-agent/issues).

## 📄 License

Distributed under the [MIT License](LICENSE).
<!-- readme:footer-end -->
