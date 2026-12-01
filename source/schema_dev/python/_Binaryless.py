# SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Generates the Python package & C++ headers of a binaryless schema, beside the codeless plugin that usdGenSchema generates"""

import contextlib
import difflib
import importlib
import json
import keyword
import os
from typing import Dict, List, Optional, Tuple

KEY = "usdexGenerateBinarylessAPI"
PACKAGE_KEY = "usdexPythonPackageName"
PROGRAM = "usdexGenSchema"

_TEMPLATES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "binarylessTemplates")
_HELPER = "_utils"
# the modules of the Python package besides those of its classes
_PACKAGE_MODULES = {"__init__", "tokens", _HELPER}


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
        filePath = os.path.join(self._codeGenPath, *fileName.split("/"))
        if not self._validate:
            os.makedirs(os.path.dirname(filePath), exist_ok=True)
        # the schema's documentation keeps the line endings of its schema.usda, which text mode would otherwise double on Windows
        content = content.replace("\r\n", "\n")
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


def _isPythonName(name: str) -> bool:
    return name.isidentifier() and not keyword.iskeyword(name)


def _pythonDoc(doc: Optional[str], default: str, indent: str) -> str:
    lines = [line.strip() for line in (doc or "").strip().split("\n")]
    text = f"\n{indent}".join(lines).strip() or default
    text = text.replace("\\", "\\\\").replace('"""', '\\"\\"\\"')
    # a quote at the end would run into the docstring's closing quotes
    return text[:-1] + '\\"' if text.endswith('"') else text


def _sortedByInheritance(classes: list) -> list:
    """The classes, each after the class of its own library that it inherits from, & otherwise in their order

    usdGenSchema sorts them by the names of their files, which drops a class that is named for its parent of another library.
    """
    names = {cls.cppClassName for cls in classes}
    children: Dict[str, list] = {}
    for cls in classes:
        children.setdefault(cls.parentCppClassName, []).append(cls)
    ordered: list = []

    def add(cls):
        ordered.append(cls)
        for child in children.get(cls.cppClassName, []):
            add(child)

    for cls in classes:
        if cls.parentCppClassName not in names:
            add(cls)
    return ordered


def _pythonPackage(libraryData: dict) -> str:
    """The import path of a binaryless library's Python package, whose last component names the directory it is generated in"""
    return str(libraryData.get(PACKAGE_KEY, libraryData.get("libraryName", "")))


