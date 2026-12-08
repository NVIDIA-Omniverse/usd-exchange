# SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
#
# The single CMake project for the OpenUSD Exchange SDK. The same file is used by external customers
# (building the default flavor against their own USD via CMAKE_PREFIX_PATH/USDEX_USD_ROOT) and by the
# internal flavor-matrix driver (which only varies the inputs: USD prefix, Python version, ABI).
# Both assemble the runtime tree with `cmake --install --prefix <dir>`.

cmake_minimum_required(VERSION 3.21)
project(usdex CXX)

list(PREPEND CMAKE_MODULE_PATH "${CMAKE_CURRENT_SOURCE_DIR}/cmake")

set(CMAKE_EXPORT_COMPILE_COMMANDS ON)
set(CMAKE_POSITION_INDEPENDENT_CODE ON)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
if(NOT CMAKE_BUILD_TYPE AND NOT CMAKE_CONFIGURATION_TYPES)
    set(CMAKE_BUILD_TYPE Release CACHE STRING "Build configuration" FORCE)
endif()

# must precede USDEX_WITH_PYTHON_INT below, which reads USDEX_USD_WITH_PYTHON
include(UsdexUSD)

# Whether OpenUSD itself has Python is the separate USDEX_USD_WITH_PYTHON: a Python-enabled OpenUSD still
# requires the Python development files here even with the bindings off.
option(USDEX_BUILD_PYTHON_BINDINGS "Build the OpenUSD Exchange SDK Python bindings" ON)
if(EMSCRIPTEN AND USDEX_BUILD_PYTHON_BINDINGS)
    message(STATUS "usdex: Setting USDEX_BUILD_PYTHON_BINDINGS=OFF because Python bindings are not supported when targeting WebAssembly")
    set(USDEX_BUILD_PYTHON_BINDINGS OFF CACHE BOOL "Build the OpenUSD Exchange SDK Python bindings" FORCE)
endif()
# Pins the ABI for the bindings. With the bindings off the version is unconstrained, because only the
# OpenUSD distribution knows which Python it was built against.
set(USDEX_PYTHON_VERSION "3.12" CACHE STRING "Python version for the bindings")
# Relative to the install prefix, or absolute. Left empty here & defaulted to the interpreter's site-packages
# once one is found, so that installing into a prefix makes the modules importable from it.
set(USDEX_INSTALL_PYTHONDIR "" CACHE STRING "Install location for the usdex Python modules")

# OFF by default so a build doesn't require the test-only cxxopts + doctest headers.
option(USDEX_BUILD_TESTS "Build the OpenUSD Exchange SDK C++ tests (requires cxxopts + doctest)" OFF)

# Packaging controls. The defaults produce the complete NVIDIA runtime tree; distributions that supply their own
# runtime dependencies, compilers, and launchers can turn these off.
option(USDEX_WARNINGS_AS_ERRORS "Treat compiler warnings as errors when building the OpenUSD Exchange SDK" ON)
option(USDEX_INSTALL_TESTS "Install the C++ test executables when USDEX_BUILD_TESTS is ON" ON)
option(USDEX_INSTALL_DEV_TOOLS "Install the dev/tools used to run install_usdex" ON)
option(USDEX_BUILD_SCHEMA_DEV "Build the usdex.schema_dev Python module, its usdexGenSchema launcher & their tests with the Python bindings" ON)
option(USDEX_INSTALL_SCHEMA_DEV_LAUNCHER "Install the usdexGenSchema launcher with the Python bindings" ON)

# ---------------------------------------------------------------------------- generated headers (Version.h / Feature.h / version.rc)
# These are #included by the C++ sources (and the Windows VERSIONINFO resource). It is recommended to provide an
# exact -DUSDEX_VERSION_STRING / -DUSDEX_BUILD_STRING (with build number + git sha) for local builds; If none is provided, it will be
# derived from the top CHANGELOG.md heading.
# the cache entries are declared before the fallbacks fill them, because setting an existing cache variable
# drops the normal variable of the same name, which would discard whatever the fallback had just derived
set(USDEX_VERSION_STRING "" CACHE STRING "OpenUSD Exchange SDK version string (e.g. 3.0.0-dev)")
set(USDEX_BUILD_STRING "" CACHE STRING "OpenUSD Exchange SDK unique build string")
set(USDEX_COMPANY_NAME "" CACHE STRING "Company name embedded in the Windows VERSIONINFO resource")
if(NOT USDEX_VERSION_STRING)
    file(STRINGS "${CMAKE_CURRENT_SOURCE_DIR}/CHANGELOG.md" _usdex_changelog_head LIMIT_COUNT 1)
    string(REGEX REPLACE "^#[ \t]*" "" _usdex_changelog_version "${_usdex_changelog_head}")
    set(USDEX_VERSION_STRING "${_usdex_changelog_version}" CACHE STRING "" FORCE)
endif()
if(NOT USDEX_BUILD_STRING)
    set(USDEX_BUILD_STRING "${USDEX_VERSION_STRING}" CACHE STRING "" FORCE)
endif()
string(REGEX MATCH "^([0-9]+)\\.([0-9]+)\\.([0-9]+)" _usdex_version_match "${USDEX_VERSION_STRING}")
if(NOT _usdex_version_match)
    # otherwise this surfaces much later, as a Windows resource compiler error about the generated version.rc
    message(FATAL_ERROR "USDEX_VERSION_STRING '${USDEX_VERSION_STRING}' must begin with <major>.<minor>.<patch>")
endif()
set(USDEX_VERSION_MAJOR "${CMAKE_MATCH_1}")
set(USDEX_VERSION_MINOR "${CMAKE_MATCH_2}")
set(USDEX_VERSION_PATCH "${CMAKE_MATCH_3}")
# withPython() reports the runtime libpython requirement, which comes from OpenUSD, not from the bindings
if(USDEX_USD_WITH_PYTHON)
    set(USDEX_WITH_PYTHON_INT 1)
else()
    set(USDEX_WITH_PYTHON_INT 0)
