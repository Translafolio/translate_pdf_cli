# Copyright (c) 2026 Jhonatan Nunez. All rights reserved.
import os
import stat
from pathlib import Path

import pytest

from translate_pdf_cli.documents.utils import pdf_input
from translate_pdf_cli.documents.utils.pdf_input import read_pdf
from translate_pdf_cli.documents.utils.pdf_output import check_output, write_result
from translate_pdf_cli.shared.errors.model.cli_error import CliError
from translate_pdf_cli.shared.errors.model.exit_code import ExitCode

from .conftest import PDF_CONTENT


def _rejected(path: Path, message: str) -> None:
    with pytest.raises(CliError, match=message) as raised:
        read_pdf(path)
    assert raised.value.exit_code is ExitCode.INPUT_REJECTED


def test_read_pdf(source_pdf: Path) -> None:
    assert read_pdf(source_pdf) == PDF_CONTENT


def test_read_pdf_rejects(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _rejected(tmp_path / "in.txt", "must end with .pdf")
    _rejected(tmp_path / "missing.pdf", "cannot be read")
    not_pdf = tmp_path / "fake.pdf"
    not_pdf.write_bytes(b"hello")
    _rejected(not_pdf, "not a PDF")
    monkeypatch.setattr(pdf_input, "MAX_PDF_SIZE_BYTES", 4)
    _rejected(not_pdf, "exceeds")


def test_read_pdf_rejects_special_files(
    source_pdf: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    real_fstat = os.fstat

    def directory_stat(descriptor: int) -> os.stat_result:
        fields = list(real_fstat(descriptor))
        fields[0] = stat.S_IFDIR
        return os.stat_result(fields)

    monkeypatch.setattr(os, "fstat", directory_stat)
    _rejected(source_pdf, "not a regular file")


def _output_error(output: Path, input_path: Path, message: str, force: bool) -> None:
    with pytest.raises(CliError, match=message) as raised:
        check_output(input_path, output, force=force)
    assert raised.value.exit_code is ExitCode.OUTPUT_ERROR


def test_check_output(tmp_path: Path, source_pdf: Path) -> None:
    check_output(source_pdf, tmp_path / "new.pdf", force=False)
    _output_error(tmp_path / "out.txt", source_pdf, "must end with .pdf", False)
    _output_error(tmp_path / "no" / "out.pdf", source_pdf, "directory does not", False)
    (tmp_path / "dir.pdf").mkdir()
    _output_error(tmp_path / "dir.pdf", source_pdf, "is a directory", False)
    existing = tmp_path / "existing.pdf"
    existing.write_bytes(b"x")
    _output_error(existing, source_pdf, "pass --force", False)
    check_output(source_pdf, existing, force=True)
    check_output(tmp_path / "gone.pdf", existing, force=True)
    _output_error(source_pdf, source_pdf, "differ from input", True)


def test_write_result_creates_file(tmp_path: Path) -> None:
    target = tmp_path / "out.pdf"
    write_result(target, b"data", force=False)
    assert target.read_bytes() == b"data"
    with pytest.raises(CliError, match="cannot be written"):
        write_result(target, b"other", force=False)


def test_write_result_replaces_with_force(tmp_path: Path) -> None:
    target = tmp_path / "out.pdf"
    target.write_bytes(b"old")
    write_result(target, b"new", force=True)
    assert target.read_bytes() == b"new"
    assert list(tmp_path.iterdir()) == [target]


def test_write_result_cleans_up_on_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail(source: object, destination: object) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(os, "replace", fail)
    with pytest.raises(CliError, match="cannot be written") as raised:
        write_result(tmp_path / "out.pdf", b"new", force=True)
    assert raised.value.exit_code is ExitCode.OUTPUT_ERROR
    assert list(tmp_path.iterdir()) == []
