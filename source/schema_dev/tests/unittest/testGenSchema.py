# SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The usdexGenSchema tests, which require Jinja2. The `main` suite runs them in the native runtime, with the Jinja2 that
install_usdex --install-schema-dev stages, & the `schema_dev_whl` suite in the wheel, with its schema-dev extra. The tests of running without
Jinja2 block it."""

import importlib.metadata
import json
import os
import pathlib
import subprocess
import sys
import sysconfig

import jinja2
import usdex.schema_dev
import usdex.test
from pxr import Sdf, Usd

CODELESS_SCHEMA = """#usda 1.0
(
    subLayers = [
        @usdGeom/schema.usda@
    ]
)

over "GLOBAL" (
    customData = {
        string libraryName = "usdexTestSchema"
        bool skipCodeGeneration = true
    }
)
{
}

class "UsdexTestAPI" (
    inherits = </APISchemaBase>
    doc = "A single-apply API schema for testing usdexGenSchema."
    customData = {
        token apiSchemaType = "singleApply"
    }
)
{
    float usdexTest:value = 1.0 (
        doc = "A value with a fallback."
    )
    rel usdexTest:target (
        doc = "A relationship."
    )
}

class UsdexTestThing "UsdexTestThing" (
    inherits = </Imageable>
    doc = "A concrete typed schema, which inherits the properties of Imageable, for testing usdexGenSchema."
)
{
    token usdexTest:mode = "off" (
        allowedTokens = ["off", "on"]
        doc = "A token with allowed values."
    )
}
"""

CODEFUL_SCHEMA = CODELESS_SCHEMA.replace("bool skipCodeGeneration = true", 'string libraryPath = "pxr/usd/usdexTestSchema"')

USDEX_GEN_SCHEMA = "import sys; from usdex.schema_dev._GenSchema import main; sys.exit(main())"
JINJA2_REQUIRED = (
    "usdexGenSchema requires Jinja2 to generate schemas. When using the usd-exchange wheel, install it with "
    "`pip install usd-exchange[schema-dev]`, or provide your own Jinja2 runtime."
)
BINARYLESS_HELP = (
    "For a codeless schema whose GLOBAL customData also sets usdexGenerateBinarylessAPI = true, it generates a binaryless schema: "
    "a Python package & C++ headers that match a codeful schema's API, without compiled code."
)
# as the usdGenSchema script runs, which sets the environment variable before it imports OpenUSD
USD_GEN_SCHEMA = (
    "import os, runpy, sys; os.environ['USD_DISABLE_PRIM_DEFINITIONS_FOR_USDGENSCHEMA'] = '1'; sys.argv[0] = 'usdGenSchema'; "
    "runpy.run_module('pxr.Usd.usdGenSchema', run_name='__main__')"
)

# usdGenSchema's warnings about codeful build files, which usdexGenSchema omits for codeless schemas
CODEFUL_FILE_WARNINGS = [
    f"WARNING: File {name} is missing. Run usdInitSchema to set up build necessities" for name in ("__init__.py", "CMakeLists.txt", "module.cpp")
]


def expectedVersion() -> str:
    usdVersion = ".".join(str(part) for part in Usd.GetVersion())
    return f"usdexGenSchema runs usdGenSchema from OpenUSD {usdVersion}."


def expectedLauncher() -> pathlib.Path:
    """The launcher of the runtime usdex.schema_dev was imported from: the wheel's console script, or install_usdex's in the native runtime"""
    module = pathlib.Path(usdex.schema_dev.__file__).resolve()
    try:
        wheel = importlib.metadata.distribution("usd-exchange")
    except importlib.metadata.PackageNotFoundError:
        wheel = None
    if wheel and pathlib.Path(wheel.locate_file("usdex/schema_dev/__init__.py")).resolve() == module:
        return pathlib.Path(sysconfig.get_path("scripts")) / ("usdexGenSchema.exe" if os.name == "nt" else "usdexGenSchema")
    # python/usdex/schema_dev/__init__.py, beside bin/
    return module.parents[3] / "bin" / ("usdexGenSchema.cmd" if os.name == "nt" else "usdexGenSchema")


def blockJinja2(root: pathlib.Path) -> str:
    """A directory to put on PYTHONPATH, whose jinja2 package fails to import"""
    blocked = root / "blocked" / "jinja2"
    blocked.mkdir(parents=True, exist_ok=True)
    (blocked / "__init__.py").write_text("raise ImportError('Jinja2 is blocked by the test')\n")
    return str(blocked.parent)


def readPlugInfo(path: pathlib.Path) -> dict:
    return json.loads("".join(line for line in path.read_text().splitlines(True) if not line.strip().startswith("#")))


class GenerateSchemasTestCase(usdex.test.TestCase):

    def setUp(self):
        super().setUp()
        self.root = pathlib.Path(self.tmpDir())
        self.schemaPath = self.writeSchema(CODELESS_SCHEMA)

    def writeSchema(self, schema: str, name: str = "schema.usda") -> pathlib.Path:
        path = self.root / "source" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(schema)
        return path

    def run_python(self, code, *args, env=None):
        return subprocess.run([sys.executable, "-c", code, *[str(arg) for arg in args]], capture_output=True, text=True, cwd=self.root, env=env)

    def usdexGenSchema(self, *args):
        return self.run_python(USDEX_GEN_SCHEMA, *args)

    def usdGenSchema(self, *args):
        return self.run_python(USD_GEN_SCHEMA, *args)

    def assertSucceeded(self, result):
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def testCodelessPlugInfo(self):
        result = self.usdexGenSchema(self.schemaPath, self.root / "out")
        self.assertSucceeded(result)
        self.assertEqual(sorted(path.name for path in (self.root / "out").iterdir()), ["generatedSchema.usda", "plugInfo.json"])

        (plugin,) = readPlugInfo(self.root / "out" / "plugInfo.json")["Plugins"]
        self.assertEqual(plugin["Name"], "usdexTestSchema")
        self.assertEqual(plugin["Type"], "resource")
        self.assertEqual(plugin["Root"], ".")
        self.assertEqual(plugin["ResourcePath"], ".")
        self.assertNotIn("LibraryPath", plugin)
        types = plugin["Info"]["Types"]
        self.assertEqual(sorted(types), ["UsdexTestSchemaUsdexTestAPI", "UsdexTestSchemaUsdexTestThing"])
        self.assertEqual(types["UsdexTestSchemaUsdexTestAPI"]["alias"]["UsdSchemaBase"], "UsdexTestAPI")
        self.assertEqual(types["UsdexTestSchemaUsdexTestThing"]["alias"]["UsdSchemaBase"], "UsdexTestThing")

        # the codeful build file warnings are omitted
        for warning in CODEFUL_FILE_WARNINGS:
            self.assertNotIn(warning, result.stdout)

    def testCodelessMatchesUsdGenSchema(self):
        usdGenSchema = self.usdGenSchema(self.schemaPath, self.root / "expected")
        self.assertSucceeded(usdGenSchema)
        usdexGenSchema = self.usdexGenSchema(self.schemaPath, self.root / "actual")
        self.assertSucceeded(usdexGenSchema)

        # the output only lacks the codeful build file warnings
        expected = [line for line in usdGenSchema.stdout.splitlines() if line not in CODEFUL_FILE_WARNINGS]
        self.assertEqual(usdexGenSchema.stdout.replace(str(self.root / "actual"), str(self.root / "expected")).splitlines(), expected)
        self.assertEqual(usdexGenSchema.stderr, usdGenSchema.stderr)

        generatedSchema = "generatedSchema.usda"
        self.assertEqual((self.root / "actual" / generatedSchema).read_bytes(), (self.root / "expected" / generatedSchema).read_bytes())

        # the plugInfo.json only differs by its filled placeholders
        expected = readPlugInfo(self.root / "expected" / "plugInfo.json")
        (plugin,) = expected["Plugins"]
        self.assertEqual(plugin.pop("LibraryPath"), "@PLUG_INFO_LIBRARY_PATH@")
        self.assertEqual(plugin["ResourcePath"], "@PLUG_INFO_RESOURCE_PATH@")
        self.assertEqual(plugin["Root"], "@PLUG_INFO_ROOT@")
        plugin.update(ResourcePath=".", Root=".")
        self.assertEqual(readPlugInfo(self.root / "actual" / "plugInfo.json"), expected)

    def testInheritedProperties(self):
        self.assertSucceeded(self.usdexGenSchema(self.schemaPath, self.root / "out"))

        layer = Sdf.Layer.FindOrOpen(str(self.root / "out" / "generatedSchema.usda"))
        api = layer.GetPrimAtPath("/UsdexTestAPI")
        self.assertEqual(sorted(api.properties.keys()), ["usdexTest:target", "usdexTest:value"])
        self.assertEqual(api.properties["usdexTest:value"].default, 1.0)

        # the generated schema flattens the properties a typed schema inherits
        thing = layer.GetPrimAtPath("/UsdexTestThing")
        self.assertEqual(sorted(thing.properties.keys()), ["proxyPrim", "purpose", "usdexTest:mode", "visibility"])
        self.assertEqual(list(thing.properties["usdexTest:mode"].GetInfo("allowedTokens")), ["off", "on"])
        self.assertEqual(thing.properties["visibility"].default, "inherited")

    def testCodefulMatchesUsdGenSchema(self):
        schemaPath = self.writeSchema(CODEFUL_SCHEMA, "codeful.usda")
        usdGenSchema = self.usdGenSchema(schemaPath, self.root / "expected")
        self.assertSucceeded(usdGenSchema)
        usdexGenSchema = self.usdexGenSchema(schemaPath, self.root / "actual")
        self.assertSucceeded(usdexGenSchema)

        # codeful schemas are generated exactly as usdGenSchema does, including its warnings & placeholders
        self.assertEqual(usdexGenSchema.stdout.replace(str(self.root / "actual"), str(self.root / "expected")), usdGenSchema.stdout)
        self.assertEqual(usdexGenSchema.stderr, usdGenSchema.stderr)
        expected = sorted(path.name for path in (self.root / "expected").iterdir())
        self.assertIn("plugInfo.json", expected)
        self.assertIn("tokens.h", expected)
        self.assertEqual(sorted(path.name for path in (self.root / "actual").iterdir()), expected)
        for name in expected:
            self.assertEqual((self.root / "actual" / name).read_bytes(), (self.root / "expected" / name).read_bytes(), name)
        self.assertIn("@PLUG_INFO_LIBRARY_PATH@", (self.root / "actual" / "plugInfo.json").read_text())

    def testRegisteredBuiltinAPISchemas(self):
        # the schema registry's prim definitions would compose the properties of the registered API schemas a schema class includes
        schemaPath = self.writeSchema(
            CODELESS_SCHEMA.replace("@usdGeom/schema.usda@", "@usdPhysics/schema.usda@").replace(
                """    inherits = </APISchemaBase>""",
                """    inherits = </APISchemaBase>
    prepend apiSchemas = ["PhysicsMassAPI"]""",
            ),
            "builtin.usda",
        )
        out = self.root / "out"
        self.assertSucceeded(self.usdexGenSchema(schemaPath, out))
        layer = Sdf.Layer.FindOrOpen(str(out / "generatedSchema.usda"))
        api = layer.GetPrimAtPath("/UsdexTestAPI")
        self.assertEqual(list(api.GetInfo("apiSchemas").GetAddedOrExplicitItems()), ["PhysicsMassAPI"])
        self.assertEqual(sorted(api.properties.keys()), ["usdexTest:target", "usdexTest:value"])
        self.assertSucceeded(self.usdexGenSchema("--validate", schemaPath, out))
        self.assertSucceeded(self.usdGenSchema("--validate", schemaPath, out))

        # including from a process whose schema registry has prim definitions
        result = self.run_python(
            "import sys; from pxr import Usd; from usdex.schema_dev import genSchema; "
            "assert Usd.SchemaRegistry().FindAppliedAPIPrimDefinition('PhysicsMassAPI'); "
            "sys.exit(genSchema(sys.argv[1], sys.argv[2], validate=True))",
            schemaPath,
            out,
        )
        self.assertSucceeded(result)

    def testValidate(self):
        out = self.root / "out"
        self.assertSucceeded(self.usdexGenSchema(self.schemaPath, out))
        self.assertSucceeded(self.usdexGenSchema("--validate", self.schemaPath, out))
        self.assertSucceeded(self.usdGenSchema("--validate", self.schemaPath, out))

        # a schema change fails validation with either tool
        changedPath = self.writeSchema(CODELESS_SCHEMA.replace("float usdexTest:value = 1.0", "float usdexTest:value = 2.0"), "changed.usda")
        for result in (self.usdexGenSchema("--validate", changedPath, out), self.usdGenSchema("--validate", changedPath, out)):
            self.assertEqual(result.returncode, 1, result.stdout)
            self.assertIn("validation failed, diffs found", result.stderr)

    def testValidateUsdGenSchemaPlaceholders(self):
        out = self.root / "out"
        self.assertSucceeded(self.usdGenSchema(self.schemaPath, out))
        self.assertSucceeded(self.usdGenSchema("--validate", self.schemaPath, out))

        # the placeholders usdGenSchema leaves are not what usdexGenSchema would write
        result = self.usdexGenSchema("--validate", self.schemaPath, out)
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn(f"validation failed, {out / 'plugInfo.json'} contains placeholders", result.stderr)
        self.assertIn("@PLUG_INFO_ROOT@", (out / "plugInfo.json").read_text())

        # regenerating fills them, after which either tool validates the files
        self.assertSucceeded(self.usdexGenSchema(self.schemaPath, out))
        self.assertNotIn("@PLUG_INFO", (out / "plugInfo.json").read_text())
        self.assertSucceeded(self.usdexGenSchema("--validate", self.schemaPath, out))
        self.assertSucceeded(self.usdGenSchema("--validate", self.schemaPath, out))

    def testRegenerationKeepsEdits(self):
        out = self.root / "out"
        self.assertSucceeded(self.usdexGenSchema(self.schemaPath, out))
        info = readPlugInfo(out / "plugInfo.json")
        info["Plugins"][0]["ResourcePath"] = "resources"
        (out / "plugInfo.json").write_text(json.dumps(info))

        self.assertSucceeded(self.usdexGenSchema(self.schemaPath, out))
        self.assertEqual(readPlugInfo(out / "plugInfo.json")["Plugins"][0]["ResourcePath"], "resources")

    def testRegisterFromOutputDirectory(self):
        # the plugin works from wherever it is generated, apart from its schema.usda, in a runtime without Jinja2
        out = self.root / "build" / "plugin"
        self.assertSucceeded(self.usdexGenSchema(self.schemaPath, out))
        blocked = blockJinja2(self.root)
        result = self.run_python(
            "import sys; from pxr import Plug, Usd; "
            "Plug.Registry().RegisterPlugins(sys.argv[1]); "
            "stage = Usd.Stage.CreateInMemory(); "
            "prim = stage.DefinePrim('/Thing', 'UsdexTestThing'); "
            "print(prim.IsA('UsdexTestThing'), prim.ApplyAPI('UsdexTestAPI'), prim.GetAttribute('usdexTest:mode').Get(), "
            "prim.GetAttribute('usdexTest:value').Get(), prim.GetAttribute('visibility').Get())",
            out,
            env=dict(os.environ, PYTHONPATH=os.pathsep.join(filter(None, [blocked, os.environ.get("PYTHONPATH")]))),
        )
        self.assertSucceeded(result)
        self.assertEqual(result.stdout.strip(), "True True off 1.0 inherited")

    def testPythonApi(self):
        # each of genSchema's arguments corresponds to one of the command line's
        genSchema = "import sys; from usdex.schema_dev import genSchema; sys.exit(genSchema(sys.argv[1], sys.argv[2], **eval(sys.argv[3])))"

        self.assertSucceeded(self.usdexGenSchema(self.schemaPath, self.root / "cli"))
        self.assertSucceeded(self.run_python(genSchema, self.schemaPath, self.root / "api", "{}"))
        for name in ("generatedSchema.usda", "plugInfo.json"):
            self.assertEqual((self.root / "api" / name).read_bytes(), (self.root / "cli" / name).read_bytes(), name)

        result = self.run_python(genSchema, self.schemaPath, self.root / "api", "dict(validate=True, quiet=True)")
        self.assertSucceeded(result)
        self.assertEqual(result.stdout, "")
        changedPath = self.writeSchema(CODELESS_SCHEMA.replace("float usdexTest:value = 1.0", "float usdexTest:value = 2.0"), "changed.usda")
        result = self.run_python(genSchema, changedPath, self.root / "api", "dict(validate=True)")
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("validation failed, diffs found", result.stderr)

        codefulPath = self.writeSchema(CODEFUL_SCHEMA, "codeful.usda")
        templatePath = self.run_python(
            "from pxr import Plug; print(Plug.Registry().GetPluginWithName('usd').resourcePath + '/codegenTemplates')"
        ).stdout.strip()
        cliArgs = ["--templates", templatePath, "--headerTerminatorString", "#endif // usdexTest", "--namespace", "outer", "inner"]
        self.assertSucceeded(self.usdexGenSchema(codefulPath, self.root / "codefulCli", *cliArgs))
        apiArgs = f"dict(namespace=['outer', 'inner'], templatePath={templatePath!r}, headerTerminatorString='#endif // usdexTest')"
        self.assertSucceeded(self.run_python(genSchema, codefulPath, self.root / "codefulApi", apiArgs))
        names = sorted(path.name for path in (self.root / "codefulCli").iterdir())
        self.assertEqual(sorted(path.name for path in (self.root / "codefulApi").iterdir()), names)
        for name in names:
            self.assertEqual((self.root / "codefulApi" / name).read_bytes(), (self.root / "codefulCli" / name).read_bytes(), name)
        header = (self.root / "codefulApi" / "usdexTestAPI.h").read_text()
        self.assertIn("namespace outer { namespace inner {", header)
        self.assertIn("#endif // usdexTest", header)

    def testNonUtf8OutputPath(self):
        # usdGenSchema prints the paths it writes to a redirected stdout, whose encoding cannot always encode them, e.g. on Windows
        env = dict(os.environ, PYTHONUTF8="0", PYTHONCOERCECLOCALE="0", LC_ALL="C", LANG="C")
        env.pop("PYTHONIOENCODING", None)
        genSchema = "import sys; from usdex.schema_dev import genSchema; sys.exit(genSchema(sys.argv[1], sys.argv[2]))"
        runs = {
            "usdexGenSchema": lambda out: self.run_python(USDEX_GEN_SCHEMA, self.schemaPath, out, env=env),
            "genSchema": lambda out: self.run_python(genSchema, self.schemaPath, out, env=env),
        }
        for name, run in runs.items():
            with self.subTest(name):
                out = self.root / name / "\u65e5\u672c \u222a out"
                result = run(out)
                self.assertSucceeded(result)
                self.assertEqual(sorted(path.name for path in out.iterdir()), ["generatedSchema.usda", "plugInfo.json"])
                if os.name != "nt" and name == "usdexGenSchema":
                    # the C locale gives the path to the command line as bytes, which it prints back unchanged
                    self.assertIn(str(out / "plugInfo.json"), result.stdout)

    def testHelp(self):
        result = self.usdexGenSchema("--help")
        self.assertSucceeded(result)
        header, _, usage = result.stdout.partition("\n\n")
        self.assertEqual(header.splitlines(), [expectedVersion(), BINARYLESS_HELP])
        # the usage lists the default templates paths, whose case can differ on Windows
        self.assertEqual(os.path.normcase(usage), os.path.normcase(self.usdGenSchema("--help").stdout))

    def testFailureMatchesUsdGenSchema(self):
        missing = self.root / "missing.usda"
        usdGenSchema = self.usdGenSchema(missing, self.root / "out")
        self.assertEqual(usdGenSchema.returncode, 1, usdGenSchema.stderr)
        usdexGenSchema = self.usdexGenSchema(missing, self.root / "out")
        self.assertEqual(usdexGenSchema.returncode, usdGenSchema.returncode)
        self.assertEqual(usdexGenSchema.stdout, usdGenSchema.stdout)
        self.assertEqual(usdexGenSchema.stderr, usdGenSchema.stderr)

    def testLauncher(self):
        # the launcher locates usdex.schema_dev itself, so only Jinja2 comes from the test environment, & the native launchers run the python on PATH
        env = dict(os.environ, PYTHONPATH=os.path.dirname(os.path.dirname(jinja2.__file__)))
        pythonDirs = [os.path.dirname(sys.executable), os.path.dirname(os.path.realpath(sys.executable))]
        env["PATH"] = os.pathsep.join([*pythonDirs, os.environ.get("PATH", "")])
        launcher = expectedLauncher()
        self.assertTrue(launcher.is_file(), launcher)
        result = subprocess.run([str(launcher), str(self.schemaPath), str(self.root / "out")], capture_output=True, text=True, cwd=self.root, env=env)
        self.assertSucceeded(result)
        self.assertEqual(readPlugInfo(self.root / "out" / "plugInfo.json")["Plugins"][0]["Root"], ".")


class GenSchemaWithoutJinja2TestCase(usdex.test.TestCase):

    def setUp(self):
        super().setUp()
        self.root = pathlib.Path(self.tmpDir())
        self.blockedPath = blockJinja2(self.root)

    def runModule(self, *args):
        env = dict(os.environ, PYTHONPATH=os.pathsep.join(filter(None, [self.blockedPath, os.environ.get("PYTHONPATH")])))
        return subprocess.run([sys.executable, "-c", USDEX_GEN_SCHEMA, *args], capture_output=True, text=True, cwd=self.root, env=env)

    def runLauncher(self, *args):
        # the launcher locates usdex.schema_dev itself, & the native launchers run the python on PATH
        env = dict(os.environ, PYTHONPATH=self.blockedPath)
        pythonDirs = [os.path.dirname(sys.executable), os.path.dirname(os.path.realpath(sys.executable))]
        env["PATH"] = os.pathsep.join([*pythonDirs, os.environ.get("PATH", "")])
        return subprocess.run([str(expectedLauncher()), *args], capture_output=True, text=True, cwd=self.root, env=env)

    def assertHelp(self, result):
        self.assertEqual(result.returncode, 0, result.stderr)
        lines = result.stdout.splitlines()
        self.assertEqual(lines[:4], [expectedVersion(), BINARYLESS_HELP, JINJA2_REQUIRED, ""])
        self.assertTrue(lines[4].startswith("usage: usdGenSchema "), lines[4])
        self.assertIn("--validate", result.stdout)

    def testMissingJinja2(self):
        result = self.runModule("schema.usda", "out")
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertEqual(result.stderr.strip(), JINJA2_REQUIRED)
        self.assertEqual(result.stdout, "")
        self.assertFalse((self.root / "out").exists())

    def testHelp(self):
        self.assertHelp(self.runModule("--help"))
        self.assertHelp(self.runModule("-h"))

    def testLauncher(self):
        self.assertTrue(expectedLauncher().is_file(), expectedLauncher())

        result = self.runLauncher("schema.usda", "out")
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertEqual(result.stderr.strip(), JINJA2_REQUIRED)
        self.assertFalse((self.root / "out").exists())

        self.assertHelp(self.runLauncher("--help"))
