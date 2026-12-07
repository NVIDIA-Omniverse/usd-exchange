# SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
#
# OpenUSD discovery. We do NOT rely on the package's pxrConfig.cmake (it is not self-contained: its find_dependency(TBB/OpenSubdiv/Imath)
# calls require configs the package does not bundle and Imath has no skip toggle).
# Instead we add `<usd_root>/include` as a SYSTEM include and link the individual USD libraries by full path out of `<usd_root>/lib`.
#
# USDEX_USD_USE_PXR_CONFIG instead finds OpenUSD's own package under USDEX_USD_ROOT and links through its exported
# targets, for distributions that do ship every package it depends on, whose targets may carry usage requirements of
# their own. WebAssembly (Emscripten) always does: OpenUSD builds static archives there, and only its
# exported targets carry what a final link needs, the `--embed-file` options that place each plugInfo.json & resource
# in the virtual filesystem.
#
# Reusable by external consumers via find_package(usdex). Inputs: USDEX_USD_ROOT, or any prefix CMake
# searches (CMAKE_PREFIX_PATH as a variable or an environment variable, CMAKE_INCLUDE_PATH, the system paths)
# containing include/pxr/pxr.h. When USD is located it provides the `usdex_usd_headers` target, PXR_VERSION, and
# `usdex_target_link_usd()`; absent USD is not an error (usdex links USD privately) until that function is called.

include_guard(GLOBAL)

# a package built with it records the choice (see usdex-config.cmake.in), so its consumers link OpenUSD the same way
if(NOT DEFINED USDEX_USD_USE_PXR_CONFIG OR DEFINED CACHE{USDEX_USD_USE_PXR_CONFIG})
    option(USDEX_USD_USE_PXR_CONFIG "Link OpenUSD through its own CMake package (pxrConfig.cmake) rather than its library files" OFF)
endif()
if(EMSCRIPTEN)
    set(USDEX_USD_USE_PXR_CONFIG ON)
endif()

if(NOT USDEX_USD_ROOT)
    find_path(USDEX_USD_PXR_HEADER_DIR "pxr/pxr.h")
    if(USDEX_USD_PXR_HEADER_DIR)
        get_filename_component(USDEX_USD_ROOT "${USDEX_USD_PXR_HEADER_DIR}" DIRECTORY)
    endif()
