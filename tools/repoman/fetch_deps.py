# SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Fetch the packman dependencies configured under [repo_fetch_deps].

Shared tool for pulling packman dependency files with the platform/abi/config tokens resolved, & staging the PyPI packages that the
build itself runs.
"""

import argparse
import os
from typing import Callable, Dict

import omni.repo.man
import packmanapi


def fetch_dependencies(config: Dict, build_config: str) -> Dict:
    """Pull the configured packman files, returning packman's resolved package info keyed by dependency name.

    Everything is pulled for the canonical packman platform (linux-x86_64, windows-x86_64, ...) so that a package's
    `platforms="..."` filter matches. The abi-specific package variant is selected via the ${platform_target_abi}
    token in the target files' version strings, not via the pull platform.
    """
    fetch_cfg = config.get("repo_fetch_deps", {}).get("fetch", {})

    tokens = omni.repo.man.get_tokens()
    tokens["config"] = build_config
    tokens["platform_host"] = tokens["platform"]
    tokens["platform_target"] = tokens["platform"]
    tokens["platform_target_abi"] = omni.repo.man.get_abi_platform_translation(tokens["platform"], tokens.get("abi", "2.35"))

    files = fetch_cfg.get("packman_target_files_to_pull", []) + fetch_cfg.get("packman_host_files_to_pull", [])

    pulled: Dict = {}
    for dep_file in files:
        path = omni.repo.man.resolve_tokens(dep_file, extra_tokens=tokens)
        if not os.path.exists(path):  # some dependency files are optional
            continue
        result = packmanapi.pull(path, platform=tokens["platform"], tokens=tokens, return_extra_info=True)
        pulled.update(result)
    stage_host_python_packages(config)
    return pulled


def stages_jinja2(config: Dict) -> bool:
    """Whether fetching the dependencies stages Jinja2, which only the SDK's own build sets, & which usd-minimal has no Python for"""
    return bool(config.get("repo_fetch_deps", {}).get("stage_jinja2", False)) and omni.repo.man.resolve_tokens("${python_ver}") != "0"


def stage_host_python_packages(config: Dict):
    """Install Jinja2 into _build/host-deps/jinja2, as the build generates the parity test schema with usdexGenSchema while configuring.

    It is a tool of the build, rather than a dependency of what it builds, so it is not in the packman dependencies it returns, which the
    all-deps manifest lists. Other repositories that run this tool have no use for it, or for the SDK's Python that installs it.
    """
    if not stages_jinja2(config):
        return
    root = omni.repo.man.resolve_tokens("$root")
    python = f"{root}/_build/target-deps/python/python{omni.repo.man.resolve_tokens('${exe_ext}')}"
    version = config["repo_install_usdex"]["jinja2_version"]
    extraIndex = omni.repo.man.resolve_tokens("${uv_extra_index_url}")
    uvInstall = [str(omni.repo.man.get_uv()), "pip", "install", "--no-config", f"--python={python}", f"--target={root}/_build/host-deps/jinja2"]
    if extraIndex and not extraIndex.startswith("${"):
        uvInstall += ["--extra-index-url", extraIndex]
    uvInstall.append(f"jinja2=={version}")
    omni.repo.man.run_process(uvInstall, exit_on_error=True)


def setup_repo_tool(parser: argparse.ArgumentParser, config: Dict) -> Callable:
    toolConfig = config.get("repo_fetch_deps", {})
    if not toolConfig.get("enabled", True):
        return None

    parser.description = "Fetch the packman dependencies configured under [repo_fetch_deps]."
    omni.repo.man.add_config_arg(parser)

    def run_repo_tool(options: argparse.Namespace, config: Dict):
        fetch_dependencies(config, options.config)

    return run_repo_tool
