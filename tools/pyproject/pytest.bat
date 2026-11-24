@echo off
REM SPDX-FileCopyrightText: Copyright (c) 2025-2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
REM SPDX-License-Identifier: Apache-2.0

setlocal

REM Usage: pytest.bat <test_root> <suite>, where the suite selects the wheel's extras & the tests to run with them:
REM   whl             the core & rtx tests, with the test extra
REM   schema_dev_whl  the usdexGenSchema tests, with the test & schema-dev extras
set "SUITE=%~2"

REM Run from the repo root so relative paths match the rest of the tooling
cd /d "%~dp0..\.."

if "%SUITE%"=="whl" (
    set "EXTRAS=test"
    set "TESTS=source\core\tests\unittest source\rtx\tests\unittest"
) else if "%SUITE%"=="schema_dev_whl" (
    set "EXTRAS=test,schema-dev"
    set "TESTS=source\schema_dev\tests\unittest"
) else (
    echo Unknown suite '%SUITE%', expected 'whl' or 'schema_dev_whl'
    exit /b 1
)
set "VENV=.\_build\tests\venv-%SUITE%"

REM Isolate the wheel under test: ensure the native build tree is not imported over the pip-installed wheel.
set PYTHONPATH=

REM Add our token's index to uv's native UV_EXTRA_INDEX_URL when set, appending to any the environment already provides
if not "%USDEX_UV_EXTRA_INDEX_URL%"=="" (
    if defined UV_EXTRA_INDEX_URL (
        set "UV_EXTRA_INDEX_URL=%UV_EXTRA_INDEX_URL% %USDEX_UV_EXTRA_INDEX_URL%"
    ) else (
        set "UV_EXTRA_INDEX_URL=%USDEX_UV_EXTRA_INDEX_URL%"
    )
)

REM Pin the extras' dependencies when requested, otherwise they resolve to the newest releases the extras accept
set VALIDATOR=
if not "%USDEX_USD_VALIDATION_VERSION%"=="" (
    set VALIDATOR="usd-validation-nvidia==%USDEX_USD_VALIDATION_VERSION%"
)
set JINJA2=
if not "%USDEX_JINJA2_VERSION%"=="" (
    set JINJA2="jinja2==%USDEX_JINJA2_VERSION%"
)

REM (Re)create a clean venv with repo_man's vendored uv, then install the built wheel(s) with the suite's extras.
if exist "%VENV%" (
    rd /s /q "%VENV%"
)
call .\repo.bat uv -- venv --python .\_build\target-deps\python\python.exe "%VENV%"
if errorlevel 1 exit /b 1
for %%f in ("_build\packages\*.whl") do (
    call .\repo.bat uv -- pip install --python "%VENV%\Scripts\python.exe" "%%f[%EXTRAS%]" %VALIDATOR% %JINJA2%
    if errorlevel 1 exit /b 1
)

REM Verify the usd-exchange modules import from the installed wheel, not a build-tree leak that could mask a broken wheel binary.
"%VENV%\Scripts\python.exe" tools\pyproject\check_wheel_imports.py
if errorlevel 1 exit /b 1

REM The Python packages of binaryless schemas must also work with OpenUSD's own usd-core wheel, without usd-exchange
if not "%SUITE%"=="schema_dev_whl" goto :tests
set "USD_CORE_VENV=.\_build\tests\venv-usd-core"
for /f "delims=" %%v in ('"%VENV%\Scripts\python.exe" tools\pyproject\print_usd_version.py') do set "USD_CORE_VERSION=%%v"
if exist "%USD_CORE_VENV%" (
    rd /s /q "%USD_CORE_VENV%"
)
call .\repo.bat uv -- venv --python .\_build\target-deps\python\python.exe "%USD_CORE_VENV%"
if errorlevel 1 exit /b 1
call .\repo.bat uv -- pip install --python "%USD_CORE_VENV%\Scripts\python.exe" "usd-core==%USD_CORE_VERSION%"
if errorlevel 1 exit /b 1
set "USDEX_USD_CORE_PYTHON=%CD%\_build\tests\venv-usd-core\Scripts\python.exe"

:tests
REM Run the tests with the venv interpreter
for %%t in (%TESTS%) do (
    "%VENV%\Scripts\python.exe" -m unittest discover -v -s %%t
    if errorlevel 1 exit /b 1
)

endlocal