class _Generator:
    def __init__(self, usdGenSchema, schemaPath: str):
        from pxr import Sdf, Tf, Usd

        self._gen = usdGenSchema
        self._Tf = Tf
        layer = Sdf.Layer.FindOrOpen(schemaPath)
        self._stage = Usd.Stage.Open(layer)
        globalPrim = layer.GetPrimAtPath("/GLOBAL")
        customData = dict(globalPrim.customData) if globalPrim else {}
        parsed = usdGenSchema.ParseUsd(schemaPath)
        self.libraryName, self.libraryPath, self.libraryPrefix, self.tokensPrefix, self.useExportAPI, libraryTokens, _, classes = parsed[:8]
        # OpenUSD 25.11 & later also return the classes that reflectedAPISchemas add, which they gather the tokens from
        tokenClasses = parsed[8].values() if len(parsed) > 8 else classes
        self.classes = _sortedByInheritance(classes)
        self.tokens = usdGenSchema.GatherTokens(tokenClasses, self.libraryName, libraryTokens, includeSchemaIdentifierTokens=True)
        self._localClasses = {cls.cppClassName: cls for cls in self.classes}
        packagePath = _pythonPackage(customData)
        if not all(_isPythonName(name) for name in packagePath.split(".")):
            raise Error(f"Error: the Python package {packagePath!r} is not a valid Python import path. Set {PACKAGE_KEY} in the GLOBAL customData.")
        # the directory it is generated in, within the package that the rest of its import path names
        self.pythonPackage = packagePath.split(".")[-1]
        self.pythonModules = {cls.cppClassName: os.path.splitext(cls.GetHeaderFile())[0] for cls in self.classes}
        for cls in self.classes:
            module = self.pythonModules[cls.cppClassName]
            if not _isPythonName(module) or module in _PACKAGE_MODULES:
                raise Error(
                    f"Error: {cls.usdPrimTypeName} would generate the Python module {module!r}, which is not a valid or available module name. "
                    "Set its className or fileName customData to change it."
                )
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

    def _binarylessParent(self, cls) -> Optional[dict]:
        """The library data & Python class name of a schema's parent, if it is a schema of another binaryless library"""
        inherits = self._stage.GetPrimAtPath(f"/{cls.primName}").GetMetadata("inheritPaths")
        parentPaths = self._gen._ListOpToList(inherits)
        if not parentPaths:
            return None
        parentLayer, parentPrim = self._gen._GetDefiningLayerAndPrim(self._stage, parentPaths[0].name)
        globalPrim = parentLayer.GetPrimAtPath("/GLOBAL") if parentPrim else None
        libraryData = dict(globalPrim.customData) if globalPrim else {}
        if not isRequested(libraryData):
            return None
        className = self._gen._ExtractNames(parentPrim, dict(parentPrim.customData))[1]
        return {"libraryData": libraryData, "className": className}

    def _pythonParent(self, cls) -> dict:
        """The class a schema's Python class derives from, the class its inherited attribute names come from, and their imports"""
        parent = self._localClasses.get(cls.parentCppClassName)
        if parent:
            local = {"module": self.pythonModules[parent.cppClassName], "className": parent.className}
            return {"base": parent.className, "inheritedNames": parent.className, "localParent": local}
        if cls.parentCppClassName == "UsdAPISchemaBase":
            # OpenUSD's Python bindings cannot instantiate Usd.APISchemaBase, or a Python class derived from it
            return {"base": "Usd.SchemaBase", "inheritedNames": "Usd.APISchemaBase"}
        binaryless = self._binarylessParent(cls)
        if binaryless:
            module = _pythonPackage(binaryless["libraryData"])
            name = f"{module}.{binaryless['className']}"
            return {"base": name, "inheritedNames": name, "otherModule": module}
        pythonClass = self._findPythonClass(cls.parentCppClassName)
        if pythonClass is None:
            raise Error(
                f"Error: {cls.usdPrimTypeName} inherits from {cls.parentCppClassName}, which has no Python class. Binaryless schemas can "
                "inherit from the schemas of their own library, of other binaryless libraries, or of codeful libraries."
            )
        module = pythonClass.__module__
        if module.startswith("pxr."):
            name = f"{module[4:]}.{pythonClass.__name__}"
            return {"base": name, "inheritedNames": name, "pxrModule": module[4:]}
        name = f"{module}.{pythonClass.__name__}"
        return {"base": name, "inheritedNames": name, "otherModule": module}

    def _pythonImports(self, cls, parent: dict) -> Tuple[List[str], List[str]]:
        """The typing names & import statements of a schema's Python module"""
        typingNames = {"List", "Optional", "Union"}
        if cls.isMultipleApply or cls.isAppliedAPISchema or any(attr.apiName for attr in cls.attrs.values()):
            typingNames.add("Any")
        if cls.isMultipleApply:
            typingNames.add("overload")
            if cls.propertyNamespace:
                typingNames.add("Tuple")
        pxrModules = {"Plug", "Sdf", "Tf", "Usd", *filter(None, [parent.get("pxrModule")])}
        imports = [f"from pxr import {', '.join(sorted(pxrModules))}"]
        if parent.get("otherModule"):
            imports.append(f"import {parent['otherModule']}")
        return sorted(typingNames, key=str.lower), imports

    def _parentInclude(self, cls) -> str:
        parent = self._localClasses.get(cls.parentCppClassName)
        if parent:
            return f'"{parent.GetHeaderFile()}"'
        libraryPath = cls.parentLibPath
        binaryless = self._binarylessParent(cls)
        if binaryless:
            # usdGenSchema ignores the libraryPath of codeless libraries, which binaryless libraries set to the directory of their headers
            libraryPath = str(binaryless["libraryData"].get("libraryPath", ""))
            if not libraryPath:
                raise Error(
                    f"Error: {cls.usdPrimTypeName} inherits from {cls.parentCppClassName}, whose library sets no libraryPath. Set its libraryPath "
                    "in the GLOBAL customData of its schema to the directory its C++ headers are included from."
                )
        if not libraryPath:
            raise Error(
                f"Error: {cls.usdPrimTypeName} inherits from {cls.parentCppClassName}, which has no C++ header. Binaryless schemas can "
                "inherit from the schemas of their own library, of other binaryless libraries, or of codeful libraries."
            )
        return f'"{libraryPath}/{cls.GetParentHeaderFile()}"'

    def render(self, writer: _Writer):
        import jinja2
        from pxr import Sdf

        # the templates generate C++ & Python, which HTML escaping would corrupt, so only HTML & XML templates would be escaped
        env = jinja2.Environment(loader=jinja2.FileSystemLoader(_TEMPLATES), trim_blocks=True, autoescape=jinja2.select_autoescape())
        env.globals.update(
            Camel=self._gen._CamelCase,
            Proper=self._gen._ProperCase,
            Upper=self._gen._UpperCase,
            Lower=self._gen._LowerCase,
            namespaceOpen="PXR_NAMESPACE_OPEN_SCOPE",
            namespaceClose="PXR_NAMESPACE_CLOSE_SCOPE",
            namespaceUsing="PXR_NAMESPACE_USING_DIRECTIVE",
            libraryName=self.libraryName,
            libraryPath=self.libraryPath,
            libraryPrefix=self.libraryPrefix,
            tokensPrefix=self.tokensPrefix,
            useExportAPI=self.useExportAPI,
        )
        env.tests["pythonKeyword"] = keyword.iskeyword
        env.filters["pythonString"] = json.dumps

        attrNames: Dict[str, List[str]] = {}
        for cls in self.classes:
            attrNames[cls.cppClassName] = [cls.attrs[name].name for name in cls.attrOrder if cls.attrs[name].apiName != ""]
        # before writing anything, as either raises for a parent that binaryless schemas cannot inherit from
        pythonParents = {cls.cppClassName: self._pythonParent(cls) for cls in self.classes}
        parentIncludes = {cls.cppClassName: self._parentInclude(cls) for cls in self.classes}

        writer.log("Writing binaryless API:")
        writer.write("tokens.h", env.get_template("tokens.h").render(tokens=self.tokens))
        headerTemplate = env.get_template("schemaClass.h")
        for cls in self.classes:
            hasTokenAttrs = any(attr.typeName == Sdf.ValueTypeNames.Token and attr.apiName for attr in cls.attrs.values())
            writer.write(
                cls.GetHeaderFile(),
                headerTemplate.render(cls=cls, hasTokenAttrs=hasTokenAttrs, parentInclude=parentIncludes[cls.cppClassName], attrNames=attrNames),
            )

        package = self.pythonPackage
        writer.write(f"{package}/__init__.py", env.get_template("pythonInit.py").render(classes=self.classes, modules=self.pythonModules))
        writer.write(f"{package}/tokens.py", env.get_template("pythonTokens.py").render(tokens=self.tokens))
        with open(os.path.join(_TEMPLATES, f"{_HELPER}.py")) as f:
            writer.write(f"{package}/{_HELPER}.py", f.read())
        classTemplate = env.get_template("pythonClass.py")
        for cls in self.classes:
            props = [*(cls.attrs[name] for name in cls.attrOrder), *(cls.rels[name] for name in cls.relOrder)]
            parent = pythonParents[cls.cppClassName]
            typingNames, imports = self._pythonImports(cls, parent)
            writer.write(
                f"{package}/{self.pythonModules[cls.cppClassName]}.py",
                classTemplate.render(
                    cls=cls,
                    py={
                        "base": parent["base"],
                        "inheritedNames": parent["inheritedNames"],
                        "kind": cls.schemaKindEnumValue.split("::")[-1],
                        "doc": _pythonDoc(cls.doc.replace("\n/// ", "\n"), f"The {cls.usdPrimTypeName} schema", " " * 4),
                    },
                    localParent=parent.get("localParent"),
                    typingNames=typingNames,
                    imports=imports,
                    attrNames=attrNames[cls.cppClassName],
                    propertyNames=[prop.name for prop in props],
                    propertyDocs={
                        prop.name: _pythonDoc(prop.documentation, f"The {prop.generatedSchemaPropName} property", " " * 8) for prop in props
                    },
                ),
            )


def generate(schemaPath: str, codeGenPath: str, validate: bool, quiet: bool):
    """Generate or validate the binaryless API of a codeless schema, after usdGenSchema has generated its plugin

    Raises:
        Error: if the schema cannot be generated, or validation fails
    """
    usdGenSchema = importlib.import_module("pxr.Usd.usdGenSchema")
    usdGenSchema.InitializeResolver()
    generator = _Generator(usdGenSchema, os.path.abspath(schemaPath))
    generator.render(_Writer(os.path.abspath(codeGenPath), validate, quiet))
