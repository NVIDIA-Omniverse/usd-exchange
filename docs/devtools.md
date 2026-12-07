<!-- SPDX-FileCopyrightText: Copyright (c) 2024-2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved. -->
<!-- SPDX-License-Identifier: Apache-2.0 -->

# OpenUSD Exchange Dev Tools

Most users of OpenUSD Exchange SDK will have their own build systems & CI/CD processes, and our custom dev tools may be of limited use outside of the `usd-exchange` and `usd-exchange-samples` repositories.

However, there are four tools that we highly recommend using:

- NVIDIA's [USD Validation](#asset-validator) tool is a python module & command line interface for validating OpenUSD Stage/Layer data.
- The `usd-exchange` [python wheels](getting-started.md#installation) include an [optional test module](#python-wheel-optional-test-dependencies), which we recommend for integrating into CI/CD processes to ensure valid output of data converters.
- The [usdexGenSchema](#usdexgenschema) command line tool & python function generate OpenUSD schemas, for [developing your own schemas](./schema-development.md).
- For C++ or mixed language developers, the [repo install_usdex](#install_usdex) tool can be used to acquire all of the OpenUSD Exchange build & runtime requirements, including the public headers for all relevant compiled libraries.


## Asset Validator

NVIDIA's USD Validation framework (the `usd-validation-nvidia` package) provides both a python module & command line interface for validating OpenUSD Stage/Layer data.

It includes a suite of validation rules that check for common USD authoring mistakes:
- All rules from OpenUSD's [usdchecker](https://openusd.org/release/toolset.html#usdchecker) CLI.
- Many additional rules, developed by NVIDIA, which are applicable to all OpenUSD Ecosystem products.
- It is easily extended & configured with your own custom python rules specific to your data or workflows.

It can be used in several ways:
- Interactively, to validate data on import into your application.
- As a runtime component in data exchange workflows, for validating at each hand-off gate in your pipeline.
- Integrated into CI/CD processes to test for correctness & compliance of OpenUSD data models.

See [Python Wheel Optional Test Dependencies](#python-wheel-optional-test-dependencies) for the simplest installation instructions.

To use the validator from python, with the default rules enabled, simply provide any layer URI (or composed `Usd.Stage` object) and validate:

```python
import usd_validation_nvidia
from pxr import Usd

# validate an existing layer file
engine = usd_validation_nvidia.ValidationEngine()
print(engine.validate("foo.usd"))

# validate a stage in memory
stage = Usd.Stage.CreateInMemory()
# define prims
engine = usd_validation_nvidia.ValidationEngine()
print(engine.validate(stage))
```

There are also [CLI examples](https://github.com/NVIDIA-Omniverse/usd-exchange-samples/blob/main/source/validateUsd/README.md) of the Asset Validator in [OpenUSD Exchange Samples](https://github.com/NVIDIA-Omniverse/usd-exchange-samples).

If you are using Python's [unittest framework](https://docs.python.org/3/library/unittest.html) for your regression testing, consider trying the [`usdex.test` python module](./python-usdex-test.rst) in your test suite. It includes a few `unittest.TestCase` derived classes to simplify some common OpenUSD testing scenarios, including the Asset Validator (e.g `self.assertIsValidUsd()`).

NVIDIA's USD Validation can also run C++ validation rules from OpenUSD's [UsdValidationValidatorSuite](https://openusd.org/release/api/class_usd_validation_validator_suite.html#details). If you require pure C++ validation, use the OpenUSD framework directly.

## usdexGenSchema

`usdexGenSchema` generates the files that define an OpenUSD schema from its `schema.usda`, by running the `usdGenSchema` tool from the OpenUSD release that the SDK is built against. See [Developing Schemas](./schema-development.md) for a complete guide to authoring, generating, validating & distributing schemas.

It accepts the same arguments as `usdGenSchema`, and generates the same files for codeful schemas. For codeless schemas it also:
- Fills the library & resource placeholders in a new `plugInfo.json`, so that the schema can be registered directly from the directory it was generated in.
- Omits `usdGenSchema`'s warnings about the files that only codeful schemas need.

The files it generates can also be regenerated or validated with `usdGenSchema`.

If a codeless schema also sets `usdexGenerateBinarylessAPI = true` in its `GLOBAL` customData, `usdexGenSchema` also generates a [binaryless API](./schema-development.md#binaryless-schemas) for it: a Python package and inline C++ headers with the classes a codeful build would have, without a compiled schema library. `usdGenSchema` can still regenerate and validate the schema's `plugInfo.json` and `generatedSchema.usda`, but only `usdexGenSchema` generates and validates the Python package and headers.

To generate a schema, or to validate that the generated files are current (e.g. in CI/CD processes), run it from the command line:

```bash
# generate the schema files
usdexGenSchema schema.usda build/mySchema

# fail if the generated files are out of date
usdexGenSchema --validate schema.usda build/mySchema
```

Run `usdexGenSchema --help` for all available arguments, along with the OpenUSD release it uses.

The same is available from python, via the [`usdex.schema_dev` python module](./python-usdex-schema_dev.rst), whose `genSchema()` function accepts each argument by keyword:

```python
import usdex.schema_dev

# generate the schema files
usdex.schema_dev.genSchema("schema.usda", "build/mySchema")

# fail if the generated files are out of date
if usdex.schema_dev.genSchema("schema.usda", "build/mySchema", validate=True) != 0:
    raise RuntimeError("build/mySchema is out of date")
```

`usdexGenSchema` is only needed while developing your schemas, as applications that use them only need the generated files. Generating schemas requires [Jinja2](https://jinja.palletsprojects.com), which is not a runtime dependency of the SDK. See [Python Wheel Optional Schema Development Dependencies](#python-wheel-optional-schema-development-dependencies) for the simplest installation instructions, or [Schema Development Tools](#schema-development-tools) to install it with `install_usdex`.

## Python Wheel Optional Test Dependencies

If you would like to use the [`usdex.test` python module](./python-usdex-test.rst) that comes with the `usd-exchange` wheels, you will need to opt-in to the optional `test` dependencies as well. This pulls an additional wheel for [USD Validation](#asset-validator).

```{important}
  Each OpenUSD Exchange SDK release supports many OpenUSD versions and python versions. When using wheels, the python version is automatically determined based on the interpreter. However, the version of OpenUSD is currently locked in the python wheels. If you need to control OpenUSD version use the [install_usdex CLI](./devtools.md#install_usdex) instead of the python wheels.
```

``````{card}
`````{tab-set}
````{tab-item} Linux
:sync: linux

```bash
# Create a virtual environment
python -m venv usdex-env

# Activate the virtual environment
source usdex-env/bin/activate

# Install the OpenUSD Exchange modules with test dependency
pip install usd-exchange[test]
````
````{tab-item} Windows
:sync: windows

```powershell
# Create a virtual environment
python -m venv usdex-env

# Activate the virtual environment
usdex-env\Scripts\activate

# Install the OpenUSD Exchange modules with test dependency
pip install usd-exchange[test]
````
`````
``````

## Python Wheel Optional Schema Development Dependencies

If you would like to use [usdexGenSchema](#usdexgenschema) to [develop your own schemas](./schema-development.md), you will need to opt-in to the optional `schema-dev` dependencies. This pulls an additional wheel for [Jinja2](https://jinja.palletsprojects.com), and installs the `usdexGenSchema` command beside your python interpreter. See the [`usdex.schema_dev` python module](./python-usdex-schema_dev.rst) for details.

The generated schema files do not require these dependencies, so we recommend installing them only in your development environments.

``````{card}
`````{tab-set}
````{tab-item} Linux
:sync: linux

```bash
# Create a development virtual environment
python -m venv usdex-dev-env

# Activate the virtual environment
source usdex-dev-env/bin/activate

# Install the OpenUSD Exchange modules with schema development dependencies
pip install usd-exchange[schema-dev]

# Generate a codeless schema
usdexGenSchema schema.usda build/mySchema
```
````
````{tab-item} Windows
:sync: windows

```powershell
# Create a development virtual environment
python -m venv usdex-dev-env

# Activate the virtual environment
usdex-dev-env\Scripts\activate

# Install the OpenUSD Exchange modules with schema development dependencies
pip install usd-exchange[schema-dev]

# Generate a codeless schema
usdexGenSchema schema.usda build/mySchema
```
````
`````
``````

## install_usdex

If you want to build a native application or plugin, or if you need more flexibility than the [python wheels](#python-wheel-optional-test-dependencies) provide, we include a CLI to install the OpenUsd Exchange SDK.

Assembling the minimal runtime requirements of the SDK can be arduous. The `install_usdex` tool can be used to download precompiled binary artifacts for any flavor of the SDK, including all runtime dependencies, and assemble them into a single file tree on your local disk.

```{eval-rst}
.. important::
  Be sure to configure the ``--usd-flavor``, ``--usd-version``, ``--python-version``, and ``--version`` arguments appropriately to download your preferred flavor of OpenUSD Exchange SDK. See ``repo install_usdex -h`` for available options.
```

This tool can be invoked from a clone of the [GitHub repository](https://github.com/NVIDIA-Omniverse/usd-exchange) or from a source archive downloaded from an [official release](https://github.com/NVIDIA-Omniverse/usd-exchange/releases). On Linux, it downloads its own tools with `curl` or `wget`, so install one of them first if your system lacks both, for example `sudo apt install curl` (Ubuntu/Debian) or `yum install curl` (CentOS/RHEL).

### Install usdex_core

By default, the tool will install the core library and module from OpenUSD Exchange SDK. For example, to download & assemble a USD 25.05 & Python 3.11 compatible binaries for OpenUSD Exchange v${repo_docs_version} call:

``````{card}
`````{tab-set}
````{tab-item} Linux
:sync: linux

```bash
./repo.sh install_usdex --usd-version 25.05 --python-version 3.11 --version ${repo_docs_version}
```
````
````{tab-item} Windows
:sync: windows

```bat
.\repo.bat install_usdex --usd-version 25.05 --python-version 3.11 --version ${repo_docs_version}
```
````
`````
``````

Similarly, to download & assemble a minimal monolithic USD 25.05, with no python support, for OpenUSD Exchange v${repo_docs_version} call:

``````{card}
`````{tab-set}
````{tab-item} Linux
:sync: linux

```bash
./repo.sh install_usdex --usd-flavor usd-minimal --usd-version 25.05 --python-version 0 --version ${repo_docs_version}
```
````
````{tab-item} Windows
:sync: windows

```bat
.\repo.bat install_usdex --usd-flavor usd-minimal --usd-version 25.05 --python-version 0 --version ${repo_docs_version}
```
````
`````
``````

### Extra OpenUSD plugins

If you need more OpenUSD modules than the strict minimal requirements of OpenUSD Exchange SDK, you can install them using `--install-extra-plugins`.

For example, to add on `usdRi` and `usdHydra` call:

``````{card}
`````{tab-set}
````{tab-item} Linux
:sync: linux

```bash
./repo.sh install_usdex --version ${repo_docs_version} --install-extra-plugins usdRi usdHydra
```
````
````{tab-item} Windows
:sync: windows

```bat
.\repo.bat install_usdex --version ${repo_docs_version} --install-extra-plugins usdRi usdHydra
```
````
`````
``````

### Install usdex_rtx

If you are interested in RTX Rendering via NVIDIA Omniverse, you may want to use `usdex_rtx` to assist with [MDL Shader](https://www.nvidia.com/en-us/design-visualization/technologies/material-definition-language) authoring. Use the `--install-rtx` argument to install the [usdex_rtx library](../api/group__rtx__materials.rebreather_rst) and [`usdex.rtx` python module](./python-usdex-rtx.rst).

``````{card}
`````{tab-set}
````{tab-item} Linux
:sync: linux

```bash
./repo.sh install_usdex --version ${repo_docs_version} --install-rtx
```
````
````{tab-item} Windows
:sync: windows

```bat
.\repo.bat install_usdex --version ${repo_docs_version} --install-rtx
```
````
`````
``````

### Python Test Helpers

If you would like to use our [`usdex.test` python module](./python-usdex-test.rst), or [USD Validation](#asset-validator), you can use `--install-test` to install them both.

``````{card}
`````{tab-set}
````{tab-item} Linux
:sync: linux

```bash
./repo.sh install_usdex --version ${repo_docs_version} --install-test
```
````
````{tab-item} Windows
:sync: windows

```bat
.\repo.bat install_usdex --version ${repo_docs_version} --install-test
```
````
`````
``````

### Schema Development Tools

If you would like to use [usdexGenSchema](#usdexgenschema) to [develop your own schemas](./schema-development.md), you can use `--install-schema-dev` to install it along with the [`usdex.schema_dev` python module](./python-usdex-schema_dev.rst). The launcher is installed to `bin/usdexGenSchema` on Linux and `bin/usdexGenSchema.cmd` on Windows.

Generating schemas with `usdexGenSchema` requires [Jinja2](https://jinja.palletsprojects.com) in the python environment that runs the launcher, which must be the python version you installed the SDK for. The runtime does not include Jinja2, but `--install-schema-dev` stages it in the staging directory's `target-deps/jinja2`, which you can add to `PYTHONPATH`. Alternatively, install Jinja2 into that python environment yourself (e.g. `pip install jinja2`).

``````{card}
`````{tab-set}
````{tab-item} Linux
:sync: linux

```bash
./repo.sh install_usdex --version ${repo_docs_version} --install-schema-dev
export PYTHONPATH=_install/target-deps/jinja2
_install/linux-x86_64/release/bin/usdexGenSchema schema.usda build/mySchema
```
````
````{tab-item} Windows
:sync: windows

```bat
.\repo.bat install_usdex --version ${repo_docs_version} --install-schema-dev
set PYTHONPATH=_install\target-deps\jinja2
_install\windows-x86_64\release\bin\usdexGenSchema.cmd schema.usda build\mySchema
```
````
`````
``````

### repo_tools configuration

If you do use `repo_tools` in your project, you can configure `install_usdex` by adding the following to your `repo.toml` along with any tool configuration overrides from the default values:

```
[repo]
extra_tool_paths."++" = [
    "_build/target-deps/usd-exchange/release/dev/tools/repoman/repo_tools.toml",
]

[repo_install_usdex]
enabled = true
```

If you would like to run this process automatically during a build, add it to the post build commands:

```
[repo_build.post_build]
commands = [
    ["$root/repo${shell_ext}", "install_usdex", "-c", "$config"],
]
```

```{eval-rst}
.. repotools-file:: ../tools/repoman/repo_tools.toml
```

```{eval-rst}
.. repotools-confval:: staging_dir
.. repotools-confval:: install_dir
.. repotools-confval:: usd_flavor
.. repotools-confval:: usd_ver
.. repotools-confval:: python_ver
```
