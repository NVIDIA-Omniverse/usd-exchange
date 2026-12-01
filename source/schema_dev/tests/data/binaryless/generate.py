# SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Generates the binaryless or codeful variant of the parity test schema, for the parity tests that the build compiles.

Usage: generate.py <binaryless|codeful|derived> <codeGenPath>

The derived variant is the binaryless library whose schema inherits from one of the classes of the parity test schema. It runs usdexGenSchema
from its source directory, as the build runs it before installing usdex.schema_dev.
"""

import importlib.util
import pathlib
import sys
import types

DATA = pathlib.Path(__file__).resolve().parent
SCHEMA_DEV = DATA.parents[2] / "python"


def codefulSchema() -> str:
    """The codeful variant of the parity test schema"""
    lines = (DATA / "schema.usda").read_text().splitlines(True)
    return "".join(line for line in lines if "usdexGenerateBinarylessAPI" not in line and "skipCodeGeneration" not in line)


def importSchemaDev():
    usdex = types.ModuleType("usdex")
    usdex.__path__ = []
    sys.modules["usdex"] = usdex
    spec = importlib.util.spec_from_file_location("usdex.schema_dev", SCHEMA_DEV / "__init__.py", submodule_search_locations=[str(SCHEMA_DEV)])
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)


def main() -> int:
    variant, codeGenPath = sys.argv[1], pathlib.Path(sys.argv[2])
    schemaPath = DATA / ("derived.usda" if variant == "derived" else "schema.usda")
    if variant == "codeful":
        schemaPath = codeGenPath.parent / "schema.usda"
        schemaPath.parent.mkdir(parents=True, exist_ok=True)
        schemaPath.write_text(codefulSchema())
    importSchemaDev()
    from usdex.schema_dev._GenSchema import main as usdexGenSchema

    sys.argv = ["usdexGenSchema", "--quiet", str(schemaPath), str(codeGenPath)]
    return usdexGenSchema()


if __name__ == "__main__":
    sys.exit(main())
