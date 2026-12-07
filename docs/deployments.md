<!-- SPDX-FileCopyrightText: Copyright (c) 2024-2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved. -->
<!-- SPDX-License-Identifier: Apache-2.0 -->

# Deployment Options

While there are certainly a large range of deployment options & styles, the most common cases for OpenUSD Exchange SDK customers fall into a few main categories:

- A Python application, module, or command line interface using [pip-installed wheels](#python-wheels)
- A standalone C++ [Executable](#standalone-executable) application.
- Deployed [in a Container](#docker-containers) (e.g. via [Docker](https://www.docker.com))
- A [plugin or extension](#plugin-to-a-dcc) to an existing Digital Content Creation (DCC) Application.

The sections below briefly discuss each of these options and list some common intricacies. To deploy [schemas of your own](./schema-development.md) with any of these options, see [Schemas](#schemas).

## Python Wheels

**Recommended for Python-only development**

The simplest way to deploy the OpenUSD Exchange SDK is using Python wheels, which handle all dependencies automatically.

This approach is ideal for several common use cases:
- Python-only applications and scripts
- Data processing pipelines
- Prototyping and experimentation
- Web services and APIs
- Jupyter notebooks and data science workflows
- CI/CD automation

### Virtual Environment Deployment

For development and testing:

``````{card}
`````{tab-set}
````{tab-item} Linux
:sync: linux

```bash
# Create and activate virtual environment
python -m venv usdex-env
source usdex-env/bin/activate

# Install the SDK
pip install usd-exchange

# Your application can now import and use the SDK
python -c "import usdex.core; from pxr import Usd; print(usdex.core.version(), Usd.GetVersion())"
```
````
````{tab-item} Windows
:sync: windows

```powershell
# Create and activate virtual environment
python -m venv usdex-env
usdex-env\Scripts\activate

# Install the SDK
pip install usd-exchange

# Your application can now import and use the SDK
python -c "import usdex.core; from pxr import Usd; print(usdex.core.version(), Usd.GetVersion())"
```
````
`````
``````

```{eval-rst}
.. important::
  Ensure the OpenUSD libraries and plugins from ``usd-exchange`` are the **only** OpenUSD binaries configured in the virtual environment.

  If ``usd-core`` is in your venv, you will have conflicting copies of the OpenUSD binaries configured.

  To repair, ``pip uninstall usd-core`` and ``pip install --force-reinstall usd-exchange==<version>``, pinned to the version you installed. Without a version, pip installs the latest release instead.
```

### Production Deployment

For production environments, pin specific versions:

```bash
# requirements.txt
usd-exchange==${repo_docs_version}
```

```bash
# Install exact versions
pip install -r requirements.txt
```

```{important}
  Each OpenUSD Exchange SDK release supports many OpenUSD versions and python versions. When using wheels, the python version is automatically determined based on the interpreter. However, the version of OpenUSD is currently locked in the python wheels. If you need to control OpenUSD version use the [install_usdex CLI](./devtools.md#install_usdex) instead of the python wheels.
```

### Container Deployment with Wheels

See the [docker section](#docker-containers) for container deployment with Python wheels.

## Standalone Executable

The most common use case for OpenUSD Exchange integrated standalone applications is for a headless data converter executable. Another common use case is for unit testing (and integration testing). Often, we write tests as standalone executables. Each of these apps must be able to bootstrap OpenUSD and OpenUSD Exchange libraries.

If your application can dynamically load C++ libraries, you should be able to use the prebuilt binaries from [`install_usdex`](./devtools.md#install_usdex) directly.

See our [example runtime file layouts](./runtime-requirements.md#example-runtime-file-layouts) for a listing of dynamic libraries, python modules, and OpenUSD Plugins (`plugInfo.json`) that you will need to distribute along with your executable program. You will need to ensure that the dynamic libraries are on the appropriate system path.

If you need command line arguments for your program, we recommend using [cxxopts](https://github.com/jarro2783/cxxopts), which is a header-only C++ command line option parser. The headers are available in the `--staging-dir` when you use [`install_usdex`](./devtools.md#install_usdex).

You can see many examples of standalone executables in the [OpenUSD Exchange Samples](https://github.com/NVIDIA-Omniverse/usd-exchange-samples).

## Docker Containers

When integrating OpenUSD Exchange libraries and modules into a microservice or other containerized process, you will likely want to install from within your `Dockerfile`. The easiest way to use the OpenUSD Exchange SDK in a dockerfile is with the Python wheels.

Below is an example `Dockerfile` for a microservice that uses the [`usdex.core`](./python-usdex-core.rst) python module:

```dockerfile
FROM python:3.12-slim

# Install Python dependencies
RUN python3 -m venv usdex-env && \
    . usdex-env/bin/activate && \
    pip install usd-exchange

CMD ["usdex-env/bin/python3", "-c", "import pxr.Usd, usdex.core; print(f'OpenUSD: {pxr.Usd.GetVersion()}\\nOpenUSD Exchange: {usdex.core.version()}')"]
```

Build and run with these commands:
```bash
docker build -t usdex_image .
docker run usdex_image
```

Output:
```
OpenUSD: (0, 26, 8)
OpenUSD Exchange: ${repo_docs_version}
```

```{eval-rst}
.. note::
  The example above is a specific base image with Python 3.12, but neither of these are strict requirements. The precompiled OpenUSD Exchange SDK binaries are ``manylinux_2_34`` compatible and available for multiple python versions.
```

```{eval-rst}
.. important::
  Ensure the OpenUSD libraries and plugins from ``usd-exchange`` are the **only** OpenUSD binaries configured in the container.

  If ``usd-core`` is in your container, you will have conflicting copies of the OpenUSD binaries configured.

  To repair, ``pip uninstall usd-core`` and ``pip install --force-reinstall usd-exchange==<version>``, pinned to the version you installed. Without a version, pip installs the latest release instead.
```

## Plugin to a DCC

This approach generally takes the form of a dynamic library and/or python module that is loaded into the DCC via a native plugin mechanism. Sometimes, they can be built into the DCC directly, if a single 3rd Party is developing both the DCC and integrating OpenUSD Exchange libraries and modules. For the purposes of this article we will consider both as "Plugins".

When integrating OpenUSD Exchange libraries and modules into an existing DCC Application, making your own library that links `usdex_core` (or module that imports `usdex.core`) is recommended.

See our [example runtime file layouts](./runtime-requirements.md#example-runtime-file-layouts) for a listing of dynamic libraries, python modules, and OpenUSD Plugins (`plugInfo.json`) that you will need to distribute along with your DCC Plugin.

You will also need to determine a few important details about your target DCC:

### Does it provide its own OpenUSD runtime?

If it does, you will likely want to match the exact OpenUSD binaries. You _might_ be able to use the prebuilt binaries from [`install_usdex`](./devtools.md#install_usdex) if they were built with compatible [dependencies and options](https://github.com/PixarAnimationStudios/OpenUSD/blob/release/BUILDING.md).

However, the more likely outcome is that you should re-compile the OpenUSD Exchange SDK from source code, making sure to compile & link against your application's USD distribution.

Once you have a USD distro assembled, build the OpenUSD Exchange SDK against it. The SDK is a single, standard CMake project. Building it needs CMake 3.21 or newer, as does a project that consumes it through `find_package(usdex)`. [WebAssembly](#webassembly) builds need a newer CMake. Point it at your USD distro via `USDEX_USD_ROOT`. Because some OpenUSD public headers inline TBB symbols, oneTBB must also be discoverable. Put oneTBB on `CMAKE_PREFIX_PATH` (the SDK calls `find_package(TBB)`) or pass `USDEX_TBB_ROOT`. Pass `USDEX_MATERIALX_ROOT` for a separate MaterialX distribution. For Python bindings, select the Python version that matches OpenUSD and make its development installation discoverable. Also provide the pybind11 headers. The following example uses explicit roots for OpenUSD, TBB, MaterialX, and pybind11. It uses `CMAKE_PREFIX_PATH` for Python:

``````{card}
`````{tab-set}
````{tab-item} Linux
:sync: linux

```bash
git clone https://github.com/NVIDIA-Omniverse/usd-exchange.git
cd usd-exchange
cmake -S . -B build \
  -DCMAKE_PREFIX_PATH=/path/to/your/python \
  -DUSDEX_USD_ROOT=/path/to/your/usd \
  -DUSDEX_TBB_ROOT=/path/to/your/tbb \
  -DUSDEX_MATERIALX_ROOT=/path/to/your/materialx \
  -DUSDEX_PYTHON_VERSION=3.12 \
  -DUSDEX_PYBIND11_INCLUDE_DIR=/path/to/pybind11/include
cmake --build build --config Release
```
````
````{tab-item} Windows
:sync: windows

```bat
git clone https://github.com/NVIDIA-Omniverse/usd-exchange.git
cd usd-exchange
cmake -S . -B build ^
  -DCMAKE_PREFIX_PATH=C:\path\to\your\python ^
  -DUSDEX_USD_ROOT=C:\path\to\your\usd ^
  -DUSDEX_TBB_ROOT=C:\path\to\your\tbb ^
  -DUSDEX_MATERIALX_ROOT=C:\path\to\your\materialx ^
  -DUSDEX_PYTHON_VERSION=3.12 ^
  -DUSDEX_PYBIND11_INCLUDE_DIR=C:\path\to\pybind11\include
cmake --build build --config Release
```
````
`````
``````

The build tree contains generator-specific compiler outputs. Run `cmake --install build --prefix <dir>` to assemble
the relocatable SDK tree that your own project should consume, including `include/`, `lib/`, `bin/`, and the Python modules, which go to the interpreter's site-packages layout (for example `Lib/site-packages` on Windows) unless `USDEX_INSTALL_PYTHONDIR` names another directory.

The installed tree holds only the SDK, not the OpenUSD, oneTBB, and MaterialX runtime it was built against. The Python modules find the SDK's own libraries themselves. To import them, add them and OpenUSD's Python modules to `PYTHONPATH`, and make that runtime's libraries findable: on Windows, put their directories on `PATH` or `PXR_USD_WINDOWS_DLL_PATH`, which the modules search as OpenUSD's own modules do, and elsewhere use the system's library search path, such as `LD_LIBRARY_PATH`.

Consume the installed tree through `find_package(usdex)`. Link the imported targets, then list each OpenUSD module that the application calls directly:

```cmake
find_package(usdex REQUIRED)
add_executable(my_app main.cpp)
target_link_libraries(my_app PRIVATE usdex::core usdex::rtx)
usdex_target_link_usd(my_app arch gf sdf tf usd usdGeom)
```

Add the installed SDK to `CMAKE_PREFIX_PATH`. Provide the dependencies required by the OpenUSD distribution.

A version may be requested, as in `find_package(usdex 3.1 REQUIRED)`. The package accepts any release at or above the request that shares its major version, matching the guarantee that the C++ API and the imported target names are stable within a major. A version request says nothing about which OpenUSD or Python the package was built against; those are recorded separately and described below.

A Python-enabled OpenUSD distribution requires `Python.h`, because its public headers reach it through `VtValue`. The SDK detects this from the distribution itself and its imported targets supply the Python include path, whether or not the SDK ships bindings. Those headers also reference OpenUSD's Python library (`usd_python`) from every source file that includes them, so `usdex::core` and `usdex::rtx` link it, and executables also link the Python runtime library, even when your code calls no OpenUSD API. Extension modules receive the include path without the runtime library, which they resolve from the interpreter that loads them.

Set `USDEX_PYTHON_ROOT` to a Python development installation, or a virtual environment created from one, when the matching one is not already discoverable, or to override which one the SDK finds. The SDK package records the Python major and minor version it was built with and requires that exact version. A project that calls `find_package(Python3)` before `find_package(usdex)` must select that version itself, because `USDEX_PYTHON_ROOT` cannot change a Python that is already found. A project that uses `find_package(Python)` instead has its interpreter reused when `Python_EXECUTABLE` is set and its version matches; otherwise, set `Python3_EXECUTABLE` to the same interpreter.

The OpenUSD Exchange Samples provide a complete [CMake project](https://github.com/NVIDIA-Omniverse/usd-exchange-samples/blob/main/CMakeLists.txt). The [Linux](https://github.com/NVIDIA-Omniverse/usd-exchange-samples/blob/main/build.sh) and [Windows](https://github.com/NVIDIA-Omniverse/usd-exchange-samples/blob/main/build.bat) scripts show the dependency roots and configure commands.

`usdex::core` / `usdex::rtx` propagate the OpenUSD include paths and the C++ compatibility settings (language standard, ABI, and platform defines) required to compile against the SDK's public headers. Only call `usdex_target_link_usd(my_app <modules...>)` for the OpenUSD modules your own code calls directly (e.g. `arch gf sdf tf usd usdGeom`). The SDK's build-time hygiene (strict warnings, hidden visibility) is *not* imposed on your project.

The package also provides the OpenUSD runtime it located as imported targets, so a project that stages or installs that runtime does not have to find each library again:

- `usdex::usd::<library>` for every OpenUSD library, such as `usdex::usd::tf`, or `usdex::usd::usd_ms` for a monolithic build
- `usdex::tbb` for oneTBB, with a Debug location when the debug library is present
- `usdex::materialx::<library>` for every MaterialX library, such as `usdex::materialx::MaterialXCore`

Each target records the library's file (`IMPORTED_LOCATION`), its import library on Windows (`IMPORTED_IMPLIB`), and on Linux and macOS the name the loader knows it by (`IMPORTED_SONAME`), so generator expressions such as `$<TARGET_FILE:usdex::usd::tf>` work, as does `$<TARGET_SONAME_FILE_NAME:usdex::tbb>` on Linux and macOS. Windows DLLs have no SONAME, so CMake rejects that expression there. `usdex_target_link_usd` links through these targets. Every OpenUSD target carries `usdex::tbb`, plus the MaterialX libraries it links, such as `usdex::usd::usdMtlx` or the monolithic `usdex::usd::usd_ms`. When oneTBB comes from `USDEX_TBB_ROOT`, `usdex::tbb` carries a `TBB_USE_DEBUG` that agrees with the library it links. On Windows it also carries `__TBB_NO_IMPLICIT_LINKAGE=1`, since it links its import library explicitly. A Debug build can therefore link release OpenUSD and oneTBB, for example to share the OpenUSD that a release `usd-exchange` wheel loads in-process. On Windows that build must also use the release C runtime (`/MD`, for example with `CMAKE_MSVC_RUNTIME_LIBRARY=MultiThreadedDLL`), because the debug runtime (`/MDd`) isn't compatible with the release DLLs.

When oneTBB comes from `find_package(TBB)` rather than `USDEX_TBB_ROOT`, `usdex::tbb` links that `TBB::tbb`, which carries its own `TBB_USE_DEBUG`. It resolves wherever `TBB::tbb` is visible: everywhere when the SDK's package found it, and otherwise in the directory where your project found oneTBB and the directories below it.

`usdex_get_usd_runtime(<targets> [<plugin-dirs> [<plugin-destinations>]])` returns the runtime: every OpenUSD target, oneTBB, the MaterialX libraries that OpenUSD links, and the OpenUSD plugin directories. It includes the libraries that plugin descriptors name, even when nothing links them. The directories also include MaterialX's data libraries, which hold the node definitions that OpenUSD's MaterialX plugin reads, such as the OpenPBR surface, unless that plugin already contains them. Each directory comes with its destination relative to the directory holding the OpenUSD libraries (`usd`, `../plugin/usd`, and `usd/usdMtlx/resources/libraries` for the MaterialX data libraries), which is where OpenUSD looks for it, so each one can be staged on its own:

```cmake
usdex_get_usd_runtime(usd_runtime usd_plugin_dirs usd_plugin_destinations)
# the OpenUSD libraries load from lib/ on Linux & macOS and from bin/ on Windows
if(WIN32)
    set(usd_library_dir bin)
else()
    set(usd_library_dir lib)
endif()
install(IMPORTED_RUNTIME_ARTIFACTS usdex::core ${usd_runtime} LIBRARY DESTINATION lib RUNTIME DESTINATION bin)
foreach(dir destination IN ZIP_LISTS usd_plugin_dirs usd_plugin_destinations)
    cmake_path(APPEND usd_library_dir "${destination}" OUTPUT_VARIABLE plugin_destination)
    cmake_path(NORMAL_PATH plugin_destination)
    install(DIRECTORY "${dir}/" DESTINATION "${plugin_destination}")
endforeach()
```

The runtime covers OpenUSD, oneTBB, and MaterialX. The optional dependencies of OpenUSD's imaging libraries, such as OpenSubdiv, are not included. Python comes from the application, and so does the C++ standard library: when OpenUSD was built with a newer toolchain than the target system provides, the staged copy also needs the `libstdc++` it was built against.

```{eval-rst}
.. note::
  Besides your USD distro, the default build enables the Python bindings and so needs Python (with development headers/libs) and pybind11. Provide pybind11 the same way you point the build at OpenUSD: pass ``-DUSDEX_PYBIND11_INCLUDE_DIR`` or add it to ``CMAKE_PREFIX_PATH``. Set ``-DUSDEX_PYTHON_VERSION`` to match your USD distro's Python (e.g. ``3.11``), or ``-DUSDEX_BUILD_PYTHON_BINDINGS=OFF`` to build without them. Note that a Python-enabled USD distro still requires Python either way, because its public headers include ``Python.h``; only pybind11 becomes unnecessary. The modules install to the interpreter's site-packages layout under your install prefix; override that with ``-DUSDEX_INSTALL_PYTHONDIR``, which accepts a path relative to the prefix or an absolute one. The C++ test suite is opt-in via ``-DUSDEX_BUILD_TESTS=ON``, as it additionally requires cxxopts and doctest, supplied via ``-DUSDEX_CXXOPTS_INCLUDE_DIR`` / ``-DUSDEX_DOCTEST_INCLUDE_DIR``.
```

If you encounter missing file errors, it likely indicates a difference between your USD distro file layout and the ones NVIDIA produces internally — ``USDEX_USD_ROOT`` must contain ``include/`` (with ``pxr/``) and ``lib/``. Inspect the two folder structures and try to align them.

#### Packaging the SDK for a distribution

By default the SDK finds OpenUSD's libraries by file. The OpenUSD packages NVIDIA ships have no `pxrConfig.cmake`, and the one OpenUSD's own build installs records absolute paths to the Python, MaterialX, and Imath it was built against, so it only works where those still exist. A distribution that ships a complete OpenUSD CMake package, along with every package it depends on, can set `-DUSDEX_USD_USE_PXR_CONFIG=ON` instead. The SDK then finds `pxrConfig.cmake` under `USDEX_USD_ROOT` and links through OpenUSD's exported targets, so any usage requirements those targets carry, such as the distribution's own Python linkage, reach both the SDK and its consumers. Each `usdex::usd::<library>` target wraps OpenUSD's target of the same name, and MaterialX comes from its own package, so the `usdex::materialx::<library>` targets aren't created. The installed SDK package records the choice, so `find_package(usdex)` finds OpenUSD the same way.

These options control what the build installs and how strictly it compiles. Each one defaults to the complete runtime tree that NVIDIA ships:

- `USDEX_WARNINGS_AS_ERRORS` (`ON`) treats compiler warnings as errors in the SDK's own sources. Distributions that build with newer compilers than the SDK is tested with can turn it off, and the warnings are still reported.
- `USDEX_INSTALL_DEV_TOOLS` (`ON`) installs the `dev/tools` that [`install_usdex`](./devtools.md#install_usdex) runs from. They are not part of the `find_package(usdex)` package.
- `USDEX_INSTALL_TESTS` (`ON`) installs `test_usdex_core` to `bin/` when `USDEX_BUILD_TESTS` is `ON`, along with the binaryless schema parity tests, `test_usdex_binaryless` & `test_usdex_codeful`, to `bin/test_usdex_parity` when they're built. They're built when `USDEX_BUILD_SCHEMA_DEV` is `ON` and the Python the bindings build against can import OpenUSD's Python modules & Jinja2 while configuring, which generates their schema, and skipped otherwise, for example when cross compiling. `USDEX_SCHEMA_DEV_PYTHONPATH` adds Python paths to search, and makes a failure to generate an error. The suites are registered with CTest either way, so `ctest --test-dir build -C Release` runs them from the build tree before installing. Pass the configuration you built: multi-config generators, such as Visual Studio on Windows, run no tests without `-C`.
- `USDEX_BUILD_SCHEMA_DEV` (`ON`) builds the `usdex.schema_dev` module, its `usdexGenSchema` launcher, and their tests alongside the Python bindings. They are only needed to develop schemas, so a distribution can turn it off to leave out all of them.
- `USDEX_INSTALL_SCHEMA_DEV_LAUNCHER` (`ON`) installs the `usdexGenSchema` launcher to `bin/` alongside the Python bindings. The launcher sets the Python and library search paths itself. A distribution whose interpreter already finds the `usdex` modules can turn it off and generate its own entry point for `usdex.schema_dev._GenSchema:main`, as the wheel does.

```{eval-rst}
.. note::
  NVIDIA developers building the internal flavor matrix (or source-linking a local USD via ``repo source link``) should use the ``repo build`` workflow described in `CONTRIBUTING.md <https://github.com/NVIDIA-Omniverse/usd-exchange/blob/main/CONTRIBUTING.md#building>`_ instead.
```

### Does it use TBB?

[TBB](https://oneapi-src.github.io/oneTBB) is open source software that OpenUSD requires. While OpenUSD Exchange does not use TBB directly, several critical OpenUSD libraries do link & require it, and some of OpenUSD's public headers directly include inlined tbb symbols.

If your application ships its own TBB, you _might_ be able to use the prebuilt binaries from [`install_usdex`](./devtools.md#install_usdex), it works out more often than not.

However, some applications use an older TBB library that is incompatible. There isn't any great way to detect this, other than to try & see if you hit issues. If you do, you should re-compile OpenUSD against your application's TBB libraries, then re-compile the OpenUSD Exchange SDK from source code, making sure to compile & link against your new USD distribution. It is common to locate TBB via a distinct distro rather than part of the USD distro, so when building the SDK from source you must make it discoverable. In cmake you can use `find_package(TBB)` (assuming your oneTBB distro is on `CMAKE_PREFIX_PATH`) or `USDEX_TBB_ROOT`, as covered in the build steps above.

### Does it provide its own Python runtime?

If you want to use the OpenUSD or OpenUSD Exchange python modules, you will need a python interpreter at runtime. If your application has one natively, you will need to match at least the Python major.minor version to be able to import the precompiled python modules from [`install_usdex`](./devtools.md#install_usdex).

We support a range of python versions, but if yours is unsupported, you will need to re-compile both OpenUSD and the OpenUSD Exchange SDK modules from source code, making sure to compile & link against your application's Python distribution.

```{eval-rst}
.. warning::
  Even if you don't require python in your application, you may still require ``libpython.so/python3.dll`` as the OpenUSD C++ libraries do link python by default unless you are using a flavor of the OpenUSD binaries without the python dependency or have explicitly built OpenUSD without python. See `install_usdex <./devtools.html#install-usdex>`_ if you want to automatically install the necessary python library.
```

## WebAssembly

The OpenUSD Exchange SDK C++ libraries can be compiled to [WebAssembly](https://webassembly.org) with the [Emscripten](https://emscripten.org) toolchain, against an OpenUSD built for WebAssembly (`build_usd.py --build-target wasm`, OpenUSD 26.03 or newer). WebAssembly is not an officially supported platform, and no WebAssembly packages are published.

Use CMake 4.2 or newer, to build the SDK and every project that links it. An executable that links the SDK links each OpenUSD archive whole as well as normally, which CMake only accepts from 4.2.

Build on a Linux or macOS host. Windows hosts are not supported: OpenUSD's exported targets give every executable one `--embed-file` option per plugin resource, about 380 of them, and the resulting link command exceeds the Windows command-line length limit.

`usdex::core` links `usdMtlx`, so OpenUSD must be built with MaterialX support. `build_usd.py` can't build MaterialX for WebAssembly and disables that support, so build MaterialX with Emscripten first, as static libraries, and install it to the prefix you'll install OpenUSD to:

```bash
emcmake cmake -S MaterialX -B build-materialx \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_INSTALL_PREFIX=/path/to/your/usd-wasm \
  -DMATERIALX_BUILD_SHARED_LIBS=OFF \
  -DMATERIALX_BUILD_PYTHON=OFF \
  -DMATERIALX_BUILD_RENDER=OFF \
  -DMATERIALX_BUILD_TESTS=OFF \
  "-DCMAKE_C_FLAGS=-pthread -fexceptions" \
  "-DCMAKE_CXX_FLAGS=-pthread -fexceptions"
cmake --build build-materialx
cmake --install build-materialx
```

Leave MaterialX's shader generators enabled, as they are by default. Without them, MaterialX doesn't install the standard library that its CMake package and `usdMtlx` require ([MaterialX#3101](https://github.com/AcademySoftwareFoundation/MaterialX/issues/3101)). MaterialX 1.39.5 and older also look for X11 under Emscripten, which fails, so remove the `find_dependency(X11 ...)` call from the installed `lib/cmake/MaterialX/MaterialXConfig.cmake` ([MaterialX#2986](https://github.com/AcademySoftwareFoundation/MaterialX/issues/2986), fixed in 1.39.6).

Then build OpenUSD into the same prefix, enabling MaterialX support. Pass the install directory before `--build-args`, which would otherwise take it as another argument:

```bash
python3 build_scripts/build_usd.py /path/to/your/usd-wasm --build-target wasm \
  --build-args USD,"-DPXR_ENABLE_MATERIALX_SUPPORT=ON -DMaterialX_DIR=/path/to/your/usd-wasm/lib/cmake/MaterialX"
```

Configure the SDK with `emcmake` and point `USDEX_USD_ROOT` at the WebAssembly OpenUSD install:

```bash
emcmake cmake -S . -B build-wasm \
  -DUSDEX_USD_ROOT=/path/to/your/usd-wasm
cmake --build build-wasm --config Release
cmake --install build-wasm --prefix /path/to/usdex-wasm
```

When targeting WebAssembly:

- `usdex::core` and `usdex::rtx` are static libraries, as OpenUSD itself is.
- Python bindings are not built.
- OpenUSD is found through its own CMake package under `USDEX_USD_ROOT`, rather than by library path, because only its exported targets carry the `--embed-file` options that place each `plugInfo.json` and plugin resource in the module's virtual filesystem. Its dependencies (oneTBB, and MaterialX for `usdMtlx`) must be found beneath that root as well.
- Everything compiled and linked against the SDK uses `-fexceptions` and `-pthread`, matching OpenUSD's WebAssembly build. Emscripten requires both settings to agree at compile and link time; a module linked without `-pthread` runs OpenUSD's threaded code on a single thread. `usdex::core` / `usdex::rtx` propagate both.
- Every executable must call `usdex_target_link_usd`, which links each OpenUSD archive whole. Otherwise the linker discards the registry functions that register OpenUSD's schemas, file formats, and plugins, since nothing references them directly.
- Every executable needs more memory than Emscripten's default 16 MiB, or it aborts with `Cannot enlarge memory arrays` before it opens a stage. Link it with `-sALLOW_MEMORY_GROWTH=1`, which lets the module's memory grow with the stages it opens. With threads, Emscripten warns that it may slow memory access from JavaScript; it does not affect the compiled code.

```cmake
find_package(usdex REQUIRED)
add_executable(my_app main.cpp)
target_link_libraries(my_app PRIVATE usdex::core)
usdex_target_link_usd(my_app gf sdf tf usd usdGeom)
target_link_options(my_app PRIVATE
    "SHELL:-sENVIRONMENT=node"
    "SHELL:-sALLOW_MEMORY_GROWTH=1"
)
```

Emscripten's toolchain only searches for CMake packages beneath its own sysroot, so `CMAKE_PREFIX_PATH` doesn't find the installed SDK. Configure your project with `usdex_DIR` instead, and with the same `USDEX_USD_ROOT` the SDK was built against. Set a build type too: without one, Emscripten links unoptimized code with debug checks, which in a browser logs thread pool errors:

```bash
emcmake cmake -S . -B build-wasm \
  -DCMAKE_BUILD_TYPE=Release \
  -Dusdex_DIR=/path/to/usdex-wasm/lib/cmake/usdex \
  -DUSDEX_USD_ROOT=/path/to/your/usd-wasm
```

The `test_usdex_core` suite (`-DUSDEX_BUILD_TESTS=ON`) runs under the Emscripten SDK's Node.js: `node test_usdex_core.js`.

### Running in a browser

A module built against the SDK uses threads, which in a browser run as Web Workers sharing the module's memory. That memory is only available on a [cross-origin isolated](https://developer.mozilla.org/en-US/docs/Web/API/Window/crossOriginIsolated) page, so serve the page with these response headers:

```
Cross-Origin-Opener-Policy: same-origin
Cross-Origin-Embedder-Policy: require-corp
```

Without them, the module may still load, but it aborts with a bare `RuntimeError: Aborted()` the first time OpenUSD starts a thread. Under `require-corp`, every cross-origin resource the page loads, such as a script from a CDN, must allow it with CORS or a `Cross-Origin-Resource-Policy` header.

Link the application for the browser, including `worker` so the threads can start:

```cmake
target_link_options(my_app PRIVATE
    "SHELL:-sENVIRONMENT=web,worker"
    "SHELL:-sALLOW_MEMORY_GROWTH=1"
)
```

OpenUSD dispatches work through oneTBB, which starts worker threads as it needs them and never blocks the main thread waiting for one, so it does not require threads to exist in advance. A browser only starts a new thread after the main thread returns to its event loop. Application code that blocks the main thread waiting on a thread it just created, for example by joining it, hangs. Either create those threads in advance, with `-sPTHREAD_POOL_SIZE` (which accepts an expression such as `navigator.hardwareConcurrency`), or run that code off the main thread.

Files the SDK reads and writes live in Emscripten's in-memory virtual filesystem. Use Emscripten's `FS` API to move data in and out of it from JavaScript, or an `ArResolver` that fetches assets over HTTP, as in OpenUSD's `wasmFetchResolver` example.

## Schemas

If your data uses schemas of your own, every application that reads or writes it must register their OpenUSD plugins. How you ship them depends on whether they are codeless or codeful. See [Developing Schemas](./schema-development.md) to create them.

### Codeless Schemas

A codeless schema is data: its `plugInfo.json` and `generatedSchema.usda`. The same files work with every OpenUSD runtime that supports the schemas they build on, so you can ship them with any of the deployment options above:

- **Python packages** can include them as package data, and register them with `Plug.Registry().RegisterPlugins()` before using any stage. A package of its own lets several applications share the schema and version it independently.
- **Native applications and DCC plugins** can install them beside their other resources and register them at startup, or list their directories in the `PXR_PLUGINPATH_NAME` environment variable.
- **Containers** can copy them into the image and set `PXR_PLUGINPATH_NAME` in its environment.

Only the generated files are needed at runtime, so neither the `schema.usda`, `usdexGenSchema`, nor Jinja2 need to be deployed.

### Binaryless Schemas

A [binaryless schema](./schema-development.md#binaryless-schemas) has a codeless plugin, which you deploy with the options above. In addition, Python applications need its generated Python package, and C++ applications need its generated headers when they compile, so there's still nothing to build for each runtime.

### Codeful Schemas

A codeful schema is a compiled library, with Python bindings, alongside its `plugInfo.json` and `generatedSchema.usda`. Like the OpenUSD Exchange SDK itself, it must be compiled against the exact OpenUSD build, Python version, and platform of each runtime that loads it. See [Does it provide its own OpenUSD runtime?](#does-it-provide-its-own-openusd-runtime) and [Does it provide its own Python runtime?](#does-it-provide-its-own-python-runtime), which apply equally to codeful schemas.

Prefer codeless or binaryless schemas unless your schema needs custom C++ behavior, as they avoid building & shipping a schema library for each runtime.
