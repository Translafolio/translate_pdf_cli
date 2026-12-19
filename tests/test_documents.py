# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
import os
from pathlib import Path

import pytest

from translate_pdf_cli.documents.model.document import Document
from translate_pdf_cli.documents.utils.document_check import check_document
from translate_pdf_cli.documents.utils.document_plan import plan_documents
from translate_pdf_cli.documents.utils.pdf_output import check_output, write_result
from translate_pdf_cli.shared.errors.model.cli_error import CliError
from translate_pdf_cli.shared.errors.model.exit_code import ExitCode

from .conftest import batch_arguments, translate_arguments


def _rejected(path: Path, message: str) -> None:
    document = Document(path, path.with_name("new.pdf"), None)
    with pytest.raises(CliError, match=message) as raised:
        check_document(document, force=False)
    assert raised.value.exit_code is ExitCode.INPUT_REJECTED


def test_check_document(source_pdf: Path, tmp_path: Path) -> None:
    check_document(Document(source_pdf, tmp_path / "new.pdf", None), force=False)


def test_check_document_rejects(tmp_path: Path) -> None:
    _rejected(tmp_path / "in.txt", "must have a .pdf extension")
    _rejected(tmp_path / "missing.pdf", "does not exist")
    not_pdf = tmp_path / "fake.pdf"
    not_pdf.write_bytes(b"hello")
    _rejected(not_pdf, "invalid PDF signature")


def test_check_document_rejects_special_files(tmp_path: Path) -> None:
    (tmp_path / "folder.pdf").mkdir()
    _rejected(tmp_path / "folder.pdf", "must be a regular file")


def test_check_document_rejects_unreadable_files(tmp_path: Path) -> None:
    # Longer than file systems allow, so even looking at the file fails.
    _rejected(tmp_path / f"{'a' * 300}.pdf", "^Input cannot be read$")


def test_plan_uses_the_given_output() -> None:
    assert plan_documents(translate_arguments("--artifacts=runs")) == (
        Document(Path("in.pdf"), Path("out.pdf"), Path("runs")),
    )


def test_plan_names_outputs_after_inputs() -> None:
    assert plan_documents(batch_arguments("a/one.pdf", "two.PDF")) == (
        Document(Path("a/one.pdf"), Path("a/one.en.pdf"), None),
        Document(Path("two.PDF"), Path("two.en.pdf"), None),
    )


def test_plan_separates_the_artifacts_of_several_files() -> None:
    arguments = batch_arguments(
        "a/one.pdf", "two.pdf", "--output-dir=out", "--artifacts=runs"
    )
    assert plan_documents(arguments) == (
        Document(Path("a/one.pdf"), Path("out/one.en.pdf"), Path("runs/one")),
        Document(Path("two.pdf"), Path("out/two.en.pdf"), Path("runs/two")),
    )


@pytest.mark.parametrize(
    ("argv", "output"),
    [
        (("a/in.pdf", "b/in.pdf", "--output-dir=out"), "out/in.en.pdf"),
        (("in.pdf", "in.pdf"), "in.en.pdf"),
        # The same directory, spelled in two ways.
        (("in.pdf", "../{cwd}/in.pdf"), "in.en.pdf"),
    ],
)
def test_plan_rejects_a_shared_output(argv: tuple[str, ...], output: str) -> None:
    inputs = [value.format(cwd=Path.cwd().name) for value in argv]
    with pytest.raises(CliError) as raised:
        plan_documents(batch_arguments(*inputs))
    assert str(raised.value) == f"Several files would be written to {output}"
    assert raised.value.exit_code is ExitCode.USAGE


@pytest.mark.parametrize("extra", [(), ("--force",)])
def test_plan_rejects_an_output_that_is_another_input(extra: tuple[str, ...]) -> None:
    with pytest.raises(CliError) as raised:
        plan_documents(batch_arguments("ch.en.pdf", "ch.pdf", *extra))
    assert str(raised.value) == "ch.en.pdf is an input and also the output of ch.pdf"
    assert raised.value.exit_code is ExitCode.USAGE


def test_plan_rejects_shared_artifacts() -> None:
    with pytest.raises(CliError) as raised:
        plan_documents(batch_arguments("a/ch.pdf", "b/ch.pdf", "--artifacts=runs"))
    assert str(raised.value) == "Several files would keep their artifacts in runs/ch"
    assert raised.value.exit_code is ExitCode.USAGE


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
