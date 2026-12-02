# SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The binaryless schema tests, which generate the parity test schema & compare its Python package with a codeful build of it.

The build generates the binaryless & codeful variants of the parity test schema with the OpenUSD it builds against, compiles the C++ tests
against both, and installs the codeful build of its Python module into the native runtime, which these tests compare the binaryless
package with.
"""

import ast
import json
import os
import pathlib
import subprocess
import sys

import usdex.schema_dev
import usdex.test

DATA = pathlib.Path(__file__).resolve().parents[1] / "data" / "binaryless"
SCHEMA = DATA / "schema.usda"
DERIVED_SCHEMA = DATA / "derived.usda"
SCENARIO = DATA / "scenario.py"
# the files that usdGenSchema generates for every schema, rather than usdexGenSchema for binaryless schemas
STOCK_FILES = {"generatedSchema.usda", "plugInfo.json"}
CLASS_MODULES = {"parityBase", "parityDriveAPI", "parityInfoAPI", "paritySensorAPI", "parityShape", "rig"}
PACKAGE_FILES = {f"usdexParity/{name}.py" for name in {"__init__", "_utils", "tokens", *CLASS_MODULES}}
BINARYLESS_FILES = {f"{name}.h" for name in {"tokens", *CLASS_MODULES}} | PACKAGE_FILES

USDEX_GEN_SCHEMA = "import sys; from usdex.schema_dev._GenSchema import main; sys.exit(main())"
# as the usdGenSchema script runs, which sets the environment variable before it imports OpenUSD
USD_GEN_SCHEMA = (
    "import os, runpy, sys; os.environ['USD_DISABLE_PRIM_DEFINITIONS_FOR_USDGENSCHEMA'] = '1'; sys.argv[0] = 'usdGenSchema'; "
    "runpy.run_module('pxr.Usd.usdGenSchema', run_name='__main__')"
)

SMALL_SCHEMA = """#usda 1.0
(
    subLayers = [
        @usdGeom/schema.usda@
    ]
)

over "GLOBAL" (
    customData = {
        string libraryName = "@LIBRARY@"
        bool skipCodeGeneration = true
        bool usdexGenerateBinarylessAPI = true
    }
)
{
}

