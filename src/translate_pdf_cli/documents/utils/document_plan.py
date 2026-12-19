# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
"""Where the results of each input file go."""

from pathlib import Path

from ...arguments.model.arguments import Arguments
from ...shared.errors.model.cli_error import CliError
from ...shared.errors.model.exit_code import ExitCode
from ...shared.language.utils.language_codes import short_code
from ..model.document import Document


def plan_documents(arguments: Arguments) -> tuple[Document, ...]:
    """Return the documents to translate, none of which touches another's files."""
    documents = tuple(_document(path, arguments) for path in arguments.inputs)
    inputs = {document.input.resolve(): document for document in documents}
    outputs: dict[Path, Path] = {}
    artifacts: set[Path] = set()
    for document in documents:
        output = document.output.resolve()
        if output in outputs:
            raise CliError(
                ExitCode.USAGE, f"Several files would be written to {outputs[output]}"
            )
        outputs[output] = document.output
        if inputs.get(output, document) != document:
            # With --force it could be replaced before it is translated.
            raise CliError(
                ExitCode.USAGE,
                f"{document.output} is an input and also the output of "
                f"{document.input}",
            )
        if document.artifacts is not None:
            directory = document.artifacts.resolve()
            if directory in artifacts:
                raise CliError(
                    ExitCode.USAGE,
                    f"Several files would keep their artifacts in {document.artifacts}",
                )
            artifacts.add(directory)
    return documents


def _document(path: Path, arguments: Arguments) -> Document:
    output = arguments.output
    if output is None:
        directory = arguments.output_dir or path.parent
        output = directory / f"{path.stem}.{short_code(arguments.target)}.pdf"
    artifacts = arguments.artifacts
    if artifacts is not None and len(arguments.inputs) > 1:
        artifacts /= path.stem
    return Document(path, output, artifacts)
