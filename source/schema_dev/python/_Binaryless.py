# SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Generates the Python module & C++ headers of a binaryless schema, beside the codeless plugin that usdGenSchema generates"""

import contextlib
import difflib
import importlib
import json
import keyword
import os
from typing import Dict, List, Optional, Sequence, Set, Tuple

KEY = "usdexGenerateBinarylessAPI"
PROGRAM = "usdexGenSchema"

_TEMPLATES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "binarylessTemplates")
_HELPER = "_binaryless.py"


class Error(Exception):
    """A binaryless schema that usdexGenSchema cannot generate, or generated files that are not current"""


def isRequested(customData: dict) -> bool:
    return bool(customData.get(KEY, False))


class _Writer:
    """Writes the generated files, or validates them, as usdGenSchema does for the files it generates"""

    def __init__(self, codeGenPath: str, validate: bool, quiet: bool):
        self._codeGenPath = codeGenPath
        self._validate = validate
        self._quiet = quiet

    def log(self, message: str):
        if not self._quiet:
            print(message)

    def write(self, fileName: str, content: str):
        filePath = os.path.join(self._codeGenPath, fileName)
        if content and not content.endswith("\n"):
            content += "\n"
        if os.path.exists(filePath):
            with open(filePath) as f:
                existing = f.read()
            if existing == content:
                self.log(f"\tunchanged {filePath}")
                return
            if self._validate:
                self.log("Diff: ")
                self.log("\n".join(difflib.unified_diff(existing.split("\n"), content.split("\n"))))
                raise Error(f"Error: validation failed, diffs found. Please rerun {PROGRAM}.")
        elif self._validate:
            raise Error(f"Error: validation failed, file {fileName} does not exist. Please rerun {PROGRAM}.")
        with open(filePath, "w") as f:
            f.write(content)
        self.log(f"\t    wrote {filePath}")


def _pythonModuleName(libraryName: str) -> str:
    # the module name of a codeful schema's Python bindings, which their reprs report
    return libraryName[0].upper() + libraryName[1:]


def _pythonDoc(doc: Optional[str], default: str, indent: str) -> str:
    lines = [line.strip() for line in (doc or "").strip().split("\n")]
    text = f"\n{indent}".join(lines).strip() or default
    text = text.replace("\\", "\\\\").replace('"""', '\\"\\"\\"')
    # a quote at the end would run into the docstring's closing quotes
    return text[:-1] + '\\"' if text.endswith('"') else text


