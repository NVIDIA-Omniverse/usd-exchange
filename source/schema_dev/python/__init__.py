# SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""
`usdex.schema_dev <https://docs.omniverse.nvidia.com/usd/code-docs/usd-exchange-sdk/latest/docs/python-usdex-schema_dev.html>`_ provides tools
for developing `OpenUSD <https://openusd.org/release/index.html>`_ schemas, as described in
`usdexGenSchema <https://docs.omniverse.nvidia.com/usd/code-docs/usd-exchange-sdk/latest/docs/devtools.html#usdexgenschema>`_.
"""

__all__ = [
    "genSchema",
]

from ._GenSchema import genSchema