endif()
# set up USD only when located; absent USD is not an error (see header)
if(USDEX_USD_ROOT AND EXISTS "${USDEX_USD_ROOT}/include/pxr/pxr.h")
    set(USDEX_USD_ROOT "${USDEX_USD_ROOT}" CACHE PATH "OpenUSD install root")
    set(USDEX_USD_INCLUDE_DIR "${USDEX_USD_ROOT}/include")
    set(USDEX_USD_LIB_DIR "${USDEX_USD_ROOT}/lib")

    if(USDEX_USD_USE_PXR_CONFIG)
        if(EMSCRIPTEN)
            # the toolchain confines package searches to CMAKE_FIND_ROOT_PATH, so OpenUSD's dependencies (oneTBB, MaterialX)
            # must be found beneath its root
            list(APPEND CMAKE_FIND_ROOT_PATH "${USDEX_USD_ROOT}")
        endif()
        # the targets the package and its dependencies import here, which _usdex_import_pxr_targets() makes global
        get_property(_usdex_imported_before DIRECTORY PROPERTY IMPORTED_TARGETS)
        find_package(pxr REQUIRED CONFIG PATHS "${USDEX_USD_ROOT}" NO_DEFAULT_PATH)
        get_property(_usdex_imported_after DIRECTORY PROPERTY IMPORTED_TARGETS)
        set(USDEX_USD_PXR_IMPORTED_TARGETS)
        foreach(_target IN LISTS _usdex_imported_after)
            if(NOT _target IN_LIST _usdex_imported_before)
                list(APPEND USDEX_USD_PXR_IMPORTED_TARGETS ${_target})
            endif()
        endforeach()
        unset(_usdex_imported_before)
        unset(_usdex_imported_after)
        # the monolithic build exports usd_m instead of a target per library
        if(TARGET usd_m)
            set(USDEX_USD_MONOLITHIC ON)
        else()
            set(USDEX_USD_MONOLITHIC OFF)
        endif()
    else()
        # usd-minimal is monolithic: one usd_ms lib instead of per-module usd_<name>. Detect via absence of usdGeom.
        file(GLOB _usd_modular_probe "${USDEX_USD_LIB_DIR}/*usdGeom*")
        if(_usd_modular_probe)
            set(USDEX_USD_MONOLITHIC OFF)
        else()
            set(USDEX_USD_MONOLITHIC ON)
        endif()
    endif()

    file(STRINGS "${USDEX_USD_INCLUDE_DIR}/pxr/pxr.h" _pxr_ver_line REGEX "#define[ \t]+PXR_VERSION[ \t]+[0-9]+")
    string(REGEX MATCH "[0-9]+" PXR_VERSION "${_pxr_ver_line}")

    # pxr.h carries the PXR_PYTHON_SUPPORT_ENABLED `#define` in every build and only flips the `#if` around it,
    # so unlike PXR_VERSION it cannot be read as a string.
    include(CheckCXXSourceCompiles)
    set(CMAKE_REQUIRED_INCLUDES "${USDEX_USD_INCLUDE_DIR}")
    check_cxx_source_compiles("
        #include <pxr/pxr.h>
        #ifndef PXR_PYTHON_SUPPORT_ENABLED
        #error OpenUSD was built without python support
        #endif
        int main() { return 0; }
    " USDEX_USD_WITH_PYTHON)
    unset(CMAKE_REQUIRED_INCLUDES)

    message(STATUS "usdex: OpenUSD at ${USDEX_USD_ROOT} (PXR_VERSION=${PXR_VERSION}, python=${USDEX_USD_WITH_PYTHON})")

    # Every Mach-O binary declares the oldest macOS it loads on (its LC_BUILD_VERSION minos). Targeting an older macOS
    # than the OpenUSD we link (CMAKE_OSX_DEPLOYMENT_TARGET, or MACOSX_DEPLOYMENT_TARGET which initializes it) yields
    # binaries claiming support that OpenUSD can't back, which ld64 only warns about, so refuse it here instead.
    if(APPLE AND CMAKE_OSX_DEPLOYMENT_TARGET)
        foreach(_name "usd_tf" "tf" "usd_usd_ms" "usd_ms")
            if(EXISTS "${USDEX_USD_LIB_DIR}/lib${_name}.dylib")
                # a cross-compiling toolchain may lack otool; the check is then skipped rather than failing the configure
                find_program(USDEX_OTOOL NAMES otool llvm-otool)
                if(NOT USDEX_OTOOL)
                    break()
                endif()
                execute_process(COMMAND "${USDEX_OTOOL}" -l "${USDEX_USD_LIB_DIR}/lib${_name}.dylib" OUTPUT_VARIABLE _usd_load_commands ERROR_QUIET)
                string(REGEX MATCH "minos ([0-9.]+)" _usd_minos "${_usd_load_commands}")
                if(CMAKE_MATCH_1 AND CMAKE_MATCH_1 VERSION_GREATER CMAKE_OSX_DEPLOYMENT_TARGET)
                    message(FATAL_ERROR "usdex: CMAKE_OSX_DEPLOYMENT_TARGET is ${CMAKE_OSX_DEPLOYMENT_TARGET}, but the OpenUSD at "
                        "${USDEX_USD_ROOT} requires macOS ${CMAKE_MATCH_1}. Raise the target, or rebuild OpenUSD with it.")
                endif()
                break()
            endif()
        endforeach()
    endif()

    # SYSTEM include + link search dir; rpath-link resolves USD's inter-library deps at link time
    add_library(usdex_usd_headers INTERFACE)
    target_include_directories(usdex_usd_headers SYSTEM INTERFACE "${USDEX_USD_INCLUDE_DIR}")
    target_link_directories(usdex_usd_headers INTERFACE "${USDEX_USD_LIB_DIR}")
    if(UNIX AND NOT APPLE AND NOT EMSCRIPTEN)
        target_link_options(usdex_usd_headers INTERFACE "-Wl,-rpath-link,${USDEX_USD_LIB_DIR}")
    endif()

    # OpenUSD's public headers expose TBB symbols directly in some cases, so anything compiling against them needs TBB.
    # NVIDIA ships TBB as a separate package with no CMake config, so USDEX_TBB_ROOT points at it explicitly.
    # Otherwise fall back to a standard find_package(TBB). If neither is present the USD-header compile surfaces the
    # missing <tbb/...> itself.
    if(USDEX_TBB_ROOT)
        if(NOT EXISTS "${USDEX_TBB_ROOT}/include")
            message(FATAL_ERROR "USDEX_TBB_ROOT='${USDEX_TBB_ROOT}' has no include/ directory; ensure the dependency was fetched.")
        endif()
        target_include_directories(usdex_usd_headers SYSTEM INTERFACE "${USDEX_TBB_ROOT}/include")
        target_link_directories(usdex_usd_headers INTERFACE "${USDEX_TBB_ROOT}/lib")
        if(UNIX AND NOT APPLE AND NOT EMSCRIPTEN)
            target_link_options(usdex_usd_headers INTERFACE "-Wl,-rpath-link,${USDEX_TBB_ROOT}/lib")
        endif()
    else()
        find_package(TBB QUIET)
        if(TARGET TBB::tbb)
            target_link_libraries(usdex_usd_headers INTERFACE TBB::tbb)
        endif()
    endif()

    # usdex_core links usdMtlx, which links the MaterialX libraries, so Linux must resolve them at link time
    # even though nothing here includes a MaterialX header. NVIDIA ships MaterialX as a separate package with
    # no CMake config, so USDEX_MATERIALX_ROOT points at it explicitly.
    if(USDEX_MATERIALX_ROOT)
        if(NOT EXISTS "${USDEX_MATERIALX_ROOT}/include")
            message(FATAL_ERROR "USDEX_MATERIALX_ROOT='${USDEX_MATERIALX_ROOT}' has no include/ directory; ensure the dependency was fetched.")
        endif()
        target_include_directories(usdex_usd_headers SYSTEM INTERFACE "${USDEX_MATERIALX_ROOT}/include")
        target_link_directories(usdex_usd_headers INTERFACE "${USDEX_MATERIALX_ROOT}/lib")
        if(UNIX AND NOT APPLE AND NOT EMSCRIPTEN)
            target_link_options(usdex_usd_headers INTERFACE "-Wl,-rpath-link,${USDEX_MATERIALX_ROOT}/lib")
        endif()
    endif()
endif()

# See usdex_target_link_usd(): link Python into shared libraries via dynamic lookup instead of libpython. It defaults to
# OpenUSD's own PXR_PY_UNDEFINED_DYNAMIC_LOOKUP, which its exported targets record by linking Python into executables only.
# Python's sysconfig can't decide it: python-build-standalone (e.g. uv) reports a shared LDLIBRARY, yet its interpreter
# carries Python statically and never loads that libpython.
set(_usdex_py_lookup_default OFF)
if(USDEX_USD_USE_PXR_CONFIG AND TARGET python)
    get_target_property(_usdex_pxr_exe_only_python python INTERFACE_LINK_LIBRARIES)
    if("${_usdex_pxr_exe_only_python}" MATCHES "EXECUTABLE>:Python3::Python>")
        set(_usdex_py_lookup_default ON)
    endif()
elseif(USDEX_USD_ROOT AND EXISTS "${USDEX_USD_ROOT}/cmake/pxrTargets.cmake")
    file(STRINGS "${USDEX_USD_ROOT}/cmake/pxrTargets.cmake" _usdex_pxr_exe_only_python REGEX "EXECUTABLE>:Python3::Python>" LIMIT_COUNT 1)
    if(_usdex_pxr_exe_only_python)
        set(_usdex_py_lookup_default ON)
    endif()
endif()
option(USDEX_PY_UNDEFINED_DYNAMIC_LOOKUP "Resolve Python symbols of usdex shared libraries from the host process instead of linking libpython (defaults to OpenUSD's choice)" ${_usdex_py_lookup_default})
unset(_usdex_py_lookup_default)
unset(_usdex_pxr_exe_only_python)

# Find the Python development files. A macro rather than a function so the results land in the caller's scope.
# An empty or "0" `version` accepts whatever Python is discoverable.
macro(usdex_find_python version)
    # a caller that selected Python before us bypasses the find_package below, so the requested version has to
    # be enforced here: linking a different libpython than OpenUSD and the bindings were built against is an
    # ABI conflict that otherwise surfaces as a crash on import
    if(TARGET Python3::Python
        AND NOT "${version}" STREQUAL ""
        AND NOT "${version}" STREQUAL "0"
        AND NOT "${Python3_VERSION_MAJOR}.${Python3_VERSION_MINOR}" STREQUAL "${version}")
        message(FATAL_ERROR
            "The OpenUSD Exchange SDK requires Python ${version}, but Python "
            "${Python3_VERSION_MAJOR}.${Python3_VERSION_MINOR} was already found by this project. "
            "Select Python ${version} before configuring usdex; USDEX_PYTHON_ROOT cannot "
            "change a Python that is already found."
        )
    endif()

    # a requested Interpreter is still found when Python3::Python came without one (e.g. from OpenUSD's package)
    set(_usdex_python_requested ${ARGN})
    if(NOT TARGET Python3::Python OR ("Interpreter" IN_LIST _usdex_python_requested AND NOT TARGET Python3::Interpreter))
        # a macro has no scope of its own, so restore the caller's values: a later find_package(Python3) in
        # consumer code must not be steered at our Python
        unset(_usdex_had_python_root)
        unset(_usdex_had_python_strategy)
        set(_usdex_python_components Development ${ARGN})
        if(DEFINED Python3_ROOT_DIR)
            set(_usdex_had_python_root "${Python3_ROOT_DIR}")
        endif()
        if(DEFINED Python3_FIND_STRATEGY)
            set(_usdex_had_python_strategy "${Python3_FIND_STRATEGY}")
        endif()

        if(USDEX_PYTHON_ROOT)
            set(Python3_ROOT_DIR "${USDEX_PYTHON_ROOT}")
            # a bare root is ambiguous when a newer Python is also installed; a caller's own strategy wins
            if(NOT DEFINED Python3_FIND_STRATEGY)
                set(Python3_FIND_STRATEGY LOCATION)
            endif()
            # a virtual environment has no development files of its own; FindPython3 locates them from the
            # interpreter only when the Interpreter component is requested too. Other roots may not have an interpreter
            # that runs on this host (e.g. a cross-compiling sysroot), so only request it for a virtual environment.
            if(EXISTS "${USDEX_PYTHON_ROOT}/pyvenv.cfg")
                list(APPEND _usdex_python_components Interpreter)
            endif()
        elseif(NOT DEFINED Python3_EXECUTABLE AND DEFINED Python_EXECUTABLE
            AND ("${version}" STREQUAL "" OR "${version}" STREQUAL "0"
                OR "${Python_VERSION_MAJOR}.${Python_VERSION_MINOR}" STREQUAL "${version}"))
            # a caller that found Python through FindPython (Python::Python) already chose its interpreter, so find
            # that one rather than whichever FindPython3 would pick. FindPython3 locates the development files from
            # a given interpreter only when the Interpreter component is requested too.
            set(Python3_EXECUTABLE "${Python_EXECUTABLE}")
            list(APPEND _usdex_python_components Interpreter)
        endif()

        list(REMOVE_DUPLICATES _usdex_python_components)
        if("${version}" STREQUAL "" OR "${version}" STREQUAL "0")
            find_package(Python3 REQUIRED COMPONENTS ${_usdex_python_components})
        else()
            find_package(Python3 ${version} EXACT REQUIRED COMPONENTS ${_usdex_python_components})
        endif()

        if(DEFINED _usdex_had_python_root)
            set(Python3_ROOT_DIR "${_usdex_had_python_root}")
        else()
            unset(Python3_ROOT_DIR)
        endif()
        if(DEFINED _usdex_had_python_strategy)
            set(Python3_FIND_STRATEGY "${_usdex_had_python_strategy}")
        else()
            unset(Python3_FIND_STRATEGY)
        endif()
        unset(_usdex_had_python_root)
        unset(_usdex_had_python_strategy)
        unset(_usdex_python_components)
    endif()
    unset(_usdex_python_requested)
endmacro()

# ---------------------------------------------------------------------------- imported runtime targets
# The OpenUSD, oneTBB and MaterialX packages ship binaries without CMake exports, so consumers that stage or install
# the runtime would otherwise re-derive every library, its SONAME, and its Windows DLL. These IMPORTED GLOBAL targets
# record what this package located:
#   usdex::usd::<name>         every OpenUSD library (e.g. usdex::usd::tf; usdex::usd::usd_ms for a monolithic build)
#   usdex::tbb                 oneTBB, with a Debug location when the debug library is present
#   usdex::materialx::<name>   every MaterialX library (e.g. usdex::materialx::MaterialXCore)
# usdex_get_usd_runtime() returns those the runtime loads plus the OpenUSD plugin directories & MaterialX data libraries.

# Follow a library's own symlinks (libtbb.so -> libtbb.so.12 -> libtbb.so.12.13) to the file that holds it, so staging
# copies the payload rather than a link. Only the file's links are followed: a package `root` that is itself a link
# (e.g. a link into a machine-local cache) stays as given, since install rules record the path literally. For the same
# reason a library link must not leave its root, or the recorded location would be a machine-local path.
function(_usdex_follow_library_links path root out)
    get_filename_component(root "${root}" ABSOLUTE)
    set(_library "${path}")
    set(_count 0)
    while(IS_SYMLINK "${path}")
        file(READ_SYMLINK "${path}" _link)
        get_filename_component(_dir "${path}" DIRECTORY)
        cmake_path(ABSOLUTE_PATH _link BASE_DIRECTORY "${_dir}" NORMALIZE OUTPUT_VARIABLE path)
        cmake_path(IS_PREFIX root "${path}" NORMALIZE _in_root)
        math(EXPR _count "${_count} + 1")
        if(NOT _in_root OR _count GREATER 8)
            message(FATAL_ERROR "usdex: library ${_library} must resolve within ${root} through at most 8 links, but reached ${path}")
        endif()
    endwhile()
    set(${out} "${path}" PARENT_SCOPE)
endfunction()

# The name the dynamic loader knows a library by, the ELF SONAME (libtbb.so.12) or the Mach-O install name
# (@rpath/libtbb.12.dylib), and the names of the libraries it loads (its NEEDED entries or LC_LOAD_DYLIB commands).
# Without the binary tools the name falls back to the file name and the dependencies to NOTFOUND.
function(_usdex_read_library_names library soname_out dependencies_out)
    get_filename_component(_name "${library}" NAME)
    set(_soname "")
    set(_dependencies NOTFOUND)
    if(APPLE)
        find_program(USDEX_OTOOL NAMES otool llvm-otool)
        if(USDEX_OTOOL)
            execute_process(COMMAND "${USDEX_OTOOL}" -D "${library}" OUTPUT_VARIABLE _out ERROR_QUIET)
            # the first line repeats the path; the install name follows
            if(_out MATCHES "\n([^\n]+)")
                string(STRIP "${CMAKE_MATCH_1}" _soname)
            endif()
            execute_process(COMMAND "${USDEX_OTOOL}" -L "${library}" OUTPUT_VARIABLE _out ERROR_QUIET)
            string(REGEX MATCHALL "\n[ \t]+[^ \t\n]+ \\(compatibility" _lines "${_out}")
            set(_dependencies)
            foreach(_line IN LISTS _lines)
                string(REGEX REPLACE "^\n[ \t]+([^ \t\n]+) \\(compatibility$" "\\1" _line "${_line}")
                list(APPEND _dependencies "${_line}")
            endforeach()
        endif()
        if(NOT _soname)
            set(_soname "@rpath/${_name}")
        endif()
    else()
        if(CMAKE_READELF)
            set(USDEX_READELF "${CMAKE_READELF}")
        else()
            find_program(USDEX_READELF NAMES readelf llvm-readelf)
        endif()
        if(USDEX_READELF)
            execute_process(COMMAND "${USDEX_READELF}" -d "${library}" OUTPUT_VARIABLE _out ERROR_QUIET)
            if(_out MATCHES "\\(SONAME\\)[^\n]*\\[([^]\n]+)\\]")
                set(_soname "${CMAKE_MATCH_1}")
            endif()
            string(REGEX MATCHALL "\\(NEEDED\\)[^\n]*\\[[^]\n]+\\]" _lines "${_out}")
            set(_dependencies)
            foreach(_line IN LISTS _lines)
                string(REGEX REPLACE "^.*\\[([^]\n]+)\\]$" "\\1" _line "${_line}")
                list(APPEND _dependencies "${_line}")
            endforeach()
        endif()
        if(NOT _soname)
            set(_soname "${_name}")
        endif()
    endif()
    set(${soname_out} "${_soname}" PARENT_SCOPE)
    set(${dependencies_out} "${_dependencies}" PARENT_SCOPE)
endfunction()

# Set the IMPORTED_* location properties of `target` for one configuration suffix ("" or "_DEBUG"). `library` is the
# file the linker consumes: the import library on Windows, the shared library elsewhere. `root` is its package root.
function(_usdex_set_imported_library target config_suffix library root)
    if(WIN32)
        # the DLL sits beside or in ../bin from its import library, and may carry a version its import library lacks
        # (MaterialXCore-1.39.5.dll beside MaterialXCore.lib)
        get_filename_component(_stem "${library}" NAME_WE)
        get_filename_component(_dir "${library}" DIRECTORY)
        get_filename_component(_root "${_dir}" DIRECTORY)
        file(GLOB _dlls "${_dir}/${_stem}.dll" "${_dir}/${_stem}-*.dll" "${_root}/bin/${_stem}.dll" "${_root}/bin/${_stem}-*.dll")
        list(REMOVE_DUPLICATES _dlls)
        list(LENGTH _dlls _count)
        if(NOT _count EQUAL 1)
            message(FATAL_ERROR "usdex: expected one DLL for import library '${library}', found '${_dlls}'")
        endif()
        # the dependencies of a DLL can't be read without the MSVC tools, so callers fall back on what they know
        set_target_properties(${target} PROPERTIES
            IMPORTED_IMPLIB${config_suffix} "${library}"
            IMPORTED_LOCATION${config_suffix} "${_dlls}"
            USDEX_LIBRARY_DEPENDENCIES NOTFOUND
        )
    else()
        _usdex_follow_library_links("${library}" "${root}" _file)
        _usdex_read_library_names("${_file}" _soname _dependencies)
        set_target_properties(${target} PROPERTIES
            IMPORTED_LOCATION${config_suffix} "${_file}"
            IMPORTED_SONAME${config_suffix} "${_soname}"
            USDEX_LIBRARY_DEPENDENCIES "${_dependencies}"
        )
    endif()
endfunction()

# The link-time names of the libraries in `dir` matching `regex` (applied to the stem after the platform prefix), as a
# list of full paths. Versioned links (libMaterialXCore.1.dylib, libtbb.so.12) are excluded: each library appears once.
function(_usdex_glob_libraries dir regex out)
    if(WIN32)
        set(_prefix "")
        set(_suffix "${CMAKE_IMPORT_LIBRARY_SUFFIX}")
    else()
        set(_prefix "${CMAKE_SHARED_LIBRARY_PREFIX}")
        set(_suffix "${CMAKE_SHARED_LIBRARY_SUFFIX}")
    endif()
    file(GLOB _candidates "${dir}/${_prefix}*${_suffix}")
    set(_libraries)
    foreach(_candidate IN LISTS _candidates)
        get_filename_component(_file "${_candidate}" NAME)
        string(LENGTH "${_prefix}" _prefix_length)
        string(LENGTH "${_suffix}" _suffix_length)
        string(LENGTH "${_file}" _file_length)
        math(EXPR _stem_length "${_file_length} - ${_prefix_length} - ${_suffix_length}")
        if(_stem_length LESS_EQUAL 0)
            continue()
        endif()
        string(SUBSTRING "${_file}" ${_prefix_length} ${_stem_length} _stem)
        if(_stem MATCHES "${regex}" AND NOT IS_DIRECTORY "${_candidate}")
            list(APPEND _libraries "${_candidate}")
        endif()
    endforeach()
    set(${out} "${_libraries}" PARENT_SCOPE)
endfunction()

# Make an imported target that `find_package` created in this directory visible from every directory, as the native
# usdex::* targets are. Only the directory that found a package may promote its targets.
function(_usdex_promote_imported_target target)
    get_target_property(_imported ${target} IMPORTED)
    get_target_property(_global ${target} IMPORTED_GLOBAL)
    get_target_property(_dir ${target} SOURCE_DIR)
    if(_imported AND NOT _global AND _dir STREQUAL CMAKE_CURRENT_SOURCE_DIR)
        set_property(TARGET ${target} PROPERTY IMPORTED_GLOBAL TRUE)
    endif()
endfunction()

# OpenUSD searches two plugin directories relative to the library its plug code loads from, `usd` and
# `../plugin/usd` (compiled in as PXR_BUILD_LOCATION & PXR_PLUGIN_BUILD_LOCATION), so each keeps that place relative
# to the staged libraries. That is the runtime library's directory, not the import library's: on Windows the DLLs
# may sit in bin/ beside their own `usd` directory while the import libraries stay in lib/.
# usdMtlx finds the MaterialX data libraries (the node definitions, e.g. the OpenPBR surface) through
# PXR_MTLX_STDLIB_SEARCH_PATHS or in its plugin's `resources/libraries`, so MaterialX's `libraries` directory stages there.
function(_usdex_set_usd_plugin_dirs plug_file materialx_libraries_dir)
    set(_usd_runtime_dir "${USDEX_USD_LIB_DIR}")
    if(plug_file)
        get_filename_component(_usd_runtime_dir "${plug_file}" DIRECTORY)
    endif()
    set(_plugin_dirs)
    set(_plugin_destinations)
    set(_usdmtlx_destination)
    foreach(_destination "usd" "../plugin/usd")
        get_filename_component(_dir "${_usd_runtime_dir}/${_destination}" ABSOLUTE)
        if(IS_DIRECTORY "${_dir}")
            list(APPEND _plugin_dirs "${_dir}")
            list(APPEND _plugin_destinations "${_destination}")
            if(NOT _usdmtlx_destination AND IS_DIRECTORY "${_dir}/usdMtlx/resources")
                set(_usdmtlx_destination "${_destination}/usdMtlx/resources/libraries")
                if(IS_DIRECTORY "${_dir}/usdMtlx/resources/libraries")
                    set(materialx_libraries_dir "")
                endif()
            endif()
        endif()
    endforeach()
    if(_usdmtlx_destination AND materialx_libraries_dir)
        get_filename_component(_dir "${materialx_libraries_dir}" ABSOLUTE)
        if(IS_DIRECTORY "${_dir}")
            list(APPEND _plugin_dirs "${_dir}")
            list(APPEND _plugin_destinations "${_usdmtlx_destination}")
        endif()
    endif()
    set_property(GLOBAL PROPERTY USDEX_USD_PLUGIN_DIRS "${_plugin_dirs}")
    set_property(GLOBAL PROPERTY USDEX_USD_PLUGIN_DESTINATIONS "${_plugin_destinations}")
endfunction()

# USDEX_USD_USE_PXR_CONFIG: usdex::usd::<name> wraps OpenUSD's own target of that name (usdex::usd::usd_ms its
# monolithic usd_m), so that linking it brings along what the package's targets carry, e.g. the plugin resources &
# MaterialX archives of a WebAssembly build, or a distribution's own Python linkage.
function(_usdex_import_pxr_targets runtime_targets)
    # what the package imported must resolve from every directory that links usdex::usd::*, including the dependencies
    # its config found (e.g. oneTBB & MaterialX). Python is the exception: usdex_find_python() finds it again in each
    # directory, because the version it checks a found Python against is a directory variable.
    get_property(_package_targets DIRECTORY PROPERTY IMPORTED_TARGETS)
    foreach(_target IN LISTS _package_targets)
        if(_target MATCHES "^Python3?::")
            continue()
        endif()
        if(_target IN_LIST USDEX_USD_PXR_IMPORTED_TARGETS OR _target IN_LIST PXR_LIBRARIES OR _target MATCHES "^(MaterialX|TBB::)")
            _usdex_promote_imported_target(${_target})
        endif()
    endforeach()
    set(_usd_targets)
    foreach(_lib IN LISTS PXR_LIBRARIES)
        if(NOT TARGET ${_lib})
            continue()
        endif()
        set(_name "${_lib}")
        if(_lib STREQUAL "usd_m")
            set(_name "usd_ms")
        endif()
        add_library(usdex::usd::${_name} INTERFACE IMPORTED GLOBAL)
        set_property(TARGET usdex::usd::${_name} PROPERTY INTERFACE_LINK_LIBRARIES ${_lib})
        list(APPEND _usd_targets usdex::usd::${_name})
    endforeach()
    if(NOT _usd_targets)
        message(FATAL_ERROR "usdex: OpenUSD's package at ${USDEX_USD_ROOT} exports no libraries")
    endif()

    if(EMSCRIPTEN)
        # the archives usdex_target_link_usd() links whole into executables
        set_property(GLOBAL PROPERTY USDEX_USD_WASM_ARCHIVES "${PXR_LIBRARIES}")
        # a Wasm module is self-contained: there is no runtime to stage beside it, and the plugins are embedded
        set_property(GLOBAL PROPERTY USDEX_USD_RUNTIME_TARGETS "${_usd_targets};${runtime_targets}")
        set_property(GLOBAL PROPERTY USDEX_USD_PLUGIN_DIRS "")
        set_property(GLOBAL PROPERTY USDEX_USD_PLUGIN_DESTINATIONS "")
        return()
    endif()

    # the runtime is OpenUSD's own shared libraries, and the MaterialX libraries they link
    set(_usd_runtime)
    set(_materialx_runtime)
    foreach(_lib IN LISTS PXR_LIBRARIES)
        if(NOT TARGET ${_lib})
            continue()
        endif()
        get_target_property(_type ${_lib} TYPE)
        if(_type STREQUAL "SHARED_LIBRARY")
            list(APPEND _usd_runtime ${_lib})
        endif()
        get_target_property(_links ${_lib} INTERFACE_LINK_LIBRARIES)
        foreach(_link IN LISTS _links)
            if(_link MATCHES "^MaterialX" AND TARGET ${_link})
                list(APPEND _materialx_runtime ${_link})
            endif()
        endforeach()
    endforeach()
    list(REMOVE_DUPLICATES _materialx_runtime)
    set_property(GLOBAL PROPERTY USDEX_USD_RUNTIME_TARGETS "${_usd_runtime};${runtime_targets};${_materialx_runtime}")

    set(_usd_plug_file "")
    foreach(_plug usd_m plug)
        if(TARGET ${_plug})
            get_target_property(_usd_plug_file ${_plug} LOCATION)
            break()
        endif()
    endforeach()
    _usdex_set_usd_plugin_dirs("${_usd_plug_file}" "${MATERIALX_STDLIB_DIR}")
endfunction()

function(_usdex_import_runtime_targets)
    if(WIN32)
        set(_prefix "")
        set(_suffix "${CMAKE_IMPORT_LIBRARY_SUFFIX}")
    else()
        set(_prefix "${CMAKE_SHARED_LIBRARY_PREFIX}")
        set(_suffix "${CMAKE_SHARED_LIBRARY_SUFFIX}")
    endif()
    set(_runtime_targets)

    # oneTBB: the separate package (release and/or debug), else the TBB::tbb a find_package(TBB) provided
    if(USDEX_TBB_ROOT)
        if(WIN32)
            set(_release_names tbb12)
            set(_debug_names tbb12_debug)
        else()
            set(_release_names tbb)
            set(_debug_names tbb_debug)
        endif()
        find_library(USDEX_USDLIB_tbb_RELEASE NAMES ${_release_names} PATHS "${USDEX_TBB_ROOT}/lib" NO_DEFAULT_PATH)
        find_library(USDEX_USDLIB_tbb_DEBUG NAMES ${_debug_names} PATHS "${USDEX_TBB_ROOT}/lib" NO_DEFAULT_PATH)
        if(NOT USDEX_USDLIB_tbb_RELEASE AND NOT USDEX_USDLIB_tbb_DEBUG)
            message(FATAL_ERROR "oneTBB library not found in '${USDEX_TBB_ROOT}/lib'")
        endif()
        add_library(usdex::tbb SHARED IMPORTED GLOBAL)
        set_target_properties(usdex::tbb PROPERTIES INTERFACE_INCLUDE_DIRECTORIES "${USDEX_TBB_ROOT}/include")
        # oneTBB's headers must agree with the library linked, so TBB_USE_DEBUG follows it: 1 where the debug library
        # is linked and 0 where the release one is, including a Debug build that deliberately links release oneTBB
        # (e.g. a module sharing the release wheel's OpenUSD), where oneTBB would otherwise derive 1 from _DEBUG
        if(USDEX_USDLIB_tbb_RELEASE)
            _usdex_set_imported_library(usdex::tbb "" "${USDEX_USDLIB_tbb_RELEASE}" "${USDEX_TBB_ROOT}")
            if(USDEX_USDLIB_tbb_DEBUG)
                _usdex_set_imported_library(usdex::tbb "_DEBUG" "${USDEX_USDLIB_tbb_DEBUG}" "${USDEX_TBB_ROOT}")
                set(_tbb_use_debug "$<IF:$<CONFIG:Debug>,TBB_USE_DEBUG=1,TBB_USE_DEBUG=0>")
            else()
                set(_tbb_use_debug "TBB_USE_DEBUG=0")
            endif()
        else()
            # a debug-only package serves every configuration, as linking it did before these targets existed
            _usdex_set_imported_library(usdex::tbb "" "${USDEX_USDLIB_tbb_DEBUG}" "${USDEX_TBB_ROOT}")
            set(_tbb_use_debug "TBB_USE_DEBUG=1")
        endif()
        set_property(TARGET usdex::tbb PROPERTY INTERFACE_COMPILE_DEFINITIONS "${_tbb_use_debug}")
        list(APPEND _runtime_targets usdex::tbb)
    elseif(TARGET TBB::tbb)
        # TBB::tbb is local to the directory that found it, so promote it when that is this directory, letting usdex::tbb
        # resolve from any directory. Only that directory may promote it: when a consumer found oneTBB elsewhere (e.g.
        # in its top-level directory), usdex::tbb resolves wherever the consumer's TBB::tbb is visible.
        get_target_property(_tbb_imported TBB::tbb IMPORTED)
        get_target_property(_tbb_global TBB::tbb IMPORTED_GLOBAL)
        get_target_property(_tbb_dir TBB::tbb SOURCE_DIR)
        if(_tbb_imported AND NOT _tbb_global AND _tbb_dir STREQUAL CMAKE_CURRENT_SOURCE_DIR)
            set_property(TARGET TBB::tbb PROPERTY IMPORTED_GLOBAL TRUE)
        endif()
        # TBB::tbb carries its own TBB_USE_DEBUG
        add_library(usdex::tbb INTERFACE IMPORTED GLOBAL)
        set_property(TARGET usdex::tbb PROPERTY INTERFACE_LINK_LIBRARIES TBB::tbb)
        list(APPEND _runtime_targets TBB::tbb)
    endif()
    # usdex::tbb links its import library explicitly, so oneTBB's `#pragma comment(lib, ...)` auto-link could only be
    # redundant, or wrong when it names tbb12_debug.lib for a build that links release oneTBB
    if(WIN32 AND TARGET usdex::tbb)
        set_property(TARGET usdex::tbb APPEND PROPERTY INTERFACE_COMPILE_DEFINITIONS __TBB_NO_IMPLICIT_LINKAGE=1)
    endif()

    if(USDEX_USD_USE_PXR_CONFIG)
        _usdex_import_pxr_targets("${_runtime_targets}")
        return()
    endif()

    # MaterialX: the separate package, else the OpenUSD install it was built into (e.g. by build_usd.py)
    set(_materialx_targets)
    if(USDEX_MATERIALX_ROOT)
        set(_materialx_root "${USDEX_MATERIALX_ROOT}")
        set(_materialx_lib_dir "${USDEX_MATERIALX_ROOT}/lib")
    else()
        set(_materialx_root "${USDEX_USD_ROOT}")
        set(_materialx_lib_dir "${USDEX_USD_LIB_DIR}")
    endif()
    _usdex_glob_libraries("${_materialx_lib_dir}" "^MaterialX[A-Za-z0-9]*$" _materialx_libraries)
    foreach(_library IN LISTS _materialx_libraries)
        get_filename_component(_name "${_library}" NAME_WE)
        string(LENGTH "${_prefix}" _prefix_length)
        string(SUBSTRING "${_name}" ${_prefix_length} -1 _name)
        add_library(usdex::materialx::${_name} SHARED IMPORTED GLOBAL)
        _usdex_set_imported_library(usdex::materialx::${_name} "" "${_library}" "${_materialx_root}")
        list(APPEND _materialx_targets usdex::materialx::${_name})
    endforeach()

    # OpenUSD: every library, since plugin descriptors name libraries beyond those any target links
    set(_usd_targets)
    if(USDEX_USD_MONOLITHIC)
        find_library(USDEX_USDLIB_ms NAMES "usd_usd_ms" "usd_ms" PATHS "${USDEX_USD_LIB_DIR}" NO_DEFAULT_PATH)
        if(NOT USDEX_USDLIB_ms)
            message(FATAL_ERROR "monolithic OpenUSD library (usd_usd_ms/usd_ms) not found in ${USDEX_USD_LIB_DIR}")
        endif()
        add_library(usdex::usd::usd_ms SHARED IMPORTED GLOBAL)
        _usdex_set_imported_library(usdex::usd::usd_ms "" "${USDEX_USDLIB_ms}" "${USDEX_USD_ROOT}")
        list(APPEND _usd_targets usdex::usd::usd_ms)
    else()
        # libraries are normally prefixed (libusd_tf.so); an unprefixed build is identified by its include directories
        _usdex_glob_libraries("${USDEX_USD_LIB_DIR}" "^usd_[A-Za-z0-9_]+$" _usd_libraries)
        set(_usd_prefixed ON)
        if(NOT _usd_libraries)
            set(_usd_prefixed OFF)
            file(GLOB _include_dirs LIST_DIRECTORIES true "${USDEX_USD_INCLUDE_DIR}/pxr/*/*")
            foreach(_include_dir IN LISTS _include_dirs ITEMS python)
                get_filename_component(_name "${_include_dir}" NAME)
                if(EXISTS "${USDEX_USD_LIB_DIR}/${_prefix}${_name}${_suffix}")
                    list(APPEND _usd_libraries "${USDEX_USD_LIB_DIR}/${_prefix}${_name}${_suffix}")
                endif()
            endforeach()
        endif()
        foreach(_library IN LISTS _usd_libraries)
            get_filename_component(_name "${_library}" NAME_WE)
            string(LENGTH "${_prefix}" _prefix_length)
            string(SUBSTRING "${_name}" ${_prefix_length} -1 _name)
            if(_usd_prefixed)
                string(SUBSTRING "${_name}" 4 -1 _name)
            endif()
            add_library(usdex::usd::${_name} SHARED IMPORTED GLOBAL)
            _usdex_set_imported_library(usdex::usd::${_name} "" "${_library}" "${USDEX_USD_ROOT}")
            list(APPEND _usd_targets usdex::usd::${_name})
        endforeach()
    endif()
    if(NOT _usd_targets)
        message(FATAL_ERROR "usdex: no OpenUSD libraries found in ${USDEX_USD_LIB_DIR}")
    endif()

    # OpenUSD's public headers inline TBB, so anything linking OpenUSD links TBB too
    foreach(_target IN LISTS _usd_targets)
        set_target_properties(${_target} PROPERTIES INTERFACE_INCLUDE_DIRECTORIES "${USDEX_USD_INCLUDE_DIR}")
        if(TARGET usdex::tbb)
            set_property(TARGET ${_target} APPEND PROPERTY INTERFACE_LINK_LIBRARIES usdex::tbb)
        endif()
    endforeach()

    # Each OpenUSD library carries the MaterialX libraries it loads (e.g. usdMtlx, or usd_ms, which loads them although
    # nothing that links it does), so link closures reach them. Only those belong to the runtime: the others, some of
    # which pull in GL and X11, stay available as targets. Without the binary tools to read the dependencies (Windows),
    # the libraries that always need MaterialX carry its core and format libraries.
    set(_materialx_sonames)
    foreach(_target IN LISTS _materialx_targets)
        get_target_property(_soname ${_target} IMPORTED_SONAME)
        list(APPEND _materialx_sonames "${_soname}")
    endforeach()
    set(_materialx_runtime)
    foreach(_target IN LISTS _usd_targets)
        get_target_property(_dependencies ${_target} USDEX_LIBRARY_DEPENDENCIES)
        set(_materialx_linked)
        # NOTFOUND when the dependencies couldn't be read, or <var>-NOTFOUND had the property never been set
        if(_dependencies MATCHES "NOTFOUND$")
            if(_target MATCHES "^usdex::usd::(usd_ms|usdMtlx)$")
                foreach(_name MaterialXCore MaterialXFormat)
                    if(TARGET usdex::materialx::${_name})
                        list(APPEND _materialx_linked usdex::materialx::${_name})
                    endif()
                endforeach()
            endif()
        else()
            foreach(_dependency IN LISTS _dependencies)
                list(FIND _materialx_sonames "${_dependency}" _index)
                if(_index GREATER -1)
                    list(GET _materialx_targets ${_index} _materialx_target)
                    list(APPEND _materialx_linked ${_materialx_target})
                endif()
            endforeach()
        endif()
        if(_materialx_linked)
            set_property(TARGET ${_target} APPEND PROPERTY INTERFACE_LINK_LIBRARIES ${_materialx_linked})
            list(APPEND _materialx_runtime ${_materialx_linked})
        endif()
    endforeach()
    list(REMOVE_DUPLICATES _materialx_runtime)
    list(PREPEND _runtime_targets ${_usd_targets})
    list(APPEND _runtime_targets ${_materialx_runtime})

    set_property(GLOBAL PROPERTY USDEX_USD_RUNTIME_TARGETS "${_runtime_targets}")

    set(_usd_plug_file "")
    foreach(_plug usdex::usd::usd_ms usdex::usd::plug)
        if(TARGET ${_plug})
            get_target_property(_usd_plug_file ${_plug} IMPORTED_LOCATION)
            break()
        endif()
    endforeach()
    _usdex_set_usd_plugin_dirs("${_usd_plug_file}" "${_materialx_root}/libraries")
endfunction()

if(TARGET usdex_usd_headers)
    _usdex_import_runtime_targets()
endif()

# usdex_get_usd_runtime(<targets_var> [<plugin_dirs_var> [<plugin_destinations_var>]])
# The complete OpenUSD runtime this package located, for consumers that stage or install it: every usdex::usd::*
# target, usdex::tbb (or the TBB::tbb behind it), and the usdex::materialx::* targets OpenUSD links, plus the OpenUSD
# plugin directories and the MaterialX data libraries. Each directory has a matching destination relative to the
# directory the OpenUSD runtime libraries are staged in (`usd`, `../plugin/usd` and `usd/usdMtlx/resources/libraries`),
# where OpenUSD looks for it, so each one stages on its own.
function(usdex_get_usd_runtime targets_var)
    get_property(_targets GLOBAL PROPERTY USDEX_USD_RUNTIME_TARGETS)
    set(${targets_var} "${_targets}" PARENT_SCOPE)
    if(ARGC GREATER 1)
        get_property(_plugin_dirs GLOBAL PROPERTY USDEX_USD_PLUGIN_DIRS)
        set(${ARGV1} "${_plugin_dirs}" PARENT_SCOPE)
    endif()
    if(ARGC GREATER 2)
        get_property(_plugin_destinations GLOBAL PROPERTY USDEX_USD_PLUGIN_DESTINATIONS)
        set(${ARGV2} "${_plugin_destinations}" PARENT_SCOPE)
    endif()
endfunction()

# What a Python-enabled OpenUSD's public headers require at link time of whatever compiles against them, appended to
# `target` with `scope` (PRIVATE for a target, INTERFACE for usdex::core & usdex::rtx). Every source file including them
# references OpenUSD's Python library (a pxr_boost::python converter registration), even code calling no OpenUSD API.
# Executables also link libpython: under USDEX_PY_UNDEFINED_DYNAMIC_LOOKUP that library leaves Python to the host process,
# and as the executable rarely calls libpython itself, a linker that drops unreferenced libraries (--as-needed, ld64's
# -dead_strip_dylibs) must be told to keep it. Requires Python3::Python, so call usdex_find_python() first.
function(_usdex_link_usd_python target scope)
    # monolithic builds embed the bindings in usd_ms, so there is no separate library to link there
    if(USDEX_USD_MONOLITHIC)
        target_link_libraries(${target} ${scope} usdex::usd::usd_ms)
    elseif(TARGET usdex::usd::python)
        target_link_libraries(${target} ${scope} usdex::usd::python)
    endif()
    set(_exe "$<STREQUAL:$<TARGET_PROPERTY:TYPE>,EXECUTABLE>")
    target_link_libraries(${target} ${scope} "$<${_exe}:Python3::Python>")
    get_target_property(_python_type Python3::Python TYPE)
    if(USDEX_PY_UNDEFINED_DYNAMIC_LOOKUP AND NOT _python_type STREQUAL "STATIC_LIBRARY")
        if(APPLE)
            target_link_options(${target} ${scope} "$<${_exe}:LINKER:-needed_library,$<TARGET_FILE:Python3::Python>>")
        elseif(NOT WIN32 AND NOT EMSCRIPTEN)
            target_link_options(${target} ${scope} "$<${_exe}:LINKER:--push-state,--no-as-needed,$<TARGET_FILE:Python3::Python>,--pop-state>")
        endif()
    endif()
endfunction()

# Link the named OpenUSD libraries into `target` (handles `usd_`-prefixed and unprefixed names). Monolithic
# builds ignore the names and link the single usd_ms. A Python-enabled OpenUSD additionally requires the Python
# development files; USDEX_PYTHON_ROOT lets consumers point the helper at that runtime. When targeting WebAssembly every
# executable must call it, even one that names no library, so that the OpenUSD archives are linked whole.
function(usdex_target_link_usd target)
    if(NOT TARGET usdex_usd_headers)
        message(FATAL_ERROR "usdex_target_link_usd(${target}) needs OpenUSD: set -DUSDEX_USD_ROOT=<usd-install> or add it to CMAKE_PREFIX_PATH.")
    endif()
    # link through the imported targets so the closure (TBB, and MaterialX for usd_ms) is discoverable from `target`
    if(USDEX_USD_MONOLITHIC)
        target_link_libraries(${target} PRIVATE usdex::usd::usd_ms)
    else()
        foreach(_name ${ARGN})
            if(NOT TARGET usdex::usd::${_name})
                message(FATAL_ERROR "OpenUSD library '${_name}' (usd_${_name}/${_name}) not found in ${USDEX_USD_LIB_DIR}")
            endif()
            target_link_libraries(${target} PRIVATE usdex::usd::${_name})
        endforeach()
    endif()

    # WebAssembly links static archives, from which the linker drops every object nothing references, including the
    # registry functions that register OpenUSD's schemas, file formats & plugins. So an executable links each one whole.
    if(EMSCRIPTEN)
        get_target_property(_usdex_target_type ${target} TYPE)
        if(_usdex_target_type STREQUAL "EXECUTABLE")
            # The archives are linked plainly through usdex::usd::<library> too, which CMake only allows alongside
            # WHOLE_ARCHIVE from 4.2
            if(CMAKE_VERSION VERSION_LESS "4.2")
                message(FATAL_ERROR "Linking OpenUSD into the WebAssembly executable ${target} requires CMake 4.2 or newer, not ${CMAKE_VERSION}")
            endif()
            get_property(_usdex_archives GLOBAL PROPERTY USDEX_USD_WASM_ARCHIVES)
            foreach(_archive IN LISTS _usdex_archives)
                target_link_libraries(${target} PRIVATE "$<LINK_LIBRARY:WHOLE_ARCHIVE,${_archive}>")
            endforeach()
        endif()
    endif()

    # USD's public headers inline TBB, so executables must link it, even when they name no OpenUSD library. usdex::tbb
    # carries the release and debug locations, so each configuration links the matching one, along with the
    # TBB_USE_DEBUG that agrees with it.
    if(TARGET usdex::tbb)
        target_link_libraries(${target} PRIVATE usdex::tbb)
    endif()

    # a Python-enabled OpenUSD reaches Python.h from its public headers (VtValue -> TfPyObjWrapper), so consumers
    # of those headers need the development files whether or not they build bindings
    if(USDEX_USD_WITH_PYTHON)
        # the bindings pin an ABI; without them any Python the OpenUSD distribution accepts will do
        set(_usdex_python_version "")
        if(USDEX_BUILD_PYTHON_BINDINGS)
            set(_usdex_python_version "${USDEX_PYTHON_VERSION}")
        endif()
        if(DEFINED USDEX_PACKAGE_PYTHON_VERSION)
            set(_usdex_python_version "${USDEX_PACKAGE_PYTHON_VERSION}")
        endif()
        usdex_find_python("${_usdex_python_version}")

        _usdex_link_usd_python(${target} PRIVATE)

        # an extension module resolves libpython from the interpreter that loads it and must not link its own. With
        # USDEX_PY_UNDEFINED_DYNAMIC_LOOKUP (the counterpart of OpenUSD's PXR_PY_UNDEFINED_DYNAMIC_LOOKUP) shared
        # libraries do the same and only executables link libpython: required when the interpreter statically links
        # Python (e.g. python-build-standalone / uv on macOS), where a linked libpython is a second, uninitialized runtime
        get_target_property(_usdex_target_type ${target} TYPE)
        if(_usdex_target_type STREQUAL "MODULE_LIBRARY"
            OR (USDEX_PY_UNDEFINED_DYNAMIC_LOOKUP AND NOT _usdex_target_type STREQUAL "EXECUTABLE"))
            target_link_libraries(${target} PRIVATE Python3::Module)
        elseif(NOT _usdex_target_type STREQUAL "EXECUTABLE")
            # executables get libpython from _usdex_link_usd_python() above
            target_link_libraries(${target} PRIVATE Python3::Python)
        endif()
    endif()
endfunction()
