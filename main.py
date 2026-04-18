import logging
import os
import time
from pathlib import Path

import tinytuya
import yaml
from prometheus_client import CollectorRegistry, start_http_server
from prometheus_client.core import GaugeMetricFamily

log = logging.getLogger("tuya_exporter")

# DP id -> (metric_name_suffix, scale_divisor, help text)
NUMERIC_DPS = {
    "17": ("energy_kwh_total", 1000.0, "Cumulative energy consumed by the outlet, kWh"),
    "18": ("current_amperes", 1000.0, "Instantaneous load current, amperes"),
    "19": ("power_watts", 10.0, "Instantaneous active power draw, watts"),
    "20": ("voltage_volts", 10.0, "Mains voltage measured at the outlet, volts"),
}
SWITCH_DP = "1"
SWITCH_HELP = "Relay state of the outlet (1 = on, 0 = off)"
SCRAPE_HELP = "1 if the outlet was reached and returned data on this scrape, else 0"


class TuyaCollector:
    def __init__(self, devices):
        self.devices = devices

    def _read(self, dev):
        d = tinytuya.OutletDevice(
            dev_id=dev["id"],
            address=dev["ip"],
            local_key=dev["key"],
            version=float(dev.get("version", 3.5)),
        )
        d.set_socketTimeout(5)
        return d.status()

    def collect(self):
        labels = ["device", "id"]
        switch = GaugeMetricFamily("tuya_switch_state", SWITCH_HELP, labels=labels)
        scrape_ok = GaugeMetricFamily("tuya_scrape_success", SCRAPE_HELP, labels=labels)
        metrics = {
            suffix: GaugeMetricFamily(f"tuya_{suffix}", help_text, labels=labels)
            for _, (suffix, _, help_text) in NUMERIC_DPS.items()
        }

        for dev in self.devices:
            lv = [dev["name"], dev["id"]]
            try:
                status = self._read(dev)
                dps = status.get("dps") or {}
                if not dps:
                    raise RuntimeError(f"empty dps: {status!r}")
            except Exception as e:
                log.warning("scrape failed for %s: %s", dev["name"], e)
                scrape_ok.add_metric(lv, 0)
                continue

            scrape_ok.add_metric(lv, 1)
            if SWITCH_DP in dps:
                switch.add_metric(lv, 1.0 if dps[SWITCH_DP] else 0.0)
            for dp_id, (suffix, divisor, _) in NUMERIC_DPS.items():
                if dp_id in dps and isinstance(dps[dp_id], (int, float)):
                    metrics[suffix].add_metric(lv, dps[dp_id] / divisor)

        yield switch
        yield scrape_ok
        for m in metrics.values():
            yield m


def main():
    logging.basicConfig(level=os.environ.get("LOG_LEVEL", "INFO"))
    config_path = Path(os.environ.get("CONFIG_PATH", "/etc/tuya-exporter/config.yaml"))
    if not config_path.exists():
        raise SystemExit(f"config not found: {config_path}")
    config = yaml.safe_load(config_path.read_text()) or {}

    devices = config.get("devices") or []
    if not devices:
        raise SystemExit("config.devices is empty")
    port = int(config.get("port", os.environ.get("PORT", 9000)))

    registry = CollectorRegistry()
    registry.register(TuyaCollector(devices))
    start_http_server(port, registry=registry)
    log.info("listening on :%d, devices=%d", port, len(devices))
    while True:
        time.sleep(3600)


if __name__ == "__main__":
    main()
