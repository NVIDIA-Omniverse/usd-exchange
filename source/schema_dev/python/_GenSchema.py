# SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

__all__ = [
    "genSchema",
]

import argparse
import contextlib
import json
import os
import re
import runpy
import subprocess
import sys
import types
from typing import Optional, Sequence, Union
from unittest import mock

from . import _Binaryless

_PROGRAM = "usdexGenSchema"

_JINJA2_REQUIRED = (
    f"{_PROGRAM} requires Jinja2 to generate schemas. When using the usd-exchange wheel, install it with "
    "`pip install usd-exchange[schema-dev]`, or provide your own Jinja2 runtime."
)

# usdGenSchema warns that the files a codeful schema needs to build are missing, even for codeless schemas
_CODEFUL_FILE_WARNING = re.compile(r"WARNING: File \S+ is missing\. Run usdInitSchema to set up build necessities")

# The plugInfo.json placeholders that a codeful schema's build replaces. A codeless schema has no library, and its resources sit beside its plugInfo.json
_LIBRARY_PATH_PLACEHOLDER = "@PLUG_INFO_LIBRARY_PATH@"
_CODELESS_PATHS = {"ResourcePath": "@PLUG_INFO_RESOURCE_PATH@", "Root": "@PLUG_INFO_ROOT@"}

# usdGenSchema requires that the schema registry has no prim definitions, which would compose the properties of the API schemas the schema
# classes include. OpenUSD reads it once, so it must be set before OpenUSD is imported
_DISABLE_PRIM_DEFINITIONS = "USD_DISABLE_PRIM_DEFINITIONS_FOR_USDGENSCHEMA"

_MAIN = "import sys; from usdex.schema_dev._GenSchema import main; sys.exit(main())"


def _openUtf8(file, mode="r", buffering=-1, encoding=None, *args, **kwargs):
    """``open``, reading & writing text files in UTF-8 by default, as schema files are, rather than in the encoding of the locale

    usdGenSchema opens the files it reads & generates without an encoding, so on e.g. Windows it cannot write the docs of every schema.
    """
    if encoding is None and "b" not in mode:
        encoding = "utf-8"
    return open(file, mode, buffering, encoding, *args, **kwargs)


def _version() -> str:
    from pxr import Usd

    usdVersion = ".".join(str(part) for part in Usd.GetVersion())
    return f"{_PROGRAM} runs usdGenSchema from OpenUSD {usdVersion}."


_BINARYLESS_HELP = (
    f"For a codeless schema whose GLOBAL customData also sets {_Binaryless.KEY} = true, it generates a binaryless schema: "
    "a Python package & C++ headers that match a codeful schema's API, without compiled code."
)


def _hasJinja2() -> bool:
    with contextlib.suppress(ImportError):
        import jinja2  # noqa: F401

        return True
    return False


def _jinja2Placeholders() -> dict:
    # usdGenSchema imports Jinja2 before it parses its arguments, but only uses it afterwards, so --help can run without it
    exceptions = types.ModuleType("jinja2.exceptions")
    exceptions.TemplateNotFound = type("TemplateNotFound", (Exception,), {})
    exceptions.TemplateSyntaxError = type("TemplateSyntaxError", (Exception,), {})
    jinja2 = types.ModuleType("jinja2")
    jinja2.Environment = jinja2.FileSystemLoader = None
    jinja2.exceptions = exceptions
    return {"jinja2": jinja2, "jinja2.exceptions": exceptions}


def _readPlugInfo(path: str) -> dict:
    # usdGenSchema writes comments into plugInfo.json, which it strips before parsing
    with open(path, encoding="utf-8") as f:
        return json.loads("".join(line for line in f if not line.strip().startswith("#")))


def _writePlugInfo(path: str, info: dict):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(info, f, indent=4)