endif()
configure_file("${CMAKE_CURRENT_SOURCE_DIR}/cmake/Version.h.in" "${CMAKE_CURRENT_SOURCE_DIR}/include/usdex/core/Version.h" @ONLY)
configure_file("${CMAKE_CURRENT_SOURCE_DIR}/cmake/Feature.h.in" "${CMAKE_CURRENT_SOURCE_DIR}/include/usdex/core/Feature.h" @ONLY)
if(WIN32)
    # generate + compile the VERSIONINFO resource so the DLLs carry file/product version, company, and copyright
    enable_language(RC)
    configure_file("${CMAKE_CURRENT_SOURCE_DIR}/cmake/version.rc.in" "${CMAKE_CURRENT_SOURCE_DIR}/version.rc" @ONLY)
endif()

include(GNUInstallDirs)  # early: CMAKE_INSTALL_LIBDIR/BINDIR feed the rpaths + install rules below

# bake $ORIGIN-relative rpaths (not CMake's default absolute build rpath) so the package is relocatable; the
# default suits libs beside their USD siblings, per-target overrides below handle bin/ and the python/ bindings
set(CMAKE_BUILD_WITH_INSTALL_RPATH ON)
# the loader-relative rpath token differs: $ORIGIN on ELF, @loader_path on Mach-O
if(APPLE)
    set(USDEX_RPATH_ORIGIN "@loader_path")
else()
    set(USDEX_RPATH_ORIGIN "$ORIGIN")
endif()
set(CMAKE_INSTALL_RPATH "${USDEX_RPATH_ORIGIN}")

include(UsdexCompilerConfig)

# Compile/link hygiene, applied PRIVATELY to our own targets and never shipped to consumers: strict warnings, hidden visibility, debug symbols
# (GCC/Clang: Debug only; MSVC: separate PDB and parallel compilation), warnings-as-errors, security hardening
# (stack protection + RELRO/BIND_NOW + CFG), release size/section GC, and release symbol stripping. The usage requirements
# consumers inherit are in usdex_build_options.
add_library(usdex_sdk_build_options INTERFACE)
# DEBUG turns on OpenUSD's ARCH_DEV_BUILD checks in its headers, which is fine for our own
# Debug builds but not something to impose on consumers
target_compile_definitions(usdex_sdk_build_options INTERFACE "$<$<CONFIG:Debug>:DEBUG>")
set(_gnu "$<OR:$<CXX_COMPILER_ID:GNU>,$<CXX_COMPILER_ID:Clang>,$<CXX_COMPILER_ID:AppleClang>>")
set(_msvc "$<CXX_COMPILER_ID:MSVC>")
set(_release "$<CONFIG:Release>")
set(_debug "$<CONFIG:Debug>")
set(_x86_64 "$<STREQUAL:${CMAKE_SYSTEM_PROCESSOR},x86_64>")
set(_werror "$<BOOL:${USDEX_WARNINGS_AS_ERRORS}>")
# OpenUSD's diagnostics name the source file they come from, so trim the checkout's path from __FILE__, leaving a path relative
# to the repository rather than the build machine's. MSVC's option takes the native path, with its trailing separator.
file(TO_NATIVE_PATH "${PROJECT_SOURCE_DIR}/" _usdex_source_prefix)
target_compile_options(usdex_sdk_build_options INTERFACE
    "$<${_gnu}:-fmacro-prefix-map=${PROJECT_SOURCE_DIR}/=>"
    "$<${_msvc}:/d1trimfile:${_usdex_source_prefix}>"
)
target_compile_options(usdex_sdk_build_options INTERFACE
    # Clang's -Wconversion includes -Wsign-conversion but GCC's does not for C++, so name it for GCC builds too
    "$<${_gnu}:-fdiagnostics-color;-Wall;-Wextra;-Wvla;-Wshadow;-Wundef;-Wconversion;-Wsign-conversion;-fstack-protector-strong>"
    "$<$<AND:${_gnu},${_werror}>:-Werror>"
    "$<${_gnu}:-fvisibility=hidden>"
    # Apple's arm64 libc++ compares a hidden type's RTTI by address against a default-visibility copy, so the hidden copy
    # of an OpenUSD type made here (e.g. the SdfSpecifier inside a VtValue) never matches the one in OpenUSD, which builds
    # with default visibility, and OpenUSD reads the value as the wrong type (prim specifiers come back as `over`).
    # Keep types (and so their RTTI) at default visibility while functions stay hidden. The flag is cc1-only, hence -Xclang.
    "$<$<AND:$<CXX_COMPILER_ID:AppleClang,Clang>,$<PLATFORM_ID:Darwin>>:SHELL:-Xclang -ftype-visibility=default>"
    "$<$<AND:${_gnu},${_debug}>:-g>"
    # Clang implements stack clash protection for ELF targets only, and rejects the flag as unused when targeting Mach-O
    "$<$<AND:${_gnu},${_x86_64},$<NOT:$<PLATFORM_ID:Darwin>>>:-fstack-clash-protection>"
    "$<${_msvc}:/W4;/Zi;/MP;/guard:cf>"
    "$<$<AND:${_msvc},${_werror}>:/WX>"
)
if(APPLE)
    # ld64 has no RELRO/BIND_NOW, -O1 or --gc-sections, and -s is obsolete; -dead_strip is its section GC
    target_link_options(usdex_sdk_build_options INTERFACE "$<${_release}:-Wl,-dead_strip>")
elseif(EMSCRIPTEN)
    # wasm-ld has no RELRO/BIND_NOW, and emcc's own optimization levels already garbage collect & strip
else()
    target_link_options(usdex_sdk_build_options INTERFACE
        "$<${_gnu}:-Wl,-z,relro;-Wl,-z,now>"
        "$<$<AND:${_gnu},${_release}>:-Wl,-O1;-Wl,--gc-sections;-Wl,-s>"
        "$<${_msvc}:/guard:cf>"
    )
endif()

