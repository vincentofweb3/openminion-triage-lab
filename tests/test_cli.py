from __future__ import annotations

import json
from pathlib import Path

from openminion_triage.cli import main


def test_list_issues_prints_the_corpus(capsys) -> None:
    assert main(["list-issues"]) == 0
    output = capsys.readouterr().out
    assert "ISS-101" in output
    assert "ISS-105" in output


def test_run_writes_a_receipt_and_prints_the_decision(
    tmp_path: Path, config_path: Path, capsys
) -> None:
    code = main(
        [
            "run",
            "--issue",
            "ISS-101",
            "--config",
            str(config_path),
            "--reports",
            str(tmp_path),
            "--plain",
        ]
    )
    output = capsys.readouterr().out
    assert code == 0
    assert "receipt" in output
    receipts = sorted((tmp_path / "runs").glob("*.json"))
    assert len(receipts) == 1
    payload = json.loads(receipts[0].read_text(encoding="utf-8"))
    assert payload["issue"]["id"] == "ISS-101"
    assert payload["mode"] == "offline"
    assert payload["sdk"]["run_state"] == "completed"


def test_run_without_a_receipt_writes_nothing(tmp_path: Path, config_path: Path) -> None:
    code = main(
        [
            "run",
            "--issue",
            "ISS-101",
            "--config",
            str(config_path),
            "--reports",
            str(tmp_path),
            "--plain",
            "--no-receipt",
        ]
    )
    assert code == 0
    assert not (tmp_path / "runs").exists()


def test_probe_writes_the_diagnostics_report(tmp_path: Path, config_path: Path) -> None:
    target = tmp_path / "diagnostics.json"
    code = main(["probe", "--config", str(config_path), "--out", str(target)])
    assert code == 0
    payload = json.loads(target.read_text(encoding="utf-8"))
    assert payload["summary"]["probes"] >= 10
    assert payload["provider"] == "echo"
    names = {probe["name"] for probe in payload["probes"]}
    assert "provider_error_path" in names
    assert "turn_timeout_path" in names


def test_the_receipt_command_renders_markdown(tmp_path: Path, config_path: Path, capsys) -> None:
    receipt = tmp_path / "receipt.json"
    main(
        [
            "run",
            "--issue",
            "ISS-101",
            "--config",
            str(config_path),
            "--receipt-out",
            str(receipt),
            "--plain",
        ]
    )
    capsys.readouterr()
    assert main(["receipt", "--in", str(receipt)]) == 0
    output = capsys.readouterr().out
    assert "# Triage receipt ISS-101" in output