class _Codeless:
    """The conveniences usdexGenSchema adds for codeless schemas"""

    def __init__(self):
        self.active = False
        self.unfilledPlugInfo = None
        self.binaryless: Optional[argparse.Namespace] = None

    def prepare(self, options: argparse.Namespace):
        """Fill the plugInfo.json placeholders before usdGenSchema updates it, so that usdGenSchema writes the result"""
        from pxr import Sdf

        schemaPath = os.path.abspath(options.schemaPath)
        layer = Sdf.Layer.FindOrOpen(schemaPath) if os.path.isfile(schemaPath) else None
        globalPrim = layer.GetPrimAtPath("/GLOBAL") if layer else None
        customData = dict(globalPrim.customData) if globalPrim else {}
        libraryName = customData.get("libraryName")
        if _Binaryless.isRequested(customData) and not customData.get("skipCodeGeneration", False):
            # stock usdGenSchema ignores the key, so implying skipCodeGeneration would make the schema codeful with it
            print(
                f"Error: binaryless schemas are codeless. Set skipCodeGeneration = true beside {_Binaryless.KEY} in the GLOBAL customData "
                f"of {options.schemaPath}.",
                file=sys.stderr,
            )
            raise SystemExit(1)
        if _Binaryless.isRequested(customData) and options.namespace:
            # a C++ class defines its TfType by its namespaced name, which would not match the TfType names usdGenSchema declares
            print(
                "Error: binaryless schemas do not support --namespace, as their C++ classes' TfTypes would not match the TfType names in "
                "plugInfo.json. OpenUSD's codeful schemas have the same limitation: "
                "https://github.com/PixarAnimationStudios/OpenUSD/issues/566 & https://github.com/PixarAnimationStudios/OpenUSD/issues/1109",
                file=sys.stderr,
            )
            raise SystemExit(1)
        if not customData.get("skipCodeGeneration", False) or not libraryName:
            return
        self.active = True
        if _Binaryless.isRequested(customData):
            self.binaryless = options

        codeGenPath = os.path.abspath(options.codeGenPath)
        plugInfoPath = os.path.join(codeGenPath, "plugInfo.json")
        if not os.path.isfile(plugInfoPath):
            # usdGenSchema starts a missing plugInfo.json from its template, so start it from a filled one instead
            if not options.validate:
                os.makedirs(codeGenPath, exist_ok=True)
                plugin = {"Info": {"Types": {}}, "Name": libraryName, "Type": "resource"}
                plugin.update({key: "." for key in _CODELESS_PATHS})
                _writePlugInfo(plugInfoPath, {"Plugins": [plugin]})
            return

        info = _readPlugInfo(plugInfoPath)
        filled = False
        for plugin in info.get("Plugins", []):
            if plugin.get("Name") != libraryName:
                continue
            if plugin.get("LibraryPath") == _LIBRARY_PATH_PLACEHOLDER:
                del plugin["LibraryPath"]
                filled = True
            for key, placeholder in _CODELESS_PATHS.items():
                if plugin.get(key) == placeholder:
                    plugin[key] = "."
                    filled = True
        if not filled:
            return
        if options.validate:
            self.unfilledPlugInfo = plugInfoPath
        else:
            _writePlugInfo(plugInfoPath, info)


class _WarningFilter:
    """Drops usdGenSchema's warnings about codeful build files from a stream, while the schema is codeless"""

    def __init__(self, stream, codeless: _Codeless):
        self._stream = stream
        self._codeless = codeless
        self._line = ""

    def write(self, text: str) -> int:
        self._line += text
        *lines, self._line = self._line.split("\n")
        for line in lines:
            if not (self._codeless.active and _CODEFUL_FILE_WARNING.fullmatch(line)):
                self._stream.write(f"{line}\n")
        return len(text)

    def flush(self):
        if self._line:
            self._stream.write(self._line)
            self._line = ""
        self._stream.flush()

    def __getattr__(self, name):
        return getattr(self._stream, name)


def _runUsdGenSchema(args: Sequence[str], codeless: _Codeless, hasJinja2: bool) -> int:
    parseArgs = argparse.ArgumentParser.parse_args

    def parseArgsThenPrepare(parser, *parserArgs, **kwargs):
        # Python 3.14 argparse names a program run from a zip, as the Windows console script is, `python <argv[0]>`
        parser.prog = sys.argv[0]
        options = parseArgs(parser, *parserArgs, **kwargs)
        codeless.prepare(options)
        return options

    stdout = _WarningFilter(sys.stdout, codeless)
    try:
        with contextlib.ExitStack() as stack:
            if not hasJinja2:
                stack.enter_context(mock.patch.dict(sys.modules, _jinja2Placeholders()))
            # usdGenSchema parses sys.argv & writes its name from sys.argv[0] into plugInfo.json, so it keeps its own name for either tool to validate the files
            stack.enter_context(mock.patch.object(sys, "argv", ["usdGenSchema", *args]))
            # usdGenSchema's driver parses its arguments right before it generates, which is when the codeless conveniences must apply
            stack.enter_context(mock.patch.object(argparse.ArgumentParser, "parse_args", parseArgsThenPrepare))
            stack.enter_context(contextlib.redirect_stdout(stdout))
            runpy.run_module("pxr.Usd.usdGenSchema", init_globals={"open": _openUtf8}, run_name="__main__")
    except SystemExit as exit:
        if exit.code is None:
            return 0
        if isinstance(exit.code, int):
            return exit.code
        print(exit.code, file=sys.stderr)
        return 1
    finally:
        stdout.flush()
    return 0


