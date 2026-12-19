# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
import json

import pytest

from translate_pdf_cli.shared.errors.model.exit_code import ExitCode
from translate_pdf_cli.shared.report.model.report import Report
from translate_pdf_cli.shared.report.utils.report_writer import write_report

PARTIAL = Report(
    {"title": "ワンピース"},
    lines=("one.pdf done", "two.pdf done"),
    errors=("three.pdf: Input does not exist",),
    exit_code=ExitCode.INPUT_REJECTED,
)


def test_text_separates_results_from_errors(
    capsys: pytest.CaptureFixture[str],
) -> None:
    write_report(PARTIAL, as_json=False)
    captured = capsys.readouterr()
    assert captured.out == "one.pdf done\ntwo.pdf done\n"
    assert captured.err == "error: three.pdf: Input does not exist\n"


@pytest.mark.parametrize(
    ("report", "status"),
    [(PARTIAL, "failed"), (Report({"title": "ワンピース"}), "completed")],
)
def test_json_is_one_line(
    capsys: pytest.CaptureFixture[str], report: Report, status: str
) -> None:
    write_report(report, as_json=True)
    captured = capsys.readouterr()
    assert captured.out.count("\n") == 1
    assert json.loads(captured.out) == {"status": status, "title": "ワンピース"}
    assert captured.err == ""


def test_text_cannot_control_the_terminal(
    capsys: pytest.CaptureFixture[str],
) -> None:
    name = "\x1b]0;title\x07a.pdf"
    write_report(Report({}, (name,), (f"{name}: failed\r",)), as_json=False)
    captured = capsys.readouterr()
    assert captured.out == "\ufffd]0;title\ufffda.pdf\n"
    assert captured.err == "error: \ufffd]0;title\ufffda.pdf: failed\ufffd\n"
