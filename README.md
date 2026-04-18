# tuya-exporter

Minimal Prometheus exporter for Tuya smart plugs. Talks to devices over the
local LAN via [`tinytuya`](https://github.com/jasonacox/tinytuya) (no cloud
roundtrip), so each scrape is a direct TCP request to the outlet.

## Metrics

All metrics carry `device` and `id` labels.

| Metric | Description |
| --- | --- |
| `tuya_switch_state` | Relay state (1 = on, 0 = off) |
| `tuya_power_watts` | Instantaneous active power draw |
| `tuya_current_amperes` | Instantaneous load current |
| `tuya_voltage_volts` | Mains voltage at the outlet |
| `tuya_energy_kwh_total` | Cumulative energy consumed (kWh) |
| `tuya_scrape_success` | 1 if the outlet was reached on this scrape, else 0 |

`tuya_energy_kwh_total` is a cumulative counter — use `rate()` / `increase()`
in PromQL.

## Configuration

Configuration lives in a YAML file, by default `/etc/tuya-exporter/config.yaml`.
Override the path with the `CONFIG_PATH` env var.

```yaml
port: 9000

devices:
  - name: my-outlet
    id: REPLACE_WITH_DEVICE_ID
    ip: 192.168.x.x
    key: REPLACE_WITH_LOCAL_KEY
    version: 3.5
```

See [`config.example.yaml`](./config.example.yaml). To get `id` / `key` for your
plugs, follow the [tinytuya setup wizard](https://github.com/jasonacox/tinytuya#setup-wizard).

## Running

### Docker

```sh
docker run -d --name tuya-exporter -p 9000:9000 \
  -v /path/to/config.yaml:/etc/tuya-exporter/config.yaml:ro \
  ghcr.io/txssu/tuya_exporter:latest
```

Multi-arch images (`linux/amd64`, `linux/arm64`) are built by GitHub Actions
on every push to `main` and on tags `v*`.

### Local

```sh
uv sync
CONFIG_PATH=./config.yaml uv run python main.py
```

## Prometheus scrape

```yaml
scrape_configs:
  - job_name: tuya
    static_configs:
      - targets: ["tuya-exporter:9000"]
    scrape_interval: 15s
    scrape_timeout: 10s
```

Each scrape polls every device sequentially with a 5-second socket timeout, so
keep `scrape_timeout` greater than `5s × number_of_devices`.

## License

[AGPL-3.0-or-later](./LICENSE).
