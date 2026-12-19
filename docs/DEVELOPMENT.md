# Development environment

This repository follows the [integration_blueprint](https://github.com/ludeeus/integration_blueprint) devcontainer layout ([issue #136](https://github.com/TCzerny/ha-modbus-manager/issues/136)).

## Quick start

1. Open the repo in VS Code and choose **Reopen in Container**.
2. Wait for `scripts/setup` (pip installs `homeassistant` and dev tools from `requirements_dev.txt`).
3. Start Home Assistant when you want to test: `scripts/develop` (port **8123**).
4. Stop HA with **Ctrl+C** and run `scripts/develop` again after code changes (no full container rebuild).
5. Run tests: `scripts/pytest.sh` (uses the same pip-installed Core as the devcontainer).
6. Check device pages: `python3 scripts/readme_from_template.py`. A generated region that drifted from the template fails the check. Refresh marked pages with `--write`.

`config/` is created locally on first `scripts/develop` and stays gitignored.

## How the integration is loaded

Home Assistant is **not** started with the devcontainer. `scripts/develop` puts the repository root on `PYTHONPATH`, so Core imports `custom_components` from this tree. `config/` can still hold other custom integrations. An empty `config/custom_components/modbus_manager` directory (no `manifest.json`) is the first folder of that name and can hide the brand icon. Remove it with `rmdir` when it is empty.

## Pinning Home Assistant

The dev Core version is pinned in `requirements_dev.txt` (`homeassistant==…`). Home Assistant 2026.9 and newer need Python 3.14.2 or newer, so the devcontainer installs the current Python 3.14. Rebuild the devcontainer or run `pip install -r requirements_dev.txt` after changing that pin. HACS `homeassistant` in `hacs.json` is the **minimum** for users; dev may track a newer release for `modbus-connection` and tests.

## Migrating from the old docker-compose setup

The previous layout used `docker-compose.yml` with `homeassistant-dev`. Remove the old stack (`docker compose down`), then use the devcontainer workflow above. Pytest is `scripts/pytest.sh`, not `docker exec homeassistant-dev …`.
