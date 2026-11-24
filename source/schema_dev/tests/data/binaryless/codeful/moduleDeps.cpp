// SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
// SPDX-License-Identifier: Apache-2.0
//
// The library dependencies of the codeful parity test schema, as usdInitSchema provides them for a codeful schema

#include "pxr/pxr.h"
#include "pxr/base/tf/registryManager.h"
#include "pxr/base/tf/scriptModuleLoader.h"
#include "pxr/base/tf/token.h"

#include <vector>

PXR_NAMESPACE_OPEN_SCOPE

TF_REGISTRY_FUNCTION(TfScriptModuleLoader)
{
    // the direct dependencies of this library, whose Python modules load before its own
    const std::vector<TfToken> reqs = { TfToken("sdf"), TfToken("tf"), TfToken("usd"), TfToken("usdGeom"), TfToken("vt") };
    TfScriptModuleLoader::GetInstance().RegisterLibrary(TfToken("usdexParity"), TfToken("UsdexParity"), reqs);
}

PXR_NAMESPACE_CLOSE_SCOPE