def _genSchema(args: Sequence[str]) -> int:
    hasJinja2 = _hasJinja2()

    if "-h" in args or "--help" in args:
        print(_version())
        print(_BINARYLESS_HELP)
        if not hasJinja2:
            print(_JINJA2_REQUIRED)
        print()
        sys.stdout.flush()
    elif not hasJinja2:
        print(_JINJA2_REQUIRED, file=sys.stderr)
        return 1

    codeless = _Codeless()
    code = _runUsdGenSchema(args, codeless, hasJinja2)
    if code == 0 and codeless.unfilledPlugInfo:
        print(f"Error: validation failed, {codeless.unfilledPlugInfo} contains placeholders. Please rerun {_PROGRAM}.", file=sys.stderr)
        return 1
    if code == 0 and codeless.binaryless:
        options = codeless.binaryless
        try:
            _Binaryless.generate(options.schemaPath, options.codeGenPath, options.validate, options.quiet)
        except _Binaryless.Error as error:
            print(error, file=sys.stderr)
            return 1
    return code


def _write(stream, text: str):
    try:
        stream.write(text)
    except UnicodeEncodeError:
        encoding = stream.encoding or "utf-8"
        stream.write(text.encode(encoding, "backslashreplace").decode(encoding))


def main() -> int:
    """The ``usdexGenSchema`` command line tool, which passes its arguments to ``usdGenSchema`` unchanged"""
    # usdGenSchema sets this before it imports OpenUSD, which is too late once its module is imported from the pxr.Usd package
    os.environ[_DISABLE_PRIM_DEFINITIONS] = "1"
    # usdGenSchema prints the paths it writes, which Windows can't encode in its ANSI code page when stdout is redirected, and a failure to
    # print one stops it generating. A C or POSIX locale's surrogateescape prints them as the bytes they were given as
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="surrogateescape" if stream.errors == "surrogateescape" else "backslashreplace")
    return _genSchema(sys.argv[1:])


def genSchema(
    schemaPath: Union[str, os.PathLike] = "./schema.usda",
    codeGenPath: Union[str, os.PathLike] = ".",
    validate: bool = False,
    quiet: bool = False,
    namespace: Optional[Sequence[str]] = None,
    templatePath: Optional[Union[str, os.PathLike]] = None,
    headerTerminatorString: Optional[str] = None,
) -> int:
    """Generate an OpenUSD schema, as the ``usdexGenSchema`` command line tool does

    Each argument corresponds to one of the command line tool's arguments. See ``usdexGenSchema --help`` for its usage.

    As ``usdGenSchema`` requires, it generates in a process of its own, whose output it writes to ``sys.stdout`` & ``sys.stderr``.

    For a codeless schema that also sets ``usdexGenerateBinarylessAPI = true`` in its ``GLOBAL`` customData, it also generates the Python
    module & C++ headers of a binaryless schema.

    Args:

        schemaPath: The ``schema.usda`` file that defines the schema classes. Defaults to ``./schema.usda``.
        codeGenPath: The directory to generate the schema's files into. Defaults to the current directory.
        validate: Verify that the generated files are current, without changing them (``--validate``).
        quiet: Do not output text while generating (``--quiet``).
        namespace: The C++ namespaces to wrap the generated code of a codeful schema in, from the outermost to the innermost (``--namespace``).
            Defaults to the OpenUSD namespace. Binaryless schemas do not support it.
        templatePath: The directory containing the code generation templates (``--templates``). Defaults to the templates bundled with
            OpenUSD.
        headerTerminatorString: The string that ends the generated C++ headers of a codeful schema, after their custom code section
            (``--headerTerminatorString``). Defaults to ``#endif``.

    Returns:

        The exit code, ``0`` on success. When Jinja2 is missing, it reports how to install it and returns ``1``.

    Example:

        .. code-block:: python

            import usdex.schema_dev

            usdex.schema_dev.genSchema("schema.usda", "build/mySchema")
    """
    args = [str(schemaPath), str(codeGenPath)]
    if validate:
        args.append("--validate")
    if quiet:
        args.append("--quiet")
    if templatePath is not None:
        args += ["--templates", str(templatePath)]
    if headerTerminatorString is not None:
        args += ["--headerTerminatorString", headerTerminatorString]
    # last, as it consumes every value that follows it
    if namespace:
        args += ["--namespace", *namespace]
    # the schema registry of the process that generates must have no prim definitions, which would break this one
    # main() writes UTF-8, which the caller's streams may not be able to encode
    result = subprocess.run(
        [sys.executable, "-c", _MAIN, *args],
        env=dict(os.environ, PYTHONPATH=os.pathsep.join(filter(None, sys.path))),
        capture_output=True,
        encoding="utf-8",
        errors="replace",
    )
    _write(sys.stdout, result.stdout)
    _write(sys.stderr, result.stderr)
    return result.returncode