class "@PREFIX@ThingAPI" (
    inherits = </APISchemaBase>
    customData = {
        token apiSchemaType = "singleApply"
    }
)
{
    float @LIBRARY@:value = 1
}
"""


def codefulSchema() -> str:
    """The codeful variant of the parity test schema"""
    lines = SCHEMA.read_text().splitlines(True)
    return "".join(line for line in lines if "usdexGenerateBinarylessAPI" not in line and "skipCodeGeneration" not in line)


def codefulBuild() -> pathlib.Path:
    """The codeful build of the parity test schema, which the native runtime installs beside its C++ tests"""
    # python/usdex/schema_dev/__init__.py, beside bin/
    return pathlib.Path(usdex.schema_dev.__file__).resolve().parents[3] / "bin" / "test_usdex_parity" / "codeful"


def smallSchema(library: str, packageName: str = "") -> str:
    schema = SMALL_SCHEMA.replace("@LIBRARY@", library).replace("@PREFIX@", library[0].upper() + library[1:])
    if packageName:
        schema = schema.replace(
            "bool skipCodeGeneration = true", f'bool skipCodeGeneration = true\n        string usdexPythonPackageName = "{packageName}"'
        )
    return schema


def generatedFiles(out: pathlib.Path) -> set:
    return {path.relative_to(out).as_posix() for path in out.rglob("*") if path.is_file() and "__pycache__" not in path.parts}


class BinarylessTestCase(usdex.test.TestCase):

    def setUp(self):
        super().setUp()
        self.root = pathlib.Path(self.tmpDir())

    def writeSchema(self, schema: str, name: str = "schema.usda") -> pathlib.Path:
        path = self.root / "source" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(schema, encoding="utf-8")
        return path

    def run_python(self, code, *args, env=None):
        return subprocess.run([sys.executable, "-c", code, *[str(arg) for arg in args]], capture_output=True, text=True, cwd=self.root, env=env)

    def usdexGenSchema(self, *args):
        return self.run_python(USDEX_GEN_SCHEMA, *args)

    def assertSucceeded(self, result):
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def assertFailed(self, result, message):
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(message, result.stderr)

    def generate(self, out: pathlib.Path, schemaPath: pathlib.Path = SCHEMA) -> pathlib.Path:
        self.assertSucceeded(self.usdexGenSchema(schemaPath, out))
        return out

    def env(self, *pythonPaths, pluginPaths=(), libraryPaths=()) -> dict:
        env = dict(os.environ)
        env["PYTHONPATH"] = os.pathsep.join([*(str(path) for path in pythonPaths), *filter(None, [os.environ.get("PYTHONPATH")])])
        env["PXR_PLUGINPATH_NAME"] = os.pathsep.join(str(path) for path in pluginPaths)
        if libraryPaths:
            env["PATH"] = os.pathsep.join([*(str(path) for path in libraryPaths), env.get("PATH", "")])
        return env

    def runScenario(self, moduleDir: pathlib.Path, moduleName: str, libraryPaths=()) -> list:
        result = subprocess.run(
            [sys.executable, str(SCENARIO), moduleName],
            capture_output=True,
            text=True,
            cwd=self.root,
            env=self.env(moduleDir, pluginPaths=[moduleDir], libraryPaths=libraryPaths),
        )
        self.assertSucceeded(result)
        return json.loads(result.stdout)

    def assertSameResults(self, actual: list, expected: list):
        self.assertEqual([label for label, _ in actual], [label for label, _ in expected])
        for (label, value), (_, expectedValue) in zip(actual, expected):
            self.assertEqual(value, expectedValue, label)

    def testGeneratedFiles(self):
        out = self.generate(self.root / "usdexParity")
        self.assertEqual(generatedFiles(out), BINARYLESS_FILES | STOCK_FILES)

    def testPythonPackagePath(self):
        # a Python package whose plugin is in a resources directory, beside the generated package
        schema = SCHEMA.read_text().replace(
            "bool skipCodeGeneration = true",
            'bool skipCodeGeneration = true\n        string usdexPythonPackageName = "parity._impl"\n        string usdexPythonPackagePath = "../_impl"',
        )
        schemaPath = self.writeSchema(schema)
        resources = self.generate(self.root / "parity" / "resources", schemaPath)
        self.assertEqual(generatedFiles(resources), (BINARYLESS_FILES - PACKAGE_FILES) | STOCK_FILES)
        self.assertEqual(generatedFiles(self.root / "parity" / "_impl"), {name.split("/", 1)[1] for name in PACKAGE_FILES})
        self.assertSucceeded(self.usdexGenSchema("--validate", schemaPath, resources))

        (self.root / "parity" / "__init__.py").write_text("")
        code = "from pxr import Usd; from parity import _impl; print(repr(_impl.Rig.Define(Usd.Stage.CreateInMemory(), '/rig')))"
        result = self.run_python(code, env=self.env(self.root, pluginPaths=[resources]))
        self.assertSucceeded(result)
        self.assertIn("parity._impl.Rig(", result.stdout)

        invalid = schema.replace('usdexPythonPackagePath = "../_impl"', 'usdexPythonPackagePath = "/_impl"')
        self.assertFailed(
            self.usdexGenSchema(self.writeSchema(invalid, "invalid.usda"), self.root / "invalid"),
            "is not a path relative to the output directory. Set usdexPythonPackagePath",
        )

    def testHeaderPath(self):
        schema = SCHEMA.read_text().replace(
            "bool skipCodeGeneration = true", 'bool skipCodeGeneration = true\n        string usdexHeaderPath = "include/usdexParity"'
        )
        schemaPath = self.writeSchema(schema)
        out = self.generate(self.root / "usdexParity", schemaPath)
        headers = {name for name in BINARYLESS_FILES if name.endswith(".h")}
        expected = {f"include/usdexParity/{name}" for name in headers} | (BINARYLESS_FILES - headers) | STOCK_FILES
        self.assertEqual(generatedFiles(out), expected)
        self.assertSucceeded(self.usdexGenSchema("--validate", schemaPath, out))

        # outside of the output directory, e.g. to keep the headers out of a Python package that holds the plugin
        outside = SCHEMA.read_text().replace(
            "bool skipCodeGeneration = true", 'bool skipCodeGeneration = true\n        string usdexHeaderPath = "../include/usdexParity"'
        )
        outsidePath = self.writeSchema(outside, "outside.usda")
        plugin = self.generate(self.root / "outside" / "usdexParity", outsidePath)
        self.assertEqual(generatedFiles(plugin), (BINARYLESS_FILES - headers) | STOCK_FILES)
        self.assertEqual(generatedFiles(self.root / "outside" / "include"), {f"usdexParity/{name}" for name in headers})
        self.assertSucceeded(self.usdexGenSchema("--validate", outsidePath, plugin))
        # validation covers the headers wherever they are
        (self.root / "outside" / "include" / "usdexParity" / "tokens.h").unlink()
        self.assertFailed(self.usdexGenSchema("--validate", outsidePath, plugin), "validation failed, file")

        for headerPath in ("/include", "include//usdexParity", "include/./usdexParity", "include\\\\usdexParity", "C:/include"):
            with self.subTest(headerPath):
                invalid = SCHEMA.read_text().replace(
                    "bool skipCodeGeneration = true", f'bool skipCodeGeneration = true\n        string usdexHeaderPath = "{headerPath}"'
                )
                self.assertFailed(
                    self.usdexGenSchema(self.writeSchema(invalid, "invalid.usda"), self.root / "invalid"),
                    "is not a path relative to the output directory. Set usdexHeaderPath",
                )

    def testNonUtf8Locale(self):
        # usdGenSchema writes the files in the encoding of the locale, which cannot encode every schema's docs, e.g. on Windows
        schema = SCHEMA.read_text(encoding="utf-8").replace(
            'doc = "A double with a fallback."', 'doc = "A double in {-1} ∪ (0, inf), with a fallback."'
        )
        self.assertIn("∪", schema)
        schemaPath = self.writeSchema(schema)
        env = dict(os.environ, PYTHONUTF8="0", PYTHONCOERCECLOCALE="0", LC_ALL="C", LANG="C")
        genSchema = (
            "import sys; from usdex.schema_dev import genSchema; sys.exit(genSchema(sys.argv[1], sys.argv[2], validate=sys.argv[3] == 'validate'))"
        )
        runs = {
            "usdexGenSchema": lambda out, *args: self.run_python(USDEX_GEN_SCHEMA, schemaPath, out, *[f"--{arg}" for arg in args], env=env),
            "genSchema": lambda out, *args: self.run_python(genSchema, schemaPath, out, *args or [""], env=env),
        }
        for name, run in runs.items():
            with self.subTest(name):
                out = self.root / name / "usdexParity"
                self.assertSucceeded(run(out))
                texts = {path.name: path.read_text(encoding="utf-8") for path in out.rglob("*") if path.suffix in (".usda", ".h", ".py")}
                # the brief docs of the schema registry, and the full docs of the binaryless API
                self.assertIn("∪", texts["generatedSchema.usda"])
                self.assertTrue(any("∪" in text for fileName, text in texts.items() if fileName.endswith(".h")))
                self.assertTrue(any("∪" in text for fileName, text in texts.items() if fileName.endswith(".py")))
                self.assertSucceeded(run(out, "validate"))

    def testNoLicenseHeader(self):
        # the generated files belong to the schema, so they carry no copyright or license notice of the SDK
        out = self.generate(self.root / "usdexParity")
        for name in BINARYLESS_FILES:
            with self.subTest(name):
                text = (out / name).read_text()
                for word in ("Copyright", "SPDX", "License", "NVIDIA"):
                    self.assertNotIn(word, text)

    def testLicenseHeader(self):
        header = (
            "SPDX-FileCopyrightText: Copyright (c) 2026 Example Robotics Inc. All rights reserved.\n\nSPDX-License-Identifier: LicenseRef-Proprietary"
        )
        schema = SCHEMA.read_text().replace(
            "bool skipCodeGeneration = true", f'bool skipCodeGeneration = true\n        string usdexLicenseHeader = """{header}\n"""'
        )
        schemaPath = self.writeSchema(schema)
        out = self.generate(self.root / "usdexParity", schemaPath)
        for name in BINARYLESS_FILES:
            with self.subTest(name):
                comment = "//" if name.endswith(".h") else "#"
                expected = f"{comment} SPDX-FileCopyrightText: Copyright (c) 2026 Example Robotics Inc. All rights reserved.\n{comment}\n"
                expected += f"{comment} SPDX-License-Identifier: LicenseRef-Proprietary\n"
                self.assertTrue((out / name).read_text().startswith(expected), (out / name).read_text()[:300])
                self.assertEqual((out / name).read_text().count("Example Robotics"), 1)
        self.assertSucceeded(self.usdexGenSchema("--validate", schemaPath, out))

        # the header is part of the generated files, which a different one makes outdated
        changed = self.writeSchema(schema.replace("Example Robotics Inc.", "Other Robotics Inc."), "changed.usda")
        self.assertFailed(self.usdexGenSchema("--validate", changed, out), "validation failed, diffs found")

    def testValidate(self):
        out = self.generate(self.root / "usdexParity")
        self.assertSucceeded(self.usdexGenSchema("--validate", SCHEMA, out))
        # usdGenSchema validates the files it generates itself
        self.assertSucceeded(self.run_python(USD_GEN_SCHEMA, "--validate", SCHEMA, out))

        module = out / "usdexParity" / "rig.py"
        module.write_text(module.read_text() + "\n# an edit\n")
        self.assertFailed(self.usdexGenSchema("--validate", SCHEMA, out), "validation failed, diffs found. Please rerun usdexGenSchema.")
        self.assertTrue(module.read_text().endswith("# an edit\n"))

        self.generate(out)
        (out / "rig.h").unlink()
        self.assertFailed(
            self.usdexGenSchema("--validate", SCHEMA, out), "validation failed, file rig.h does not exist. Please rerun usdexGenSchema."
        )
        self.assertFalse((out / "rig.h").exists())

    def testWindowsLineEndings(self):
        # e.g. a schema.usda that git checks out on Windows, whose multi-line documentation keeps its line endings
        schemaPath = self.root / "source" / "crlf.usda"
        schemaPath.parent.mkdir(parents=True, exist_ok=True)
        schemaPath.write_bytes(SCHEMA.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
        out = self.generate(self.root / "usdexParity", schemaPath)
        self.assertSucceeded(self.usdexGenSchema("--validate", schemaPath, out))

    def testRegenerationIsUnchanged(self):
        out = self.generate(self.root / "usdexParity")
        result = self.usdexGenSchema(SCHEMA, out)
        self.assertSucceeded(result)
        for name in BINARYLESS_FILES:
            self.assertIn(f"unchanged {out / name}", result.stdout)

    def testQuiet(self):
        result = self.usdexGenSchema("--quiet", SCHEMA, self.root / "out")
        self.assertSucceeded(result)
        self.assertEqual(result.stdout, "")

    def testRequiresCodelessSchema(self):
        # stock usdGenSchema ignores the key, so the schema must be codeless for either tool to generate the same plugin
        schema = codefulSchema().replace(
            'string libraryPath = "usdexParity"', 'string libraryPath = "usdexParity"\n        bool usdexGenerateBinarylessAPI = true'
        )
        schemaPath = self.writeSchema(schema)
        result = self.usdexGenSchema(schemaPath, self.root / "out")
        self.assertFailed(result, "Error: binaryless schemas are codeless. Set skipCodeGeneration = true beside usdexGenerateBinarylessAPI")
        self.assertFalse((self.root / "out").exists())

    def testOptIn(self):
        schemaPath = self.writeSchema(SCHEMA.read_text().replace("bool usdexGenerateBinarylessAPI = true", "bool usdexGenerateBinarylessAPI = false"))
        out = self.generate(self.root / "out", schemaPath)
        self.assertEqual(generatedFiles(out), STOCK_FILES)

    def testStockFilesMatchUsdGenSchema(self):
        # usdGenSchema ignores the key, and generates the same codeless plugin from the same schema
        out = self.generate(self.root / "usdexParity")
        stock = self.root / "stock"
        self.assertSucceeded(self.run_python(USD_GEN_SCHEMA, SCHEMA, stock))
        self.assertEqual(generatedFiles(stock), STOCK_FILES)
        self.assertEqual((out / "generatedSchema.usda").read_text(), (stock / "generatedSchema.usda").read_text())

    def testUnsupportedSchemas(self):
        schema = SCHEMA.read_text()
        cases = [
            (
                schema.replace('string className = "Rig"', 'string className = "Rig"\n        token[] reflectedAPISchemas = ["ParitySensorAPI"]'),
                "Error: ParityRig sets reflectedAPISchemas, which binaryless schemas do not support",
            ),
            (
                schema.replace(
                    """        customData = {
            string apiName = "alias"
        }""",
                    """        customData = {
            string apiName = "alias"
            token apiGetImplementation = "custom"
        }""",
                ),
                "Error: ParityRig sets apiGetImplementation = custom on parity:rig:renamed",
            ),
            (
                schema.replace('string className = "Rig"', 'string className = "Rig"\n        string fileName = "tokens"'),
                "Error: ParityRig would generate the Python module 'tokens', which is not a valid or available module name",
            ),
            (
                schema.replace(
                    "bool skipCodeGeneration = true", 'bool skipCodeGeneration = true\n        string usdexPythonPackageName = "not-valid"'
                ),
                "Error: the Python package 'not-valid' is not a valid Python import path. Set usdexPythonPackageName",
            ),
        ]
        for schemaText, message in cases:
            with self.subTest(message):
                self.assertFailed(self.usdexGenSchema(self.writeSchema(schemaText), self.root / "out"), message)

    def testMultipleApplyHelpers(self):
        # the helpers of multiple-apply schemas are only in the packages of the libraries that have any
        parity = (self.generate(self.root / "usdexParity") / "usdexParity" / "_utils.py").read_text()
        self.assertIn("def getMultipleApplyInstanceNames", parity)
        self.assertNotIn("usdexGenSchema", parity.split("\n", 1)[1])
        self.assertIn("\n\n\ndef getInstanceName(", parity)
        small = self.generate(self.root / "usdexSmall", self.writeSchema(smallSchema("usdexSmall"), "small.usda"))
        helpers = (small / "usdexSmall" / "_utils.py").read_text()
        for name in ("getInstanceName", "makeInstanceNames", "getMultipleApplyInstanceNames", "isMultipleApplyPath", "getArguments"):
            with self.subTest(name):
                self.assertNotIn(f"def {name}(", helpers)
        self.assertTrue(helpers.endswith("    return [*inheritedNames, *localNames] if includeInherited else list(localNames)\n"))
        result = self.run_python(
            "from pxr import Usd; import usdexSmall; stage = Usd.Stage.CreateInMemory(); prim = stage.DefinePrim('/prim'); "
            "print(repr(usdexSmall.UsdexSmallThingAPI.Apply(prim)))",
            env=self.env(small, pluginPaths=[small]),
        )
        self.assertSucceeded(result)
        self.assertIn("usdexSmall.UsdexSmallThingAPI(", result.stdout)

    def testUnsupportedParent(self):
        # a schema of a codeless library has no Python class or C++ header to inherit from
        base = self.root / "base"
        self.generate(
            base,
            self.writeSchema(
                smallSchema("usdexBase")
                .replace("        bool usdexGenerateBinarylessAPI = true\n", "")
                .replace('class "UsdexBaseThingAPI"', 'class UsdexBaseThing "UsdexBaseThing"')
                .replace("</APISchemaBase>", "</Xform>")
                .replace('token apiSchemaType = "singleApply"', ""),
                "base.usda",
            ),
        )
        derived = (
            smallSchema("usdexDerived")
            .replace("@usdGeom/schema.usda@", f"@{(self.root / 'source' / 'base.usda').as_posix()}@")
            .replace('class "UsdexDerivedThingAPI"', 'class UsdexDerivedThing "UsdexDerivedThing"')
            .replace("</APISchemaBase>", "</UsdexBaseThing>")
            .replace('token apiSchemaType = "singleApply"', "")
        )
        result = self.usdexGenSchema(self.writeSchema(derived, "derived.usda"), self.root / "derived")
        self.assertFailed(result, "Error: UsdexDerivedThing inherits from UsdexBaseUsdexBaseThing, which has no Python class")
        # it fails before writing any of the binaryless files
        self.assertEqual(generatedFiles(self.root / "derived"), STOCK_FILES)

    def testNamespaceUnsupported(self):
        # a C++ class defines its TfType by its namespaced name, which would not match the TfType names usdGenSchema declares
        result = self.usdexGenSchema(SCHEMA, self.root / "out", "--namespace", "example")
        self.assertFailed(result, "Error: binaryless schemas do not support --namespace")
        self.assertIn("https://github.com/PixarAnimationStudios/OpenUSD/issues/566", result.stderr)
        self.assertFalse((self.root / "out").exists())

    def testDerivedLibrary(self):
        # a typed schema can inherit from a typed schema of another binaryless library, whose libraryPath locates its headers, & whose
        # usdexPythonPackageName is the import path of its Python package
        packageName = 'string usdexPythonPackageName = "schemas.usdexParity"'
        parity = self.writeSchema(
            SCHEMA.read_text().replace('string libraryPath = "usdexParity"', f'string libraryPath = "usdexParity"\n        {packageName}')
        )
        derived = self.writeSchema(DERIVED_SCHEMA.read_text(), "derived.usda")
        packages = self.root / "packages"
        self.generate(packages / "schemas", parity)
        (packages / "schemas" / "__init__.py").touch()
        out = self.generate(self.root / "derived", derived)
        self.assertIn("import schemas.usdexParity\n", (out / "usdexParityDerived" / "rig.py").read_text())
        # named for its parent, whose header & Python module have the same names in the other library
        self.assertIn("class Rig(schemas.usdexParity.Rig):", (out / "usdexParityDerived" / "rig.py").read_text())
        self.assertIn('#include "usdexParity/rig.h"', (out / "rig.h").read_text())
        self.assertSucceeded(self.usdexGenSchema("--validate", derived, out))

        result = self.run_python(
            "from pxr import Usd; import schemas.usdexParity as parity; import usdexParityDerived as derived; "
            "stage = Usd.Stage.CreateInMemory(); rig = derived.Rig.Define(stage, '/rig'); "
            "print(rig, bool(rig), isinstance(rig, parity.Rig), rig.GetPrim().IsA(parity.Rig._GetStaticTfType())); "
            "print(rig.GetLevelAttr().Get(), rig.GetParityRigCountAttr().Get(), rig.CreateParityRigCountAttr(5).Get()); "
            "print(derived.Rig.GetSchemaAttributeNames(True) == parity.Rig.GetSchemaAttributeNames(True) + ['parityDerived:rig:level'])",
            env=self.env(packages, out, pluginPaths=[packages / "schemas", out]),
        )
        self.assertSucceeded(result)
        self.assertEqual(result.stdout.splitlines(), ["usdexParityDerived.Rig(Usd.Prim(</rig>)) True True True", "3 3 5", "True"])

    def testDerivedLibraryRequiresLibraryPath(self):
        parity = self.writeSchema("".join(line for line in SCHEMA.read_text().splitlines(True) if "libraryPath" not in line))
        derived = self.writeSchema(DERIVED_SCHEMA.read_text(), "derived.usda")
        self.generate(self.root / "usdexParity", parity)
        result = self.usdexGenSchema(derived, self.root / "derived")
        self.assertFailed(result, "Error: ParityDerivedRig inherits from UsdexParityRig, whose library sets no libraryPath")

    def testPythonMatchesCodeful(self):
        # the same calls give the same results with the compiled bindings of a codeful build, generated by the same OpenUSD
        codeful = codefulBuild()
        if not (codeful / "UsdexParity").is_dir():
            self.skipTest("This runtime has no codeful build of the parity test schema")
        out = self.generate(self.root / "usdexParity")
        binaryless = self.runScenario(out, "usdexParity")
        # Tf.PreparePythonModule finds the schema library on PATH on Windows, while it finds it by its rpath elsewhere
        self.assertSameResults(binaryless, self.runScenario(codeful, "UsdexParity", libraryPaths=[codeful.parent]))

    def testPackage(self):
        check = (
            "import sys; from pxr import Usd; package = __import__(sys.argv[1], fromlist=['_']); "
            "stage = Usd.Stage.CreateInMemory(); print(package.Rig.Define(stage, '/rig'), package.Tokens.parityLibraryToken)"
        )

        # named for its library by default, in the directory of its plugin
        out = self.generate(self.root / "usdexParity")
        result = self.run_python(check, "usdexParity", env=self.env(out, pluginPaths=[out]))
        self.assertSucceeded(result)
        self.assertEqual(result.stdout.strip(), "usdexParity.Rig(Usd.Prim(</rig>)) parityLibraryToken")

        # or as named, e.g. as a private sub-package of a package that bundles several schemas & exports their classes
        package = self.root / "packages" / "bundle"
        for library, packageName in (("usdexOne", "_one"), ("usdexTwo", "_two")):
            self.generate(package / library, self.writeSchema(smallSchema(library, packageName), f"{library}.usda"))
            (package / library / "__init__.py").touch()
        (package / "__init__.py").write_text("from .usdexOne._one import *\nfrom .usdexTwo._two import *\n")
        result = self.run_python(
            "from pxr import Usd; import bundle; stage = Usd.Stage.CreateInMemory(); prim = stage.DefinePrim('/prim'); "
            "print(bundle.UsdexOneThingAPI.Apply(prim), bundle.UsdexTwoThingAPI.Apply(prim), "
            "bundle.usdexOne._one._utils is not bundle.usdexTwo._two._utils)",
            env=self.env(package.parent, pluginPaths=[package / "usdexOne", package / "usdexTwo"]),
        )
        self.assertSucceeded(result)
        self.assertEqual(
            result.stdout.strip(),
            "bundle.usdexOne._one.UsdexOneThingAPI(Usd.Prim(</prim>)) bundle.usdexTwo._two.UsdexTwoThingAPI(Usd.Prim(</prim>)) True",
        )

    def testRegistersNothing(self):
        # the schema's plugin must be registered for the classes to find their schemas, which importing them does not do
        out = self.generate(self.root / "usdexParity")
        result = self.run_python(
            "from pxr import Plug, Usd; import usdexParity; stage = Usd.Stage.CreateInMemory(); "
            "print(Plug.Registry().GetPluginWithName('usdexParity'), usdexParity.Rig._GetStaticTfType(), "
            "bool(usdexParity.Rig.Define(stage, '/rig')))",
            env=self.env(out),
        )
        self.assertSucceeded(result)
        self.assertEqual(result.stdout.strip(), "None Tf.Type.Unknown False")

    def testPythonDependencies(self):
        # the generated Python depends on nothing but OpenUSD, the standard library & the modules of its own package
        out = self.generate(self.root / "usdexParity")
        for name in PACKAGE_FILES:
            imported = set()
            for node in ast.walk(ast.parse((out / name).read_text())):
                if isinstance(node, ast.Import):
                    imported.update(alias.name.split(".")[0] for alias in node.names)
                elif isinstance(node, ast.ImportFrom):
                    imported.add("." if node.level else node.module.split(".")[0])
            with self.subTest(name):
                self.assertLessEqual(imported, {"typing", "pxr", "."})

    def testTypeAnnotations(self):
        out = self.generate(self.root / "usdexParity")
        for name in PACKAGE_FILES:
            for node in ast.walk(ast.parse((out / name).read_text())):
                if not isinstance(node, ast.FunctionDef):
                    continue
                with self.subTest(f"{name} {node.name}"):
                    self.assertIsNotNone(node.returns, "has no return annotation")
                    args = [*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs]
                    for arg in args:
                        if arg.arg not in ("self", "cls"):
                            self.assertIsNotNone(arg.annotation, f"{arg.arg} has no annotation")
                    for arg in (node.args.vararg, node.args.kwarg):
                        if arg:
                            self.assertIsNotNone(arg.annotation, f"{arg.arg} has no annotation")