class _Generator:
    def __init__(self, usdGenSchema, schemaPath: str, namespace: Optional[Sequence[str]]):
        from pxr import Tf

        self._gen = usdGenSchema
        self._Tf = Tf
        (
            self.libraryName,
            self.libraryPath,
            self.libraryPrefix,
            self.tokensPrefix,
            self.useExportAPI,
            libraryTokens,
            _,
            classes,
            classInfos,
        ) = usdGenSchema.ParseUsd(schemaPath)
        self.classes = usdGenSchema.getTopoSortedSchemas(classes)
        self.tokens = usdGenSchema.GatherTokens(classInfos.values(), self.libraryName, libraryTokens, includeSchemaIdentifierTokens=True)
        self._localClasses = {cls.cppClassName: cls for cls in self.classes}
        self._pxrModules: Set[str] = {"Sdf", "Tf", "Usd"}
        self._otherModules: Set[str] = set()
        if namespace:
            self.namespaceOpen = " ".join(f"namespace {name} {{" for name in namespace)
            self.namespaceClose = "}" * len(namespace)
            self.namespaceUsing = "using namespace " + "::".join(namespace) + ";"
        else:
            self.namespaceOpen = "PXR_NAMESPACE_OPEN_SCOPE"
            self.namespaceClose = "PXR_NAMESPACE_CLOSE_SCOPE"
            self.namespaceUsing = "PXR_NAMESPACE_USING_DIRECTIVE"
        self._checkSupported()

    def _checkSupported(self):
        for cls in self.classes:
            if cls.customData.get("reflectedAPISchemas"):
                raise Error(
                    f"Error: {cls.usdPrimTypeName} sets reflectedAPISchemas, which binaryless schemas do not support. "
                    "Access the reflected schemas through their own classes instead."
                )
            for prop in [*cls.attrs.values(), *cls.rels.values()]:
                if prop.apiName and prop.apiGet == prop.CodeGen.Custom:
                    raise Error(
                        f"Error: {cls.usdPrimTypeName} sets apiGetImplementation = custom on {prop.generatedSchemaPropName}, which requires custom "
                        "code. Binaryless schemas have no custom code, so remove it to generate the accessor."
                    )

    def _findPythonClass(self, cppClassName: str):
        tfType = self._Tf.Type.FindByName(cppClassName)
        if tfType.isUnknown:
            return None
        if tfType.pythonClass is None:
            from pxr import Plug

            # a compiled schema's Python class exists once its module is imported
            plugin = Plug.Registry().GetPluginForType(tfType)
            if plugin:
                moduleName = self._gen._ProperCase(plugin.name)
                for candidate in (f"pxr.{moduleName}", moduleName):
                    with contextlib.suppress(ImportError):
                        importlib.import_module(candidate)
                        break
        return tfType.pythonClass

    def _pythonParent(self, cls) -> Tuple[str, str]:
        """The class a schema's Python class derives from, and the class its inherited attribute names come from"""
        parent = self._localClasses.get(cls.parentCppClassName)
        if parent:
            return parent.className, parent.className
        if cls.parentCppClassName == "UsdAPISchemaBase":
            # OpenUSD's Python bindings cannot instantiate Usd.APISchemaBase, or a Python class derived from it
            return "Usd.SchemaBase", "Usd.APISchemaBase"
        pythonClass = self._findPythonClass(cls.parentCppClassName)
        if pythonClass is None:
            raise Error(
                f"Error: {cls.usdPrimTypeName} inherits from {cls.parentCppClassName}, which has no Python class. Binaryless schemas can "
                "inherit from the schemas of their own library, or of codeful schema libraries."
            )
        module = pythonClass.__module__
        if module.startswith("pxr."):
            self._pxrModules.add(module[4:])
            name = f"{module[4:]}.{pythonClass.__name__}"
        else:
            self._otherModules.add(module)
            name = f"{module}.{pythonClass.__name__}"
        return name, name

    def _parentInclude(self, cls) -> str:
        parent = self._localClasses.get(cls.parentCppClassName)
        if parent:
            return f'"{parent.GetHeaderFile()}"'
        if not cls.parentLibPath:
            raise Error(
                f"Error: {cls.usdPrimTypeName} inherits from {cls.parentCppClassName}, which has no C++ header. Binaryless schemas can "
                "inherit from the schemas of their own library, or of codeful schema libraries."
            )
        return f'"{cls.parentLibPath}/{cls.GetParentHeaderFile()}"'

    def render(self, writer: _Writer):
        import jinja2
        from pxr import Sdf

        env = jinja2.Environment(loader=jinja2.FileSystemLoader(_TEMPLATES), trim_blocks=True)
        env.globals.update(
            Camel=self._gen._CamelCase,
            Proper=self._gen._ProperCase,
            Upper=self._gen._UpperCase,
            Lower=self._gen._LowerCase,
            namespaceOpen=self.namespaceOpen,
            namespaceClose=self.namespaceClose,
            namespaceUsing=self.namespaceUsing,
            libraryName=self.libraryName,
            libraryPath=self.libraryPath,
            libraryPrefix=self.libraryPrefix,
            tokensPrefix=self.tokensPrefix,
            useExportAPI=self.useExportAPI,
            pythonModuleName=_pythonModuleName(self.libraryName),
        )
        env.tests["pythonKeyword"] = keyword.iskeyword
        env.filters["pythonString"] = json.dumps

        attrNames: Dict[str, List[str]] = {}
        propertyNames: Dict[str, List[str]] = {}
        propertyDocs: Dict[str, Dict[str, str]] = {}
        python: Dict[str, dict] = {}
        for cls in self.classes:
            attrs = [cls.attrs[name] for name in cls.attrOrder]
            rels = [cls.rels[name] for name in cls.relOrder]
            attrNames[cls.cppClassName] = [attr.name for attr in attrs if attr.apiName != ""]
            propertyNames[cls.cppClassName] = [prop.name for prop in [*attrs, *rels]]
            propertyDocs[cls.cppClassName] = {
                prop.name: _pythonDoc(prop.documentation, f"The {prop.generatedSchemaPropName} property", " " * 8) for prop in [*attrs, *rels]
            }
            base, inheritedNames = self._pythonParent(cls)
            python[cls.cppClassName] = {
                "base": base,
                "inheritedNames": inheritedNames,
                "kind": cls.schemaKindEnumValue.split("::")[-1],
                "doc": _pythonDoc(cls.doc.replace("\n/// ", "\n"), f"The {cls.usdPrimTypeName} schema", " " * 4),
            }

        writer.log("Writing binaryless API:")
        writer.write("tokens.h", env.get_template("tokens.h").render(tokens=self.tokens))
        headerTemplate = env.get_template("schemaClass.h")
        for cls in self.classes:
            hasTokenAttrs = any(attr.typeName == Sdf.ValueTypeNames.Token and attr.apiName for attr in cls.attrs.values())
            writer.write(
                cls.GetHeaderFile(),
                headerTemplate.render(cls=cls, hasTokenAttrs=hasTokenAttrs, parentInclude=self._parentInclude(cls), attrNames=attrNames),
            )
        writer.write(
            f"{_pythonModuleName(self.libraryName)}.py",
            env.get_template("module.py").render(
                classes=self.classes,
                tokens=self.tokens,
                imports=[f"from pxr import {', '.join(sorted(self._pxrModules))}", *(f"import {module}" for module in sorted(self._otherModules))],
                hasMultipleApply=any(cls.isMultipleApply for cls in self.classes),
                python=python,
                attrNames=attrNames,
                propertyNames=propertyNames,
                propertyDocs=propertyDocs,
            ),
        )
        with open(os.path.join(_TEMPLATES, _HELPER)) as f:
            writer.write(_HELPER, f.read())


def generate(schemaPath: str, codeGenPath: str, validate: bool, quiet: bool, namespace: Optional[Sequence[str]]):
    """Generate or validate the binaryless API of a codeless schema, after usdGenSchema has generated its plugin

    Raises:
        Error: if the schema cannot be generated, or validation fails
    """
    usdGenSchema = importlib.import_module("pxr.Usd.usdGenSchema")
    usdGenSchema.InitializeResolver()
    generator = _Generator(usdGenSchema, os.path.abspath(schemaPath), namespace)
    generator.render(_Writer(os.path.abspath(codeGenPath), validate, quiet))
