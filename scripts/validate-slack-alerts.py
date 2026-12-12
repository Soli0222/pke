#!/usr/bin/env python3
"""実 Secret を読まず、Alloy 構文、Alertmanager の route / inhibition / Slack 配信を検証する。"""

import copy
import datetime
import json
import subprocess
import tempfile
import time
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen

import yaml
from validate_alert_inhibition import validate_inhibition

ROOT = Path(__file__).resolve().parents[1]
ALLOY = "grafana/alloy:v1.19.2"
AMTOOL = "prom/alertmanager:v0.31.1"
PYTHON_IMAGE = "python:3.13-alpine"

MOCK_SERVER = r"""
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

records = []


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/health":
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"ok")
            return
        if self.path == "/records":
            body = json.dumps(records).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        self.send_response(404)
        self.end_headers()

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length).decode()
        records.append(
            {
                "path": self.path,
                "authorization": self.headers.get("Authorization"),
                "payload": json.loads(raw),
            }
        )
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"ok")

    def log_message(self, format, *args):
        return


ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
"""


def run(*args):
    return subprocess.check_output(args, cwd=ROOT, text=True).strip()


def http_json(url, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    headers = {"Content-Type": "application/json"} if data is not None else {}
    with urlopen(Request(url, data=data, headers=headers), timeout=5) as r:
        body = r.read()
        return json.loads(body) if body else None


def validate_slack_delivery(parsed, out):
    local = copy.deepcopy(parsed)
    local["route"]["group_wait"] = "1s"
    local["route"]["group_interval"] = "1s"
    local["route"]["repeat_interval"] = "1h"
    for receiver in local["receivers"]:
        if receiver["name"] == "hermes_alert_relay":
            receiver["webhook_configs"][0]["url"] = "http://mock-slack:8080/hermes"
            continue
        hook = receiver["slack_configs"][0]
        if receiver["name"].startswith("slack_meruto_"):
            hook["api_url"] = "http://mock-slack:8080/meruto"
        else:
            hook["api_url"] = "http://mock-slack:8080/natsume"
    (out / "delivery.yaml").write_text(yaml.safe_dump(local))
    (out / "mock_slack.py").write_text(MOCK_SERVER)

    network = out.name
    run("docker", "network", "create", network)
    mock_cid = None
    am_cid = None
    try:
        mock_cid = run(
            "docker",
            "run",
            "-d",
            "--network",
            network,
            "--network-alias",
            "mock-slack",
            "-p",
            "127.0.0.1::8080",
            "-v",
            f"{out}:/work:ro",
            PYTHON_IMAGE,
            "python3",
            "/work/mock_slack.py",
        )
        mock_port = run("docker", "port", mock_cid, "8080/tcp").rsplit(":", 1)[1]
        mock_base = f"http://127.0.0.1:{mock_port}"
        for _ in range(50):
            try:
                with urlopen(mock_base + "/health", timeout=2) as r:
                    if r.status == 200:
                        break
            except (URLError, ConnectionError):
                time.sleep(0.1)
        else:
            raise RuntimeError(run("docker", "logs", mock_cid))

        am_cid = run(
            "docker",
            "run",
            "-d",
            "--network",
            network,
            "-p",
            "127.0.0.1::9093",
            "-v",
            f"{out}:/work:ro",
            AMTOOL,
            "--config.file=/work/delivery.yaml",
            "--storage.path=/tmp/alertmanager",
            "--cluster.listen-address=",
        )
        am_port = run("docker", "port", am_cid, "9093/tcp").rsplit(":", 1)[1]
        am_base = f"http://127.0.0.1:{am_port}"
        for _ in range(50):
            try:
                http_json(am_base + "/api/v2/status")
                break
            except (URLError, ConnectionError):
                time.sleep(0.1)
        else:
            raise RuntimeError(run("docker", "logs", am_cid))

        cases = [
            {
                "name": "natsume-critical",
                "labels": {
                    "alertname": "ValidationNatsumeCritical",
                    "cluster": "natsume",
                    "namespace": "app",
                    "severity": "critical",
                },
                "annotations": {
                    "summary": "Natsume critical summary",
                    "description": "Natsume critical detail",
                    "dashboard_url": "https://grafana.pstr.space/d/pke-overview?var-cluster=natsume",
                    "panel_url": "https://grafana.pstr.space/d/pke-overview?var-cluster=natsume&viewPanel=9",
                    "runbook_url": "https://github.com/Soli0222/pke/blob/main/MONITORING.md",
                },
                "expected_path": "/natsume",
                "expected_color": "danger",
                "expected_cluster": "natsume",
                "expected_severity": "critical",
                "expected_grafana": "https://grafana.pstr.space/d/pke-overview?var-cluster=natsume&viewPanel=9",
            },
            {
                "name": "meruto-warning",
                "labels": {
                    "alertname": "ValidationMerutoWarning",
                    "cluster": "meruto",
                    "namespace": "mimir",
                    "severity": "warning",
                },
                "annotations": {
                    "summary": "Meruto warning summary",
                    "description": "Meruto warning detail",
                    "dashboard_url": "https://grafana.pstr.space/d/pke-overview?var-cluster=meruto",
                    "runbook_url": "https://github.com/Soli0222/pke/blob/main/MONITORING.md",
                },
                "expected_path": "/meruto",
                "expected_color": "warning",
                "expected_cluster": "meruto",
                "expected_severity": "warning",
                "expected_grafana": "https://grafana.pstr.space/d/pke-overview?var-cluster=meruto",
            },
            {
                "name": "fallback-default",
                "labels": {
                    "alertname": "ValidationFallbackInfo",
                    "namespace": "default",
                },
                "annotations": {
                    "summary": "Fallback info summary",
                },
                "expected_path": "/natsume",
                "expected_color": "#439FE0",
                "expected_cluster": "pke",
                "expected_severity": "none",
                "expected_grafana": None,
            },
        ]

        now = datetime.datetime.now(datetime.timezone.utc)
        firing_alerts = [
            {
                "labels": c["labels"],
                "annotations": c["annotations"],
                "startsAt": (now - datetime.timedelta(minutes=1)).isoformat(),
                "endsAt": (now + datetime.timedelta(hours=1)).isoformat(),
            }
            for c in cases
        ]
        http_json(am_base + "/api/v2/alerts", firing_alerts)

        for _ in range(100):
            records = http_json(mock_base + "/records")
            slack_records = [r for r in records if r["path"] in ("/natsume", "/meruto")]
            hermes_records = [r for r in records if r["path"] == "/hermes"]
            if len(slack_records) >= len(cases) and len(hermes_records) >= len(cases):
                break
            time.sleep(0.2)
        else:
            raise AssertionError(
                f"Expected {len(cases)} firing slack+hermes notifications, got {records}"
            )

        resolved_alerts = [
            {
                "labels": c["labels"],
                "annotations": c["annotations"],
                "startsAt": (now - datetime.timedelta(minutes=2)).isoformat(),
                "endsAt": (now - datetime.timedelta(seconds=5)).isoformat(),
            }
            for c in cases
        ]
        http_json(am_base + "/api/v2/alerts", resolved_alerts)

        for _ in range(100):
            records = http_json(mock_base + "/records")
            slack_records = [r for r in records if r["path"] in ("/natsume", "/meruto")]
            hermes_records = [r for r in records if r["path"] == "/hermes"]
            if (
                len(slack_records) >= len(cases) * 2
                and len(hermes_records) >= len(cases) * 2
            ):
                break
            time.sleep(0.2)
        else:
            raise AssertionError(
                f"Expected {len(cases) * 2} firing+resolved notifications, got slack={len(slack_records)} hermes={len(hermes_records)}"
            )

        by_key = {}
        for rec in slack_records:
            attachment = rec["payload"]["attachments"][0]
            by_key[(rec["path"], attachment["title"])] = attachment

        hermes_by_key = {}
        for rec in hermes_records:
            assert rec["authorization"] == "Bearer hermesrelayplaceholder000000", rec
            payload = rec["payload"]
            hermes_by_key[(payload["commonLabels"]["alertname"], payload["status"])] = payload

        for c in cases:
            alertname = c["labels"]["alertname"]
            for state in ("firing", "resolved"):
                assert (alertname, state) in hermes_by_key, (
                    (alertname, state),
                    list(hermes_by_key.keys()),
                )

        for c in cases:
            alertname = c["labels"]["alertname"]
            for state, expected_color in [
                ("firing", c["expected_color"]),
                ("resolved", "good"),
            ]:
                title = f"{state.capitalize()}: {c['expected_cluster']} / {alertname}"
                key = (c["expected_path"], title)
                assert key in by_key, (key, list(by_key.keys()))
                attachment = by_key[key]
                assert attachment["color"] == expected_color, (key, attachment)
                text = attachment["text"]
                assert f"Status: {state}" in text, text
                assert f"Severity: {c['expected_severity']}" in text, text
                assert f"Cluster: {c['expected_cluster']}" in text, text
                assert f"Namespace: {c['labels']['namespace']}" in text, text
                assert f"*Summary:* {c['annotations']['summary']}" in text, text
                if "description" in c["annotations"]:
                    assert f"*Description:* {c['annotations']['description']}" in text, text
                if c["expected_grafana"]:
                    assert f"*Grafana:* {c['expected_grafana']}" in text, text
                if "runbook_url" in c["annotations"]:
                    assert f"*Runbook:* {c['annotations']['runbook_url']}" in text, text
                for mention in ("<@", "<!channel>", "<!here>", "@channel", "@here"):
                    assert mention not in text, (mention, text)
    finally:
        if am_cid:
            run("docker", "rm", "-f", am_cid)
        if mock_cid:
            run("docker", "rm", "-f", mock_cid)
        run("docker", "network", "rm", network)


def main():
    with tempfile.TemporaryDirectory(prefix="pke-slack-validation-") as temp:
        out = Path(temp)
        out.chmod(0o755)  # amtool の非 root ユーザーにもダミー設定を公開する。

        op = yaml.safe_load(
            (ROOT / "flux/clusters/meruto/apps/alloy/onepassworditem.yaml").read_text()
        )
        assert op["kind"] == "OnePasswordItem"
        assert op["metadata"]["name"] == "alertmanager-slack-webhook"
        assert op["metadata"]["namespace"] == "alloy"
        assert op["spec"]["itemPath"] == "vaults/Kubernetes/items/alertmanager-slack-webhook"

        op_hermes = yaml.safe_load(
            (
                ROOT
                / "flux/clusters/meruto/apps/alloy/onepassworditem-hermes-relay.yaml"
            ).read_text()
        )
        assert op_hermes["kind"] == "OnePasswordItem"
        assert op_hermes["metadata"]["name"] == "alertmanager-hermes-relay"
        assert op_hermes["metadata"]["namespace"] == "alloy"
        assert (
            op_hermes["spec"]["itemPath"]
            == "vaults/Kubernetes/items/alertmanager-hermes-relay"
        )

        source = yaml.safe_load(
            (ROOT / "flux/clusters/meruto/apps/alloy/alloy-config.yaml").read_text()
        )["data"]["config.alloy"]
        assert "ntfy" not in source.lower()
        (out / "config.alloy").write_text(source)

        alertmanager = source.split("global_config = `", 1)[1].split(
            "`\n  alertmanagerconfig_selector", 1
        )[0]
        alertmanager = alertmanager.replace(
            '` + remote.kubernetes.secret.slack_webhook.data["natsume-url"] + `',
            "https://hooks.slack.com/services/T00000000/B00000000/natsumeplaceholder0000000",
        )
        alertmanager = alertmanager.replace(
            '` + remote.kubernetes.secret.slack_webhook.data["meruto-url"] + `',
            "https://hooks.slack.com/services/T00000000/B00000000/merutoplaceholder00000000",
        )
        alertmanager = alertmanager.replace(
            '` + remote.kubernetes.secret.hermes_relay.data["token"] + `',
            "hermesrelayplaceholder000000",
        )
        assert "`" not in alertmanager
        parsed = yaml.safe_load(alertmanager)
        assert set(parsed["route"]["group_by"]) == {
            "alertname",
            "severity",
            "cluster",
            "namespace",
        }
        assert len(parsed["receivers"]) == 7
        for receiver in parsed["receivers"]:
            if receiver["name"] == "hermes_alert_relay":
                assert "webhook_configs" in receiver and "slack_configs" not in receiver
                wcfg = receiver["webhook_configs"][0]
                assert wcfg["send_resolved"] is True
                assert (
                    wcfg["url"]
                    == "http://hermes-alert-relay.agent-vm.svc.cluster.local:8645/webhook"
                )
                assert wcfg["http_config"]["authorization"]["type"] == "Bearer"
                assert (
                    wcfg["http_config"]["authorization"]["credentials"]
                    == "hermesrelayplaceholder000000"
                )
                continue
            assert "slack_configs" in receiver and "webhook_configs" not in receiver
            cfg = receiver["slack_configs"][0]
            assert cfg["send_resolved"] is True
            if receiver["name"].startswith("slack_meruto_"):
                assert "merutoplaceholder" in cfg["api_url"]
            else:
                assert "natsumeplaceholder" in cfg["api_url"]

        (out / "alertmanager.yaml").write_text(alertmanager)
        mount = ["--network", "none", "-v", f"{out}:/work:ro"]
        run(
            "docker",
            "run",
            "--rm",
            *mount,
            ALLOY,
            "validate",
            "--stability.level=experimental",
            "/work/config.alloy",
        )

        def amtool(*args):
            return run(
                "docker",
                "run",
                "--rm",
                *mount,
                "--entrypoint",
                "/bin/amtool",
                AMTOOL,
                *args,
            )

        print(amtool("check-config", "/work/alertmanager.yaml"))
        for cluster, receiver in [
            ("natsume", "natsume"),
            ("meruto", "meruto"),
            ("pke", "natsume"),
            ("unknown", "natsume"),
            ("", "natsume"),
            (None, "natsume"),
        ]:
            for severity in ("critical", "warning", "info", "", None):
                labels = ["alertname=Validation", "namespace=app"]
                if severity is not None:
                    labels.append("severity=" + severity)
                if cluster is not None:
                    labels.append("cluster=" + cluster)
                suffix = severity if severity in ("critical", "warning") else "default"
                amtool(
                    "config",
                    "routes",
                    "test",
                    "--config.file=/work/alertmanager.yaml",
                    "--verify.receivers=hermes_alert_relay,slack_" + receiver + "_" + suffix,
                    *labels,
                )

        def repeat_contract(route, inherited="12h"):
            repeat = route.get("repeat_interval", inherited)
            if route["receiver"].endswith("critical") or route["receiver"] == "hermes_alert_relay":
                assert repeat == "1h"
            else:
                assert repeat == "12h"
            for child in route.get("routes", []):
                repeat_contract(child, repeat)

        repeat_contract(parsed["route"])

        # EndpointDown -> HTTPStatusCodeError inhibition is valid only for the known http_2xx job.
        probes_hr = yaml.safe_load(
            (
                ROOT
                / "flux/clusters/meruto/apps/blackbox-exporter-probes/helmrelease-blackbox-exporter-probes.yaml"
            ).read_text()
        )
        (out / "probes.yaml").write_text(yaml.safe_dump(probes_hr["spec"]["values"]))
        probes = list(
            yaml.safe_load_all(
                run(
                    "helm",
                    "template",
                    "blackbox-exporter-probes",
                    "charts/blackbox-exporter-probes",
                    "-f",
                    str(out / "probes.yaml"),
                )
            )
        )
        assert all(
            d["spec"]["module"] == "http_2xx"
            for d in probes
            if d and d["kind"] == "Probe" and d["spec"]["jobName"] == "http-get"
        )
        assert any(
            d and d["kind"] == "Probe" and d["spec"]["jobName"] == "http-get"
            for d in probes
        )
        exporter_hr = yaml.safe_load(
            (
                ROOT
                / "flux/clusters/meruto/apps/prometheus-blackbox-exporter/helmrelease-prometheus-blackbox-exporter.yaml"
            ).read_text()
        )
        http_module = exporter_hr["spec"]["values"]["config"]["modules"]["http_2xx"]
        assert http_module["prober"] == "http"
        assert all(
            200 <= code < 300
            for code in http_module["http"].get("valid_status_codes", [])
        )

        validate_inhibition(parsed, out, AMTOOL)
        validate_slack_delivery(parsed, out)

        for cluster in ("natsume", "meruto"):
            run("kubectl", "kustomize", "flux/clusters/" + cluster)
        print(
            "render / Alloy syntax / 30 routing cases / inhibition / local Slack delivery (firing+resolved) / both kustomizations: OK"
        )


if __name__ == "__main__":
    main()
