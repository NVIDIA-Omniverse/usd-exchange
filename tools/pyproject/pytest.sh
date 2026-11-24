#!/bin/bash
# SPDX-FileCopyrightText: Copyright (c) 2025-2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

set -e

# Usage: pytest.sh <test_root> <suite>, where the suite selects the wheel's extras & the tests to run with them:
#   whl             the core & rtx tests, with the test extra
#   schema_dev_whl  the usdexGenSchema tests, with the test & schema-dev extras
SUITE="$2"

# Run from the repo root so relative paths match the rest of the tooling
cd "$(dirname "${BASH_SOURCE[0]}")/../.."

case "$SUITE" in
    whl)
        EXTRAS="test"
        TESTS=(source/core/tests/unittest source/rtx/tests/unittest)
        ;;
    schema_dev_whl)
        EXTRAS="test,schema-dev"
        TESTS=(source/schema_dev/tests/unittest)
        ;;
    *)
        echo "Unknown suite '$SUITE', expected 'whl' or 'schema_dev_whl'"
        exit 1
        ;;
esac
VENV="./_build/tests/venv-$SUITE"

# Isolate the wheel under test: ensure the native build tree is not imported over the pip-installed wheel
unset PYTHONPATH

# Add our token's index to uv's native UV_EXTRA_INDEX_URL when set, appending to any the environment already provides
if [ -n "$USDEX_UV_EXTRA_INDEX_URL" ]; then
    export UV_EXTRA_INDEX_URL="${UV_EXTRA_INDEX_URL:+$UV_EXTRA_INDEX_URL }$USDEX_UV_EXTRA_INDEX_URL"
fi

# Pin the extras' dependencies when requested, otherwise they resolve to the newest releases the extras accept
PINS=()
if [ -n "$USDEX_USD_VALIDATION_VERSION" ]; then
    PINS+=("usd-validation-nvidia==$USDEX_USD_VALIDATION_VERSION")
fi
if [ -n "$USDEX_JINJA2_VERSION" ]; then
    PINS+=("jinja2==$USDEX_JINJA2_VERSION")
fi

# (Re)create a clean venv with uv, then install the built wheel(s) with the suite's extras
rm -rf "$VENV"
./repo.sh uv -- venv --python ./_build/target-deps/python/python3 "$VENV"
for wheel in _build/packages/*.whl; do
    ./repo.sh uv -- pip install --python "$VENV/bin/python" "${wheel}[${EXTRAS}]" "${PINS[@]}"
done

# Verify the usd-exchange modules import from the installed wheel (test venv),
# not a build-tree leak that could mask a broken wheel binary.
"$VENV/bin/python" tools/pyproject/check_wheel_imports.py

# The Python packages of binaryless schemas must also work with OpenUSD's own usd-core wheel, without usd-exchange.
# usd-core has no Linux wheels for aarch64.
if [ "$SUITE" == "schema_dev_whl" ] && [ "$(uname -m)" == "x86_64" ]; then
    USD_CORE_VENV="./_build/tests/venv-usd-core"
    USD_CORE_VERSION=$("$VENV/bin/python" tools/pyproject/print_usd_version.py)
    rm -rf "$USD_CORE_VENV"
    ./repo.sh uv -- venv --python ./_build/target-deps/python/python3 "$USD_CORE_VENV"
    ./repo.sh uv -- pip install --python "$USD_CORE_VENV/bin/python" "usd-core==$USD_CORE_VERSION"
    export USDEX_USD_CORE_PYTHON="$(pwd)/$USD_CORE_VENV/bin/python"
fi

# Run the tests with the venv interpreter
for tests in "${TESTS[@]}"; do
    "$VENV/bin/python" -m unittest discover -v -s "$tests"
done