if(USDEX_BUILD_PYTHON_BINDINGS)
    usdex_find_python(${USDEX_PYTHON_VERSION} Interpreter)
    if(NOT USDEX_PYBIND11_INCLUDE_DIR)
        find_path(USDEX_PYBIND11_INCLUDE_DIR pybind11/pybind11.h)
    endif()
    if(NOT USDEX_PYBIND11_INCLUDE_DIR)
        message(FATAL_ERROR "pybind11 headers not found. Set -DUSDEX_PYBIND11_INCLUDE_DIR=<dir> or add pybind11 to CMAKE_PREFIX_PATH (or configure without Python bindings via -DUSDEX_BUILD_PYTHON_BINDINGS=OFF).")
    endif()
    if(NOT USDEX_INSTALL_PYTHONDIR)
        # site-packages as the interpreter lays it out, but under our own prefix rather than the interpreter's
        if(WIN32)
            set(_usdex_pythondir "Lib/site-packages")
        else()
            set(_usdex_pythondir "lib/python${Python3_VERSION_MAJOR}.${Python3_VERSION_MINOR}/site-packages")
        endif()
        set(USDEX_INSTALL_PYTHONDIR "${_usdex_pythondir}" CACHE STRING "" FORCE)
    endif()
    # a native Windows path would otherwise write backslash escapes into the install scripts
    file(TO_CMAKE_PATH "${USDEX_INSTALL_PYTHONDIR}" USDEX_INSTALL_PYTHONDIR)
elseif(USDEX_USD_WITH_PYTHON)
    # found here rather than on demand in usdex_target_link_usd() so the version lands in this scope for the package config
    usdex_find_python("")
endif()

include(UsdexPythonModule)

# WebAssembly has no shared libraries in OpenUSD's toolchain: OpenUSD itself builds static archives there, and so do we
if(EMSCRIPTEN)
    set(USDEX_LIBRARY_TYPE STATIC)
else()
    set(USDEX_LIBRARY_TYPE SHARED)
endif()
# The build-only interface targets are wrapped in BUILD_INTERFACE: a static library exports its private dependencies
# as link-only requirements, which these must not become (consumers get their own from find_package(usdex)).
set(USDEX_PRIVATE_BUILD_TARGETS "$<BUILD_INTERFACE:usdex_build_options>" "$<BUILD_INTERFACE:usdex_sdk_build_options>" "$<BUILD_INTERFACE:usdex_usd_headers>")

