# SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The binaryless schema tests, which generate the parity test schema & compare it with its golden files, and with a codeful build of it.

The golden files are what usdexGenSchema generates for the parity test schema, in its binaryless & codeful variants. The C++ tests build
against both variants, and the native runtime includes the codeful build of its Python module, for test_usdex_binaryless.py to compare
the binaryless module with. To update the golden files after an intended change, run these tests with USDEX_UPDATE_GOLDEN_FILES=1 in the
native runtime of the OpenUSD release they are generated with, and review the changes.
"""

import ast
import json
import os
import pathlib
import shutil
import subprocess
import sys

import usdex.schema_dev
import usdex.test
from pxr import Usd

DATA = pathlib.Path(__file__).resolve().parents[1] / "data" / "binaryless"
SCHEMA = DATA / "schema.usda"
SCENARIO = DATA / "scenario.py"
SCENARIO_RESULTS = DATA / "scenario.json"
GOLDEN_BINARYLESS = DATA / "binaryless" / "usdexParity"
GOLDEN_CODEFUL = DATA / "codeful" / "usdexParity"
# the OpenUSD release that generates the golden files, as usdGenSchema's own output can change between releases
GOLDEN_USD_VERSION = (0, 26, 8)
# the files that usdGenSchema generates for every schema, rather than usdexGenSchema for binaryless schemas
STOCK_FILES = {"generatedSchema.usda", "plugInfo.json"}
# the files that usdInitSchema provides for a codeful schema, rather than usdGenSchema
CODEFUL_BUILD_FILES = {"__init__.py", "module.cpp", "moduleDeps.cpp"}
BINARYLESS_FILES = {
    "UsdexParity.py",
    "_binaryless.py",
    "parityBase.h",
    "parityDriveAPI.h",
    "parityInfoAPI.h",
    "paritySensorAPI.h",
    "parityShape.h",
    "rig.h",
    "tokens.h",
}

USDEX_GEN_SCHEMA = "import sys; from usdex.schema_dev._GenSchema import main; sys.exit(main())"
# as the usdGenSchema script runs, which sets the environment variable before it imports OpenUSD
USD_GEN_SCHEMA = (
    "import os, runpy, sys; os.environ['USD_DISABLE_PRIM_DEFINITIONS_FOR_USDGENSCHEMA'] = '1'; sys.argv[0] = 'usdGenSchema'; "
    "runpy.run_module('pxr.Usd.usdGenSchema', run_name='__main__')"
)

UPDATE_GOLDEN_FILES = os.environ.get("USDEX_UPDATE_GOLDEN_FILES") == "1"
IS_GOLDEN_USD_VERSION = Usd.GetVersion() == GOLDEN_USD_VERSION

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
    lines = [line for line in lines if "usdexGenerateBinarylessAPI" not in line]
    return "".join(lines).replace("bool skipCodeGeneration = true", 'string libraryPath = "usdexParity"')


def codefulBuild() -> pathlib.Path:
    """The codeful build of the parity test schema, which the native runtime installs beside its C++ tests"""
    # python/usdex/schema_dev/__init__.py, beside bin/
    return pathlib.Path(usdex.schema_dev.__file__).resolve().parents[3] / "bin" / "usdexParity" / "codeful"


def smallSchema(library: str) -> str:
    return SMALL_SCHEMA.replace("@LIBRARY@", library).replace("@PREFIX@", library[0].upper() + library[1:])


class BinarylessTestCase(usdex.test.TestCase):

    def setUp(self):
        super().setUp()
        self.root = pathlib.Path(self.tmpDir())

    def writeSchema(self, schema: str, name: str = "schema.usda") -> pathlib.Path:
        path = self.root / "source" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(schema)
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

    def env(self, *pythonPaths, pluginPaths=()) -> dict:
        env = dict(os.environ)
        env["PYTHONPATH"] = os.pathsep.join([*(str(path) for path in pythonPaths), *filter(None, [os.environ.get("PYTHONPATH")])])
        env["PXR_PLUGINPATH_NAME"] = os.pathsep.join(str(path) for path in pluginPaths)
        return env

    def runScenario(self, moduleDir: pathlib.Path) -> list:
        result = subprocess.run(
            [sys.executable, str(SCENARIO)], capture_output=True, text=True, cwd=self.root, env=self.env(moduleDir, pluginPaths=[moduleDir])
        )
        self.assertSucceeded(result)
        return json.loads(result.stdout)

    def assertSameResults(self, actual: list, expected: list):
        self.assertEqual([label for label, _ in actual], [label for label, _ in expected])
        for (label, value), (_, expectedValue) in zip(actual, expected):
            self.assertEqual(value, expectedValue, label)

    def assertSameFiles(self, actual: pathlib.Path, expected: pathlib.Path, names):
        for name in sorted(names):
            self.assertEqual((actual / name).read_text(), (expected / name).read_text(), f"{name} differs from its golden file")

    def testGoldenFiles(self):
        out = self.generate(self.root / "usdexParity")
        names = {path.name for path in out.iterdir()}
        self.assertEqual(names, BINARYLESS_FILES | STOCK_FILES)
        if UPDATE_GOLDEN_FILES and IS_GOLDEN_USD_VERSION:
            shutil.rmtree(GOLDEN_BINARYLESS)
            shutil.copytree(out, GOLDEN_BINARYLESS)
        self.assertEqual({path.name for path in GOLDEN_BINARYLESS.iterdir()}, names)
        # the binaryless files only depend on the schema & usdexGenSchema, but usdGenSchema's own may change with each OpenUSD release
        self.assertSameFiles(out, GOLDEN_BINARYLESS, BINARYLESS_FILES)
        if IS_GOLDEN_USD_VERSION:
            self.assertSameFiles(out, GOLDEN_BINARYLESS, STOCK_FILES)

    def testCodefulGoldenFiles(self):
        if not IS_GOLDEN_USD_VERSION:
            self.skipTest(f"The codeful golden files are generated by OpenUSD {'.'.join(str(part) for part in GOLDEN_USD_VERSION[1:])}")
        out = self.root / "usdexParity"
        out.mkdir()
        # as usdInitSchema provides them, so that usdGenSchema does not warn of their absence
        for name in CODEFUL_BUILD_FILES:
            shutil.copy(GOLDEN_CODEFUL / name, out / name)
        self.generate(out, self.writeSchema(codefulSchema(), "codeful.usda"))
        if UPDATE_GOLDEN_FILES:
            shutil.rmtree(GOLDEN_CODEFUL)
            shutil.copytree(out, GOLDEN_CODEFUL)
        names = {path.name for path in out.iterdir()}
        self.assertEqual({path.name for path in GOLDEN_CODEFUL.iterdir()}, names)
        self.assertSameFiles(out, GOLDEN_CODEFUL, names - CODEFUL_BUILD_FILES)

    def testValidate(self):
        out = self.generate(self.root / "usdexParity")
        self.assertSucceeded(self.usdexGenSchema("--validate", SCHEMA, out))
        # usdGenSchema validates the files it generates itself
        self.assertSucceeded(self.run_python(USD_GEN_SCHEMA, "--validate", SCHEMA, out))

        module = out / "UsdexParity.py"
        module.write_text(module.read_text() + "\n# an edit\n")
        self.assertFailed(self.usdexGenSchema("--validate", SCHEMA, out), "validation failed, diffs found. Please rerun usdexGenSchema.")
        self.assertTrue(module.read_text().endswith("# an edit\n"))

        self.generate(out)
        (out / "rig.h").unlink()
        self.assertFailed(
            self.usdexGenSchema("--validate", SCHEMA, out), "validation failed, file rig.h does not exist. Please rerun usdexGenSchema."
        )
        self.assertFalse((out / "rig.h").exists())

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
        self.assertEqual({path.name for path in out.iterdir()}, STOCK_FILES)

    def testStockFilesMatchUsdGenSchema(self):
        # usdGenSchema ignores the key, and generates the same codeless plugin from the same schema
        out = self.generate(self.root / "usdexParity")
        stock = self.root / "stock"
        self.assertSucceeded(self.run_python(USD_GEN_SCHEMA, SCHEMA, stock))
        self.assertEqual({path.name for path in stock.iterdir()}, STOCK_FILES)
        self.assertSameFiles(out, stock, {"generatedSchema.usda"})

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
        ]
        for schemaText, message in cases:
            with self.subTest(message):
                self.assertFailed(self.usdexGenSchema(self.writeSchema(schemaText), self.root / "out"), message)

    def testUnsupportedParent(self):
        # a schema of a codeless library has no Python class or C++ header to inherit from
        base = self.root / "base"
        self.generate(
            base,
            self.writeSchema(
                smallSchema("usdexBase")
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

    def testPythonMatchesCodeful(self):
        out = self.generate(self.root / "usdexParity")
        binaryless = self.runScenario(out)
        codeful = codefulBuild()
        if (codeful / "UsdexParity").is_dir():
            # the same calls give the same results with the compiled bindings of the codeful build
            expected = self.runScenario(codeful)
            if UPDATE_GOLDEN_FILES and IS_GOLDEN_USD_VERSION:
                SCENARIO_RESULTS.write_text(json.dumps(expected, indent=1) + "\n")
            self.assertSameResults(binaryless, expected)
        elif not IS_GOLDEN_USD_VERSION:
            self.skipTest("This runtime has no codeful build of the parity test schema, nor golden results for its OpenUSD release")
        # otherwise, e.g. in the wheel, with the results of the codeful build
        self.assertSameResults(binaryless, json.loads(SCENARIO_RESULTS.read_text()))

    def testUsdCore(self):
        # the Python module depends only on OpenUSD, so it works the same with OpenUSD's own usd-core wheel
        python = os.environ.get("USDEX_USD_CORE_PYTHON")
        if not python:
            self.skipTest("Set USDEX_USD_CORE_PYTHON to a Python with OpenUSD's usd-core wheel, as the schema_dev_whl suite does")
        out = self.generate(self.root / "usdexParity")
        env = {name: value for name, value in os.environ.items() if name not in ("PYTHONPATH", "PYTHONHOME")}
        env.update(PYTHONPATH=str(out), PXR_PLUGINPATH_NAME=str(out))
        result = subprocess.run(
            [python, "-c", "import importlib.util; print(importlib.util.find_spec('usdex'))"], capture_output=True, text=True, env=env
        )
        self.assertSucceeded(result)
        self.assertEqual(result.stdout.strip(), "None")
        result = subprocess.run([python, str(SCENARIO)], capture_output=True, text=True, cwd=self.root, env=env)
        self.assertSucceeded(result)
        self.assertSameResults(json.loads(result.stdout), self.runScenario(out))

    def testImportsWithinItsDirectory(self):
        out = self.generate(self.root / "packages" / "parity" / "usdexParity")
        check = (
            "import sys; from pxr import Usd; module = __import__(sys.argv[1], fromlist=['_']); "
            "stage = Usd.Stage.CreateInMemory(); print(module.Rig.Define(stage, '/rig'))"
        )

        # as a module in a directory on sys.path
        result = self.run_python(check, "UsdexParity", env=self.env(out, pluginPaths=[out]))
        self.assertSucceeded(result)
        self.assertEqual(result.stdout.strip(), "UsdexParity.Rig(Usd.Prim(</rig>))")

        # as the root of a package with one schema library, or in a package with several
        (out / "__init__.py").touch()
        (out.parent / "__init__.py").touch()
        other = self.generate(out.parent / "usdexOther", self.writeSchema(smallSchema("usdexOther"), "other.usda"))
        (other / "__init__.py").touch()
        result = self.run_python(check, "usdexParity.UsdexParity", env=self.env(out.parent, pluginPaths=[out, other]))
        self.assertSucceeded(result)
        result = self.run_python(
            "from pxr import Usd; from parity.usdexParity import UsdexParity; from parity.usdexOther import UsdexOther; "
            "stage = Usd.Stage.CreateInMemory(); prim = stage.DefinePrim('/prim'); "
            "print(UsdexParity.ParitySensorAPI.Apply(prim), UsdexOther.UsdexOtherThingAPI.Apply(prim), "
            "UsdexParity._binaryless is not UsdexOther._binaryless)",
            env=self.env(out.parent.parent, pluginPaths=[out, other]),
        )
        self.assertSucceeded(result)
        self.assertEqual(
            result.stdout.strip(),
            "UsdexParity.ParitySensorAPI(Usd.Prim(</prim>)) UsdexOther.UsdexOtherThingAPI(Usd.Prim(</prim>)) True",
        )

    def testRegistersNothing(self):
        # the schema's plugin must be registered for the classes to find their schemas, which importing them does not do
        out = self.generate(self.root / "usdexParity")
        result = self.run_python(
            "from pxr import Plug, Usd; import UsdexParity; stage = Usd.Stage.CreateInMemory(); "
            "print(Plug.Registry().GetPluginWithName('usdexParity'), UsdexParity.Rig._GetStaticTfType(), "
            "bool(UsdexParity.Rig.Define(stage, '/rig')))",
            env=self.env(out),
        )
        self.assertSucceeded(result)
        self.assertEqual(result.stdout.strip(), "None Tf.Type.Unknown False")

    def testPythonDependencies(self):
        # the generated Python depends on nothing but OpenUSD & the standard library
        out = self.generate(self.root / "usdexParity")
        for name in ("UsdexParity.py", "_binaryless.py"):
            imported = set()
            for node in ast.walk(ast.parse((out / name).read_text())):
                if isinstance(node, ast.Import):
                    imported.update(alias.name.split(".")[0] for alias in node.names)
                elif isinstance(node, ast.ImportFrom):
                    imported.add(node.module.split(".")[0] if node.module else ".")
            with self.subTest(name):
                self.assertLessEqual(imported, {"typing", "pxr", ".", "_binaryless"})

    def testTypeAnnotations(self):
        out = self.generate(self.root / "usdexParity")
        for name in ("UsdexParity.py", "_binaryless.py"):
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
