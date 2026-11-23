# SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Print the OpenUSD release of the pxr modules in this environment, as the version of the matching usd-core wheel, e.g. 26.8"""

from pxr import Usd

print(".".join(str(part) for part in Usd.GetVersion()[1:]))
