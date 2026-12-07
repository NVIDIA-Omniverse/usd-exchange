// SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
// SPDX-License-Identifier: Apache-2.0

#include <usdex/test/ScopedDiagnosticChecker.h>

#include <pxr/base/plug/plugin.h>
#include <pxr/base/plug/registry.h>
#include <pxr/base/tf/type.h>
#include <pxr/usd/sdr/registry.h>

#include <doctest/doctest.h>

using namespace usdex::test;
using namespace pxr;

TEST_CASE("Sdr discovery runs without diagnostics")
{
    // The usd-minimal flavors' monolithic OpenUSD compiles in usdHydra's discovery plugin, which needs its own plugin's
    // shader definitions. The modular flavors only define the type when usdHydra's plugInfo.json is present.
    if (!TfType::FindByName("UsdHydraDiscoveryPlugin").IsUnknown())
    {
        PlugPluginPtr plugin = PlugRegistry::GetInstance().GetPluginWithName("usdHydra");
        REQUIRE(plugin);
        CHECK(!PlugFindPluginResource(plugin, "shaders/shaderDefs.usda").empty());
    }

    SdrShaderNodeConstPtr node = nullptr;
    {
        ScopedDiagnosticChecker check;
        node = SdrRegistry::GetInstance().GetShaderNodeByIdentifier(TfToken("UsdPreviewSurface"));
    }
    CHECK(node);
}