# ---------------------------------------------------------------------------- usdex_core
file(GLOB USDEX_CORE_SOURCES CONFIGURE_DEPENDS source/core/library/*.cpp)
add_library(usdex_core ${USDEX_LIBRARY_TYPE} ${USDEX_CORE_SOURCES})
target_include_directories(usdex_core PUBLIC "$<BUILD_INTERFACE:${CMAKE_SOURCE_DIR}/include>" "$<INSTALL_INTERFACE:include>")
target_link_libraries(usdex_core PRIVATE ${USDEX_PRIVATE_BUILD_TARGETS})
usdex_target_link_usd(usdex_core ar arch gf kind pcp plug sdf tf ts usd usdGeom usdLux usdMtlx usdPhysics usdShade usdUI usdUtils vt work)

# ---------------------------------------------------------------------------- usdex_rtx
file(GLOB USDEX_RTX_SOURCES CONFIGURE_DEPENDS source/rtx/library/*.cpp)
add_library(usdex_rtx ${USDEX_LIBRARY_TYPE} ${USDEX_RTX_SOURCES})
target_include_directories(usdex_rtx PUBLIC "$<BUILD_INTERFACE:${CMAKE_SOURCE_DIR}/include>" "$<INSTALL_INTERFACE:include>")
target_link_libraries(usdex_rtx PRIVATE ${USDEX_PRIVATE_BUILD_TARGETS} usdex_core)
usdex_target_link_usd(usdex_rtx arch gf sdf tf usd usdGeom usdShade usdUtils vt)

# embed the Windows VERSIONINFO resource (generated above) into both DLLs
if(WIN32)
    target_sources(usdex_core PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}/version.rc")
    target_sources(usdex_rtx PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}/version.rc")
endif()

# ---------------------------------------------------------------------------- python bindings
if(USDEX_BUILD_PYTHON_BINDINGS)
    file(GLOB USDEX_CORE_BINDINGS CONFIGURE_DEPENDS source/core/python/bindings/*.cpp)
    file(GLOB USDEX_CORE_PY CONFIGURE_DEPENDS source/core/python/*.py)
    usdex_add_python_module(usdex_core_python
        MODULE_NAME usdex_core SUBDIR core
        SOURCES ${USDEX_CORE_BINDINGS} PY_SOURCES ${USDEX_CORE_PY}
        LINK usdex_core
        USD_LIBS gf sdf tf usd usdGeom usdLux usdPhysics usdShade vt
    )

    file(GLOB USDEX_RTX_BINDINGS CONFIGURE_DEPENDS source/rtx/python/bindings/*.cpp)
    file(GLOB USDEX_RTX_PY CONFIGURE_DEPENDS source/rtx/python/*.py)
    usdex_add_python_module(usdex_rtx_python
        MODULE_NAME usdex_rtx SUBDIR rtx
        SOURCES ${USDEX_RTX_BINDINGS} PY_SOURCES ${USDEX_RTX_PY}
        LINK usdex_rtx usdex_core
        USD_LIBS gf sdf tf usd usdShade vt
    )

    # pure-python usdex.test module (no compiled component)
    file(GLOB USDEX_TEST_PY CONFIGURE_DEPENDS source/test/python/*.py)
    install(FILES ${USDEX_TEST_PY} DESTINATION ${USDEX_INSTALL_PYTHONDIR}/usdex/test)
endif()

if(USDEX_BUILD_PYTHON_BINDINGS AND USDEX_BUILD_SCHEMA_DEV)
    # pure-python usdex.schema_dev module (no compiled component)
    file(GLOB USDEX_SCHEMA_DEV_PY CONFIGURE_DEPENDS source/schema_dev/python/*.py)
    install(FILES ${USDEX_SCHEMA_DEV_PY} DESTINATION ${USDEX_INSTALL_PYTHONDIR}/usdex/schema_dev)
    install(DIRECTORY source/schema_dev/python/binarylessTemplates DESTINATION ${USDEX_INSTALL_PYTHONDIR}/usdex/schema_dev)

    # the usdexGenSchema launcher for native runtimes; the wheel generates its own from [project.scripts], as can any
    # distribution that puts the python modules on its interpreter's path (usdex.schema_dev._GenSchema:main)
    # `cmake --install --prefix` can relocate the install, so relative dirs are resolved from the launcher at runtime
    if(USDEX_INSTALL_SCHEMA_DEV_LAUNCHER)
        function(_usdex_launcher_path out root dir)
            if(IS_ABSOLUTE "${dir}")
                set(${out} "${dir}" PARENT_SCOPE)
            else()
                file(RELATIVE_PATH _relative "/${CMAKE_INSTALL_BINDIR}" "/${dir}")
                set(${out} "${root}${_relative}" PARENT_SCOPE)
            endif()
        endfunction()
        if(WIN32)
            _usdex_launcher_path(USDEX_LAUNCHER_PYTHONDIR "%~dp0" "${USDEX_INSTALL_PYTHONDIR}")
            _usdex_launcher_path(USDEX_LAUNCHER_LIBDIR "%~dp0" "${CMAKE_INSTALL_BINDIR}")
            set(_usdex_launcher "usdexGenSchema.cmd")
        else()
            _usdex_launcher_path(USDEX_LAUNCHER_PYTHONDIR "\${bin}/" "${USDEX_INSTALL_PYTHONDIR}")
            _usdex_launcher_path(USDEX_LAUNCHER_LIBDIR "\${bin}/" "${CMAKE_INSTALL_LIBDIR}")
            # pinned like OpenUSD's own launchers, as the pxr bindings only load in the python they were built for
            set(USDEX_LAUNCHER_PYTHON "python${Python3_VERSION_MAJOR}.${Python3_VERSION_MINOR}")
            set(_usdex_launcher "usdexGenSchema")
        endif()
        configure_file("source/schema_dev/bin/${_usdex_launcher}.in" "${CMAKE_CURRENT_BINARY_DIR}/${_usdex_launcher}" @ONLY)
        install(PROGRAMS "${CMAKE_CURRENT_BINARY_DIR}/${_usdex_launcher}" DESTINATION ${CMAKE_INSTALL_BINDIR})
    endif()
endif()

# ---------------------------------------------------------------------------- test_usdex_core (doctest)
if(USDEX_BUILD_TESTS)
    # cxxopts/doctest are header-only third-party; discover on CMAKE_PREFIX_PATH unless explicitly provided.
    find_path(USDEX_CXXOPTS_INCLUDE_DIR cxxopts.hpp)
    find_path(USDEX_DOCTEST_INCLUDE_DIR doctest/doctest.h)

    file(GLOB USDEX_CORE_TEST_SOURCES CONFIGURE_DEPENDS source/core/tests/doctest/*.cpp)
    add_executable(test_usdex_core ${USDEX_CORE_TEST_SOURCES})
    # bin/ -> sibling libs one dir up
    set_target_properties(test_usdex_core PROPERTIES INSTALL_RPATH "${USDEX_RPATH_ORIGIN}/../${CMAKE_INSTALL_LIBDIR}")
    target_link_libraries(test_usdex_core PRIVATE usdex_build_options usdex_sdk_build_options usdex_usd_headers usdex_core)
    target_include_directories(test_usdex_core SYSTEM PRIVATE "${USDEX_CXXOPTS_INCLUDE_DIR}" "${USDEX_DOCTEST_INCLUDE_DIR}")
    # doctest otherwise forward-declares std::ostream & operator<< itself, which mismatches libc++'s ABI-tagged
    # declarations and leaves `operator<<(ostream&, const std::string&)` undefined at link time
    target_compile_definitions(test_usdex_core PRIVATE DOCTEST_CONFIG_USE_STD_HEADERS)
    usdex_target_link_usd(test_usdex_core arch gf plug sdf sdr tf usd usdGeom usdPhysics usdUtils vt)
    if(EMSCRIPTEN)
        # run under node (the emsdk's, which emcmake sets as CMAKE_CROSSCOMPILING_EMULATOR). The tests write only to
        # temporary directories, which live in the in-memory filesystem beside the embedded plugin resources.
        # Emscripten warns that growth with threads slows memory access from JavaScript, which the tests don't do
        target_link_options(test_usdex_core PRIVATE
            "SHELL:-sENVIRONMENT=node"
            "SHELL:-sALLOW_MEMORY_GROWTH=1"
            "SHELL:-Wno-pthreads-mem-growth"
            "SHELL:-sSTACK_SIZE=4MB"
            "SHELL:-sPTHREAD_POOL_SIZE=8"
            "SHELL:-sEXIT_RUNTIME=1"
        )
    endif()

    # ctest runs the suite from the build tree, where the install rpath can't find the SDK libraries; the build
    # rpath does, and install replaces it. The libraries keep their install rpath, so the runtime they load
    # without linking it directly is put on the loader path.
    set_target_properties(test_usdex_core PROPERTIES BUILD_WITH_INSTALL_RPATH OFF)
    enable_testing()
    add_test(NAME test_usdex_core COMMAND test_usdex_core)
    if(NOT EMSCRIPTEN AND CMAKE_VERSION VERSION_GREATER_EQUAL 3.22)
        if(WIN32)
            set(_usdex_loader_path PATH)
        elseif(APPLE)
            set(_usdex_loader_path DYLD_LIBRARY_PATH)
        else()
            set(_usdex_loader_path LD_LIBRARY_PATH)
        endif()
        usdex_get_usd_runtime(_usdex_test_runtime)
        set(_usdex_test_dirs)
        foreach(_target IN LISTS _usdex_test_runtime)
            get_target_property(_type ${_target} TYPE)
            if(NOT _type STREQUAL "INTERFACE_LIBRARY")
                get_target_property(_location ${_target} LOCATION)
                get_filename_component(_dir "${_location}" DIRECTORY)
                list(APPEND _usdex_test_dirs "${_dir}")
            endif()
        endforeach()
        # a Python-enabled OpenUSD loads the Python DLL, which is in the base interpreter's directory, even for a venv
        if(WIN32 AND Python3_RUNTIME_LIBRARY_DIRS)
            list(APPEND _usdex_test_dirs ${Python3_RUNTIME_LIBRARY_DIRS})
        endif()
        list(REMOVE_DUPLICATES _usdex_test_dirs)
        set(_usdex_test_env "${_usdex_loader_path}=path_list_prepend:$<TARGET_FILE_DIR:usdex_core>")
        foreach(_dir IN LISTS _usdex_test_dirs)
            list(APPEND _usdex_test_env "${_usdex_loader_path}=path_list_append:${_dir}")
        endforeach()
        set_tests_properties(test_usdex_core PROPERTIES ENVIRONMENT_MODIFICATION "${_usdex_test_env}")
    endif()
endif()

# ---------------------------------------------------------------------------- binaryless schema parity tests (doctest)
# The same tests build against the binaryless & codeful variants of the parity test schema, which usdexGenSchema generates
# at configure time with the OpenUSD it builds against. Generating requires the OpenUSD Python modules & Jinja2, which the
# interpreter may find itself or USDEX_SCHEMA_DEV_PYTHONPATH may add. The tests load the plugins from beside their
# executables, so the build tree has the same layout in test_usdex_parity, where ctest runs them. With USDEX_INSTALL_TESTS,
# everything installs to bin/test_usdex_parity, which CI keeps between its build & test jobs.
set(USDEX_SCHEMA_DEV_PYTHONPATH "" CACHE STRING "Python paths to add for generating the parity test schema, e.g. Jinja2's")
# Built whenever the interpreter can generate the schema, and skipped otherwise (e.g. when cross compiling), unless
# USDEX_SCHEMA_DEV_PYTHONPATH asks for them, which makes a failure to generate an error.
set(_usdex_parity_enabled OFF)
if(USDEX_BUILD_TESTS AND USDEX_BUILD_PYTHON_BINDINGS AND USDEX_BUILD_SCHEMA_DEV AND NOT EMSCRIPTEN)
    if(WIN32)
        set(_usdex_parity_sep ";")
        set(_usdex_parity_library_var PATH)
    else()
        set(_usdex_parity_sep ":")
        set(_usdex_parity_library_var LD_LIBRARY_PATH)
    endif()
    get_filename_component(_usdex_parity_python_dir "${Python3_EXECUTABLE}" DIRECTORY)
    set(_usdex_parity_library_dirs "${_usdex_parity_python_dir}" "${_usdex_parity_python_dir}/lib" ${Python3_RUNTIME_LIBRARY_DIRS})
    foreach(_root IN ITEMS "${USDEX_USD_ROOT}" "${USDEX_TBB_ROOT}" "${USDEX_MATERIALX_ROOT}")
        if(_root)
            list(APPEND _usdex_parity_library_dirs "${_root}/lib" "${_root}/bin")
        endif()
    endforeach()
    list(JOIN _usdex_parity_library_dirs "${_usdex_parity_sep}" _usdex_parity_library_path)
    # OpenUSD's Python modules are in lib/python in NVIDIA's packages and before OpenUSD 26.08, in the interpreter's
    # site-packages layout under the OpenUSD root from 26.08, or already on the interpreter's own path when a distribution
    # installs them into its site-packages
    set(_usdex_parity_python_dirs)
    if(USDEX_USD_ROOT)
        foreach(_dir "lib/python" "lib/python${Python3_VERSION_MAJOR}.${Python3_VERSION_MINOR}/site-packages" "Lib/site-packages")
            if(IS_DIRECTORY "${USDEX_USD_ROOT}/${_dir}/pxr")
                list(APPEND _usdex_parity_python_dirs "${USDEX_USD_ROOT}/${_dir}")
            endif()
        endforeach()
    endif()
    list(APPEND _usdex_parity_python_dirs ${USDEX_SCHEMA_DEV_PYTHONPATH})
    list(JOIN _usdex_parity_python_dirs "${_usdex_parity_sep}" _usdex_parity_python_path)
    set(_usdex_parity_saved_python_path "$ENV{PYTHONPATH}")
    set(_usdex_parity_saved_library_path "$ENV{${_usdex_parity_library_var}}")
    set(ENV{PYTHONPATH} "${_usdex_parity_python_path}")
    set(ENV{${_usdex_parity_library_var}} "${_usdex_parity_library_path}${_usdex_parity_sep}$ENV{${_usdex_parity_library_var}}")
    # usdexGenSchema runs OpenUSD's usdGenSchema module, which needs Jinja2
    execute_process(
        COMMAND "${Python3_EXECUTABLE}" -c "import importlib.util, sys, jinja2, pxr.Usd\nsys.exit(0 if importlib.util.find_spec('pxr.Usd.usdGenSchema') else 'No module named pxr.Usd.usdGenSchema')"
        RESULT_VARIABLE _usdex_parity_result
        OUTPUT_VARIABLE _usdex_parity_output
        ERROR_VARIABLE _usdex_parity_output
    )
    if(_usdex_parity_result EQUAL 0)
        set(_usdex_parity_enabled ON)
    else()
        string(STRIP "${_usdex_parity_output}" _usdex_parity_output)
        if(USDEX_SCHEMA_DEV_PYTHONPATH)
            message(FATAL_ERROR "USDEX_SCHEMA_DEV_PYTHONPATH requests the binaryless schema parity tests, but ${Python3_EXECUTABLE} can't generate their schema:\n${_usdex_parity_output}")
        endif()
        string(REGEX REPLACE ".*\n" "" _usdex_parity_reason "${_usdex_parity_output}")
        message(STATUS "Skipping the binaryless schema parity tests, as ${Python3_EXECUTABLE} can't generate their schema: ${_usdex_parity_reason}")
        set(ENV{PYTHONPATH} "${_usdex_parity_saved_python_path}")
        set(ENV{${_usdex_parity_library_var}} "${_usdex_parity_saved_library_path}")
    endif()
endif()
if(_usdex_parity_enabled)
    set(_usdex_parity_data "${CMAKE_CURRENT_SOURCE_DIR}/source/schema_dev/tests/data/binaryless")
    set(_usdex_parity_test "${CMAKE_CURRENT_SOURCE_DIR}/source/schema_dev/tests/doctest/testParitySchema.cpp")
    set(_usdex_parity_generated "${CMAKE_CURRENT_BINARY_DIR}/parity")
    set(_usdex_parity_dir "${CMAKE_INSTALL_BINDIR}/test_usdex_parity")
    set(_usdex_parity_build "${CMAKE_CURRENT_BINARY_DIR}/test_usdex_parity")
    set(_usdex_parity_usd_libs arch gf plug sdf tf usd usdGeom vt)
    # the plugin directories are copied afresh, as files an earlier configure copied would otherwise be installed with them
    file(REMOVE_RECURSE "${_usdex_parity_build}/binaryless" "${_usdex_parity_build}/derived" "${_usdex_parity_build}/codeful")

    file(GLOB _usdex_parity_inputs
        "${_usdex_parity_data}/schema.usda"
        "${_usdex_parity_data}/derived.usda"
        "${_usdex_parity_data}/generate.py"
        "${CMAKE_CURRENT_SOURCE_DIR}/source/schema_dev/python/*.py"
        "${CMAKE_CURRENT_SOURCE_DIR}/source/schema_dev/python/binarylessTemplates/*"
    )
    set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS ${_usdex_parity_inputs})
    # derived: a binaryless library whose schema inherits from one of the binaryless variant's
    set(_usdex_parity_variants binaryless codeful derived)
    set(_usdex_parity_libraries usdexParity usdexParity usdexParityDerived)
    foreach(_variant _library IN ZIP_LISTS _usdex_parity_variants _usdex_parity_libraries)
        file(REMOVE_RECURSE "${_usdex_parity_generated}/${_variant}")
        execute_process(
            COMMAND "${Python3_EXECUTABLE}" "${_usdex_parity_data}/generate.py" ${_variant} "${_usdex_parity_generated}/${_variant}/${_library}"
            RESULT_VARIABLE _usdex_parity_result
            OUTPUT_VARIABLE _usdex_parity_output
            ERROR_VARIABLE _usdex_parity_output
        )
        if(NOT _usdex_parity_result EQUAL 0)
            if(USDEX_SCHEMA_DEV_PYTHONPATH)
                message(FATAL_ERROR "Failed to generate the ${_variant} parity test schema:\n${_usdex_parity_output}")
            endif()
            message(WARNING "Skipping the binaryless schema parity tests, as generating the ${_variant} parity test schema failed:\n${_usdex_parity_output}")
            set(_usdex_parity_enabled OFF)
            break()
        endif()
    endforeach()
    set(ENV{PYTHONPATH} "${_usdex_parity_saved_python_path}")
    set(ENV{${_usdex_parity_library_var}} "${_usdex_parity_saved_library_path}")
endif()
if(_usdex_parity_enabled)
    # binaryless: the generated headers, and nothing but the OpenUSD libraries the tests use, with the SDK's own warnings
    # with the derived library's tests too, which have no codeful variant
    set(_usdex_parity_binaryless "${_usdex_parity_generated}/binaryless/usdexParity")
    set(_usdex_parity_derived "${_usdex_parity_generated}/derived/usdexParityDerived")
    add_executable(test_usdex_binaryless ${_usdex_parity_test})
    set_target_properties(test_usdex_binaryless PROPERTIES INSTALL_RPATH "${USDEX_RPATH_ORIGIN}/../../${CMAKE_INSTALL_LIBDIR}")
    target_include_directories(test_usdex_binaryless PRIVATE "${_usdex_parity_generated}/binaryless" "${_usdex_parity_generated}/derived")
    target_include_directories(test_usdex_binaryless SYSTEM PRIVATE "${USDEX_DOCTEST_INCLUDE_DIR}")
    target_compile_definitions(test_usdex_binaryless PRIVATE DOCTEST_CONFIG_USE_STD_HEADERS "USDEX_PARITY_PLUGIN_DIR=\"binaryless\""
        "USDEX_PARITY_DERIVED_PLUGIN_DIR=\"derived\"")
    target_link_libraries(test_usdex_binaryless PRIVATE usdex_build_options usdex_sdk_build_options usdex_usd_headers)
    usdex_target_link_usd(test_usdex_binaryless ${_usdex_parity_usd_libs})
    file(COPY "${_usdex_parity_binaryless}/plugInfo.json" "${_usdex_parity_binaryless}/generatedSchema.usda"
        DESTINATION "${_usdex_parity_build}/binaryless")
    file(COPY "${_usdex_parity_derived}/plugInfo.json" "${_usdex_parity_derived}/generatedSchema.usda"
        DESTINATION "${_usdex_parity_build}/derived")

    # codeful: the schema library & its Python module, built as a codeful schema's own build would
    set(_usdex_parity_codeful "${_usdex_parity_generated}/codeful/usdexParity")
    file(GLOB _usdex_parity_library_sources "${_usdex_parity_codeful}/*.cpp")
    file(GLOB _usdex_parity_wrap_sources "${_usdex_parity_codeful}/wrap*.cpp")
    list(REMOVE_ITEM _usdex_parity_library_sources ${_usdex_parity_wrap_sources})
    set(_usdex_parity_package_definitions MFB_PACKAGE_NAME=usdexParity MFB_ALT_PACKAGE_NAME=usdexParity MFB_PACKAGE_MODULE=UsdexParity)

    add_library(usdexParity SHARED ${_usdex_parity_library_sources} "${_usdex_parity_data}/codeful/moduleDeps.cpp")
    set_target_properties(usdexParity PROPERTIES INSTALL_RPATH "${USDEX_RPATH_ORIGIN}/../../${CMAKE_INSTALL_LIBDIR}")
    target_include_directories(usdexParity PUBLIC "${_usdex_parity_generated}/codeful")
    target_compile_definitions(usdexParity PRIVATE USDEXPARITY_EXPORTS ${_usdex_parity_package_definitions})
    target_link_libraries(usdexParity PRIVATE usdex_build_options usdex_usd_headers)
    usdex_target_link_usd(usdexParity ${_usdex_parity_usd_libs})

    # the plugInfo.json placeholders that a codeful schema's build fills, here relative to bin/test_usdex_parity/codeful
    file(READ "${_usdex_parity_codeful}/plugInfo.json" _usdex_parity_plug_info)
    string(REPLACE "@PLUG_INFO_LIBRARY_PATH@" "../$<TARGET_FILE_NAME:usdexParity>" _usdex_parity_plug_info "${_usdex_parity_plug_info}")
    string(REPLACE "@PLUG_INFO_RESOURCE_PATH@" "." _usdex_parity_plug_info "${_usdex_parity_plug_info}")
    string(REPLACE "@PLUG_INFO_ROOT@" "." _usdex_parity_plug_info "${_usdex_parity_plug_info}")
    file(GENERATE OUTPUT "${_usdex_parity_build}/codeful/plugInfo.json" CONTENT "${_usdex_parity_plug_info}")
    file(COPY "${_usdex_parity_codeful}/generatedSchema.usda" DESTINATION "${_usdex_parity_build}/codeful")

    add_executable(test_usdex_codeful ${_usdex_parity_test})
    set_target_properties(test_usdex_codeful PROPERTIES INSTALL_RPATH "${USDEX_RPATH_ORIGIN};${USDEX_RPATH_ORIGIN}/../../${CMAKE_INSTALL_LIBDIR}")
    target_include_directories(test_usdex_codeful SYSTEM PRIVATE "${USDEX_DOCTEST_INCLUDE_DIR}")
    target_compile_definitions(test_usdex_codeful PRIVATE DOCTEST_CONFIG_USE_STD_HEADERS "USDEX_PARITY_PLUGIN_DIR=\"codeful\"")
    target_link_libraries(test_usdex_codeful PRIVATE usdex_build_options usdex_usd_headers usdexParity)
    usdex_target_link_usd(test_usdex_codeful ${_usdex_parity_usd_libs})

    Python3_add_library(usdexParity_python MODULE ${_usdex_parity_wrap_sources} "${_usdex_parity_data}/codeful/module.cpp")
    # bin/test_usdex_parity/codeful/UsdexParity: the schema library is in bin/test_usdex_parity & the OpenUSD libraries in lib/
    set_target_properties(usdexParity_python PROPERTIES OUTPUT_NAME _usdexParity
        INSTALL_RPATH "${USDEX_RPATH_ORIGIN}/../..;${USDEX_RPATH_ORIGIN}/../../../../${CMAKE_INSTALL_LIBDIR}")
    target_compile_definitions(usdexParity_python PRIVATE ${_usdex_parity_package_definitions})
    target_include_directories(usdexParity_python PRIVATE "${_usdex_parity_codeful}")
    target_link_libraries(usdexParity_python PRIVATE usdex_build_options usdex_usd_headers usdexParity)
    usdex_target_link_usd(usdexParity_python ${_usdex_parity_usd_libs} python)

    # the executables & the schema library they load in the build tree's test_usdex_parity, with the build rpath, as for
    # test_usdex_core. $<0:> keeps multi-config generators from adding a directory for each configuration
    set_target_properties(test_usdex_binaryless test_usdex_codeful usdexParity PROPERTIES
        RUNTIME_OUTPUT_DIRECTORY "${_usdex_parity_build}$<0:>"
        LIBRARY_OUTPUT_DIRECTORY "${_usdex_parity_build}$<0:>"
        BUILD_WITH_INSTALL_RPATH OFF)
    add_test(NAME test_usdex_binaryless COMMAND test_usdex_binaryless)
    add_test(NAME test_usdex_codeful COMMAND test_usdex_codeful)
    if(DEFINED _usdex_test_env)
        set_tests_properties(test_usdex_binaryless test_usdex_codeful PROPERTIES ENVIRONMENT_MODIFICATION "${_usdex_test_env}")
    endif()

    if(USDEX_INSTALL_TESTS)
        install(TARGETS test_usdex_binaryless test_usdex_codeful RUNTIME DESTINATION "${_usdex_parity_dir}")
        # beside the executable that links it on every platform, so that its plugin loads the same library
        install(TARGETS usdexParity LIBRARY DESTINATION "${_usdex_parity_dir}" RUNTIME DESTINATION "${_usdex_parity_dir}")
        install(DIRECTORY "${_usdex_parity_build}/binaryless" "${_usdex_parity_build}/derived" "${_usdex_parity_build}/codeful"
            DESTINATION "${_usdex_parity_dir}")
        install(TARGETS usdexParity_python LIBRARY DESTINATION "${_usdex_parity_dir}/codeful/UsdexParity"
            RUNTIME DESTINATION "${_usdex_parity_dir}/codeful/UsdexParity")
        install(FILES "${_usdex_parity_data}/codeful/__init__.py" DESTINATION "${_usdex_parity_dir}/codeful/UsdexParity")
    endif()

    # after the SDK's own targets, as compiling both at once exhausts the memory of CI's build containers
    add_dependencies(test_usdex_binaryless usdex_core usdex_rtx usdex_core_python usdex_rtx_python test_usdex_core)
    add_dependencies(usdexParity usdex_core usdex_rtx usdex_core_python usdex_rtx_python test_usdex_core)
endif()

# the packman config shipped in dev/ so consumers can fetch the runtime deps install_usdex needs
file(WRITE "${CMAKE_BINARY_DIR}/config.packman.xml" [==[<config remotes="cloudfront">
    <remote2 name="cloudfront">
        <transport actions="download" protocol="https" packageLocation="d4i3qtqj3r0z5.cloudfront.net/${name}@${version}" />
    </remote2>
</config>
]==])

# ---------------------------------------------------------------------------- install rules (assemble the runtime tree)
# `cmake --install --prefix <dir>` produces the relocatable tree (libs, headers, python, dev/, find_package config).
# The internal driver installs into `_build/$platform/$config`; external consumers pick their own prefix.
include(CMakePackageConfigHelpers)

# `usdex` is the canonical package name, so that find_package(usdex) matches the usdex:: target namespace.
# 3.0.0 shipped `usd-exchange`, which is retained beside it as a deprecated config that delegates to this one.
set(USDEX_INSTALL_CMAKEDIR "${CMAKE_INSTALL_LIBDIR}/cmake/usdex")
set(USDEX_INSTALL_COMPAT_CMAKEDIR "${CMAKE_INSTALL_LIBDIR}/cmake/usd-exchange")

# build target names keep the usdex_ prefix so artifact filenames are unchanged
set_target_properties(usdex_core PROPERTIES EXPORT_NAME core)
set_target_properties(usdex_rtx PROPERTIES EXPORT_NAME rtx)
install(TARGETS usdex_core usdex_rtx EXPORT usdex-targets
    LIBRARY DESTINATION ${CMAKE_INSTALL_LIBDIR}
    ARCHIVE DESTINATION ${CMAKE_INSTALL_LIBDIR}
    RUNTIME DESTINATION ${CMAKE_INSTALL_BINDIR}
)
install(DIRECTORY include/usdex DESTINATION ${CMAKE_INSTALL_INCLUDEDIR})
install(EXPORT usdex-targets NAMESPACE usdex:: FILE usdex-targets.cmake
    DESTINATION ${USDEX_INSTALL_CMAKEDIR})
# the ABI consumers must match is the Python that was linked, not the one the bindings asked for
set(USDEX_PACKAGE_PYTHON_VERSION "")
if(USDEX_USD_WITH_PYTHON)
    set(USDEX_PACKAGE_PYTHON_VERSION "${Python3_VERSION_MAJOR}.${Python3_VERSION_MINOR}")
endif()
configure_package_config_file(cmake/usdex-config.cmake.in
    "${CMAKE_CURRENT_BINARY_DIR}/usdex-config.cmake"
    INSTALL_DESTINATION ${USDEX_INSTALL_CMAKEDIR})
install(FILES "${CMAKE_CURRENT_BINARY_DIR}/usdex-config.cmake"
    DESTINATION ${USDEX_INSTALL_CMAKEDIR})
# Lets consumers pin a version; without this file any find_package(usdex <version>) reports not-found. The version
# is passed explicitly because project() carries none: USDEX_VERSION_STRING may hold a prerelease suffix that CMake
# would reject, so the components parsed from it above are re-joined here.
# SameMajorVersion, matching the promise that target names and the C++ API are stable within a major. It cannot
# express what actually governs binary compatibility, which is the OpenUSD flavor and the Python ABI; consumers
# needing that must check USDEX_PACKAGE_PYTHON_VERSION, which the config enforces on its own.
write_basic_package_version_file(
    "${CMAKE_CURRENT_BINARY_DIR}/usdex-config-version.cmake"
    VERSION "${USDEX_VERSION_MAJOR}.${USDEX_VERSION_MINOR}.${USDEX_VERSION_PATCH}"
    COMPATIBILITY SameMajorVersion)
install(FILES "${CMAKE_CURRENT_BINARY_DIR}/usdex-config-version.cmake"
    DESTINATION ${USDEX_INSTALL_CMAKEDIR})
# shipped so consumers get usdex_target_link_usd() + usdex_usd_headers for their own OpenUSD usage
install(FILES cmake/UsdexUSD.cmake DESTINATION ${USDEX_INSTALL_CMAKEDIR})
# shipped so consumers inherit the shared compile settings (usdex_build_options) rather than replicating them
install(FILES cmake/UsdexCompilerConfig.cmake DESTINATION ${USDEX_INSTALL_CMAKEDIR})
# keeps find_package(usd-exchange) from 3.0.0 resolving; needs no configure_file, it only delegates to the above
install(FILES cmake/usd-exchange-config.cmake DESTINATION ${USDEX_INSTALL_COMPAT_CMAKEDIR})
# the same generated file under the other name, so a version can be pinned through either entry point. Its contents
# only compare the requested version against the built one, so it is independent of the package name.
install(FILES "${CMAKE_CURRENT_BINARY_DIR}/usdex-config-version.cmake"
    DESTINATION ${USDEX_INSTALL_COMPAT_CMAKEDIR} RENAME usd-exchange-config-version.cmake)
# dev/ tooling consumers use to run install_usdex (not part of the find_package contract)
if(USDEX_INSTALL_DEV_TOOLS)
    install(
        DIRECTORY tools/repoman tools/vscode tools/packman
        DESTINATION dev/tools
        PATTERN "__pycache__" EXCLUDE
        PATTERN "*.pyc" EXCLUDE
    )
    install(FILES "${CMAKE_BINARY_DIR}/config.packman.xml" DESTINATION dev/tools/packman)
endif()
if(TARGET test_usdex_core AND USDEX_INSTALL_TESTS)
    install(TARGETS test_usdex_core RUNTIME DESTINATION ${CMAKE_INSTALL_BINDIR})
    if(EMSCRIPTEN)
        # the .js launcher loads its module from beside itself
        install(FILES "$<TARGET_FILE_DIR:test_usdex_core>/test_usdex_core.wasm" DESTINATION ${CMAKE_INSTALL_BINDIR})
    endif()
endif()
