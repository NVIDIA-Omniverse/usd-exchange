// SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
// SPDX-License-Identifier: Apache-2.0

#include "usdexParity/parityDriveAPI.h"
#include "usdexParity/parityInfoAPI.h"
#include "usdexParity/paritySensorAPI.h"
#include "usdexParity/parityShape.h"
#include "usdexParity/rig.h"
#include "usdexParity/tokens.h"
#ifdef USDEX_PARITY_DERIVED_PLUGIN_DIR
#include "usdexParityDerived/legacyBase.h"
#include "usdexParityDerived/legacyThing.h"
#include "usdexParityDerived/rig.h"
#endif

#include <pxr/base/arch/systemInfo.h>
#include <pxr/base/gf/matrix4d.h>
#include <pxr/base/gf/quatf.h>
#include <pxr/base/gf/vec3f.h>
#include <pxr/base/plug/registry.h>
#include <pxr/base/tf/pathUtils.h>
#include <pxr/base/tf/stringUtils.h>
#include <pxr/base/vt/array.h>
#include <pxr/usd/sdf/assetPath.h>
#include <pxr/usd/usd/schemaRegistry.h>
#include <pxr/usd/usd/stage.h>
#include <pxr/usd/usdGeom/gprim.h>
#include <pxr/usd/usdGeom/xform.h>

#define DOCTEST_CONFIG_IMPLEMENT // we will be supplying main()
#include <doctest/doctest.h>

#include <cstdio>
#include <iostream>
#include <string>
#include <vector>

PXR_NAMESPACE_USING_DIRECTIVE

int main(int argc, char** argv)
{
    // each variant of the schema's plugin is installed beside the executable that tests it
    std::string executableDir = TfGetPathName(ArchGetExecutablePath());
    std::vector<std::string> pluginDirs = { TfStringCatPaths(executableDir, USDEX_PARITY_PLUGIN_DIR) };
#ifdef USDEX_PARITY_DERIVED_PLUGIN_DIR
    pluginDirs.push_back(TfStringCatPaths(executableDir, USDEX_PARITY_DERIVED_PLUGIN_DIR));
#endif
    PlugRegistry::GetInstance().RegisterPlugins(pluginDirs);

    doctest::Context context;
    context.applyCommandLine(argc, argv);
    int result = context.run();
    // OpenUSD's worker threads can outlive main(), and with the Windows debug CRT, the process can then end during its
    // shutdown before the CRT flushes stdout, which would lose the output that repo_test parses
    std::cout.flush();
    std::fflush(stdout);
    return result;
}

TEST_CASE("TfTypes")
{
    REQUIRE(PlugRegistry::GetInstance().GetPluginWithName("usdexParity"));

    TfType rigType = TfType::Find<UsdexParityRig>();
    CHECK(rigType.GetTypeName() == "UsdexParityRig");
    CHECK(rigType.IsA<UsdexParityParityBase>());
    CHECK(rigType.IsA<UsdGeomXform>());
    CHECK(TfType::Find<UsdexParityParityShape>().IsA<UsdGeomGprim>());
    CHECK(TfType::Find<UsdexParityParitySensorAPI>().IsA<UsdAPISchemaBase>());
    CHECK(TfType::Find<UsdexParityParityDriveAPI>().IsA<UsdAPISchemaBase>());
    CHECK(TfType::Find<UsdexParityParityInfoAPI>().IsA<UsdAPISchemaBase>());

    CHECK(UsdSchemaRegistry::GetSchemaTypeName<UsdexParityRig>() == TfToken("ParityRig"));
    CHECK(UsdSchemaRegistry::GetSchemaTypeName<UsdexParityParityDriveAPI>() == TfToken("ParityDriveAPI"));
    CHECK(UsdSchemaRegistry::GetSchemaKind(rigType) == UsdSchemaKind::ConcreteTyped);
    CHECK(UsdSchemaRegistry::GetSchemaKind(TfType::Find<UsdexParityParityBase>()) == UsdSchemaKind::AbstractTyped);
    CHECK(UsdSchemaRegistry::GetSchemaKind(TfType::Find<UsdexParityParitySensorAPI>()) == UsdSchemaKind::SingleApplyAPI);
    CHECK(UsdSchemaRegistry::GetSchemaKind(TfType::Find<UsdexParityParityDriveAPI>()) == UsdSchemaKind::MultipleApplyAPI);
    CHECK(UsdSchemaRegistry::GetSchemaKind(TfType::Find<UsdexParityParityInfoAPI>()) == UsdSchemaKind::NonAppliedAPI);

    // copied, as the classes declare the constants without defining them
    CHECK(UsdSchemaKind(UsdexParityRig::schemaKind) == UsdSchemaKind::ConcreteTyped);
    CHECK(UsdSchemaKind(UsdexParityParityDriveAPI::schemaKind) == UsdSchemaKind::MultipleApplyAPI);
}

TEST_CASE("Tokens")
{
    CHECK(UsdexParityTokens->parityRigCount == TfToken("parity:rig:count"));
    CHECK(UsdexParityTokens->auto_ == TfToken("auto"));
    CHECK(UsdexParityTokens->parityDrive == TfToken("parityDrive"));
    CHECK(UsdexParityTokens->parityDrive_MultipleApplyTemplate_Stiffness == TfToken("parityDrive:__INSTANCE_NAME__:stiffness"));
    CHECK(UsdexParityTokens->parityLibraryToken == TfToken("parityLibraryToken"));
    CHECK(UsdexParityTokens->rigToken == TfToken("rigToken"));
    CHECK(UsdexParityTokens->ParityRig == TfToken("ParityRig"));
    CHECK(UsdexParityTokens->allTokens.size() == 39);
}

TEST_CASE("Typed schemas")
{
    UsdStageRefPtr stage = UsdStage::CreateInMemory();
    CHECK(!UsdexParityRig::Define(UsdStagePtr(), SdfPath("/rig")));

    UsdexParityRig rig = UsdexParityRig::Define(stage, SdfPath("/rig"));
    REQUIRE(rig);
    CHECK(rig.GetPrim().GetTypeName() == TfToken("ParityRig"));
    CHECK(rig.GetPrim().IsA<UsdexParityRig>());
    CHECK(rig.GetPrim().IsA<UsdexParityParityBase>());
    CHECK(rig.GetPrim().IsA<UsdGeomXform>());
    CHECK(rig.GetSchemaKind() == UsdSchemaKind::ConcreteTyped);
    CHECK(rig.IsConcrete());
    CHECK(rig.IsTyped());
    CHECK(!rig.IsAPISchema());
    CHECK(rig.GetSchemaClassPrimDefinition() != nullptr);
    CHECK(rig.GetXformOpOrderAttr());
    CHECK(UsdexParityParityBase(rig.GetPrim()));
    CHECK(UsdexParityParityBase(rig.GetPrim()).GetSchemaClassPrimDefinition() == nullptr);

    CHECK(UsdexParityRig::Get(stage, SdfPath("/rig")));
    CHECK(!UsdexParityRig::Get(stage, SdfPath("/missing")));
    UsdGeomXform xform = UsdGeomXform::Define(stage, SdfPath("/xform"));
    CHECK(!UsdexParityRig(xform.GetPrim()));
    CHECK(!UsdexParityParityBase(xform.GetPrim()));
    CHECK(!UsdexParityRig());

    UsdexParityParityShape shape = UsdexParityParityShape::Define(stage, SdfPath("/shape"));
    REQUIRE(shape);
    CHECK(shape.GetPrim().IsA<UsdGeomGprim>());
    CHECK(shape.GetDisplayColorAttr());
    GfHalf size;
    CHECK(shape.GetParityShapeSizeAttr().Get(&size));
    CHECK(size == GfHalf(2.0f));
}

TEST_CASE("Schema attribute names")
{
    const TfTokenVector& baseNames = UsdexParityParityBase::GetSchemaAttributeNames(false);
    CHECK(baseNames == TfTokenVector{ UsdexParityTokens->parityBaseMass, UsdexParityTokens->parityBaseMode });

    TfTokenVector expected = UsdGeomXform::GetSchemaAttributeNames(true);
    expected.insert(expected.end(), baseNames.begin(), baseNames.end());
    CHECK(UsdexParityParityBase::GetSchemaAttributeNames(true) == expected);

    const TfTokenVector& rigNames = UsdexParityRig::GetSchemaAttributeNames(false);
    CHECK(rigNames.size() == 12);
    CHECK(rigNames.front() == UsdexParityTokens->parityRigCount);
    CHECK(rigNames.back() == UsdexParityTokens->parityRigRenamed);
    CHECK(UsdexParityRig::GetSchemaAttributeNames(true).size() == expected.size() + rigNames.size());

    CHECK(UsdexParityParityDriveAPI::GetSchemaAttributeNames(false).size() == 2);
    CHECK(
        UsdexParityParityDriveAPI::GetSchemaAttributeNames(false, TfToken("x")) ==
        TfTokenVector{ TfToken("parityDrive:x:stiffness"), TfToken("parityDrive:x:type") }
    );
    CHECK(UsdexParityParitySensorAPI::GetSchemaAttributeNames(true) == UsdexParityParitySensorAPI::GetSchemaAttributeNames(false));
}

TEST_CASE("Attributes")
{
    UsdStageRefPtr stage = UsdStage::CreateInMemory();
    UsdexParityRig rig = UsdexParityRig::Define(stage, SdfPath("/rig"));

    // fallbacks
    double mass = 0.0;
    CHECK(rig.GetParityBaseMassAttr().Get(&mass));
    CHECK(mass == 1.5);
    TfToken mode;
    CHECK(rig.GetParityBaseModeAttr().Get(&mode));
    CHECK(mode == UsdexParityTokens->auto_);
    CHECK(rig.GetParityBaseModeAttr().GetVariability() == SdfVariabilityUniform);
    int count = 0;
    CHECK(rig.GetParityRigCountAttr().Get(&count));
    CHECK(count == 3);
    bool enabled = false;
    CHECK(rig.GetParityRigEnabledAttr().Get(&enabled));
    CHECK(enabled);
    std::string label;
    CHECK(rig.GetParityRigLabelAttr().Get(&label));
    CHECK(label == "rig");
    SdfAssetPath texture;
    CHECK(!rig.GetParityRigTextureAttr().Get(&texture));
    CHECK(rig.CreateParityRigTextureAttr(VtValue(SdfAssetPath("./texture.png"))));
    CHECK(rig.GetParityRigTextureAttr().Get(&texture));
    CHECK(texture.GetAssetPath() == "./texture.png");
    GfVec3f offset;
    CHECK(rig.GetParityRigOffsetAttr().Get(&offset));
    CHECK(offset == GfVec3f(1, 2, 3));
    GfVec3f tint;
    CHECK(rig.GetParityRigTintAttr().Get(&tint));
    CHECK(tint == GfVec3f(0.5f, 0.25f, 0.125f));
    VtVec3fArray points;
    CHECK(rig.GetParityRigPointsAttr().Get(&points));
    CHECK(points == VtVec3fArray{ GfVec3f(0, 0, 0), GfVec3f(1, 1, 1) });
    GfMatrix4d frame;
    CHECK(rig.GetParityRigFrameAttr().Get(&frame));
    CHECK(frame == GfMatrix4d(1.0));
    GfQuatf orientation;
    CHECK(rig.GetParityRigOrientationAttr().Get(&orientation));
    CHECK(orientation == GfQuatf(1, 0, 0, 0));
    VtVec2fArray uvs;
    CHECK(!rig.GetParityRigUvsAttr().Get(&uvs));
    VtTokenArray tags;
    CHECK(rig.GetParityRigTagsAttr().Get(&tags));
    CHECK(tags == VtTokenArray{ TfToken("a"), TfToken("b") });
    CHECK(rig.GetAliasAttr().GetName() == UsdexParityTokens->parityRigRenamed);
    CHECK(rig.GetAliasAttr().GetTypeName() == SdfValueTypeNames->Float);

    // nothing is authored until a value is
    CHECK(!rig.GetParityRigCountAttr().HasAuthoredValue());
    CHECK(rig.CreateParityRigCountAttr());
    CHECK(!rig.GetParityRigCountAttr().HasAuthoredValue());
    CHECK(rig.CreateParityRigCountAttr(VtValue(7)));
    CHECK(rig.GetParityRigCountAttr().Get(&count));
    CHECK(count == 7);
    CHECK(rig.CreateParityRigPointsAttr(VtValue(VtVec3fArray{ GfVec3f(2, 2, 2) })));
    CHECK(rig.GetParityRigPointsAttr().Get(&points));
    CHECK(points.size() == 1);
    CHECK(rig.CreateAliasAttr(VtValue(4.0f)));
    float renamed = 0.0f;
    CHECK(rig.GetAliasAttr().Get(&renamed));
    CHECK(renamed == 4.0f);
    CHECK(rig.CreateParityBaseModeAttr(VtValue(UsdexParityTokens->manual)).GetVariability() == SdfVariabilityUniform);
}

TEST_CASE("Sparse authoring")
{
    UsdStageRefPtr stage = UsdStage::CreateInMemory();
    UsdexParityRig rig = UsdexParityRig::Define(stage, SdfPath("/rig"));

    // a value equal to the fallback is not authored, nor is an empty value
    rig.CreateParityBaseMassAttr(VtValue(1.5), /* writeSparsely */ true);
    CHECK(!rig.GetPrim().GetPrimStack()[0]->GetProperties().size());
    rig.CreateParityBaseMassAttr(VtValue(), /* writeSparsely */ true);
    CHECK(!rig.GetParityBaseMassAttr().HasAuthoredValue());
    rig.CreateParityRigTagsAttr(VtValue(VtTokenArray{ TfToken("a"), TfToken("b") }), /* writeSparsely */ true);
    CHECK(!rig.GetParityRigTagsAttr().HasAuthoredValue());

    // other values are
    rig.CreateParityBaseMassAttr(VtValue(2.5), /* writeSparsely */ true);
    CHECK(rig.GetParityBaseMassAttr().HasAuthoredValue());

    // once a value is authored, even a fallback value is
    rig.CreateParityBaseMassAttr(VtValue(1.5), /* writeSparsely */ true);
    double mass = 0.0;
    CHECK(rig.GetParityBaseMassAttr().Get(&mass));
    CHECK(mass == 1.5);
    CHECK(rig.GetParityBaseMassAttr().HasAuthoredValue());

    // without writeSparsely, a fallback value is authored
    rig.CreateParityRigCountAttr(VtValue(3));
    CHECK(rig.GetParityRigCountAttr().HasAuthoredValue());
}

TEST_CASE("Relationships")
{
    UsdStageRefPtr stage = UsdStage::CreateInMemory();
    UsdexParityRig rig = UsdexParityRig::Define(stage, SdfPath("/rig"));
    CHECK(rig.GetParityRigSensorsRel());
    CHECK(!rig.GetParityRigSensorsRel().HasAuthoredTargets());
    rig.CreateParityRigSensorsRel().SetTargets({ SdfPath("/rig/a"), SdfPath("/rig/b") });
    SdfPathVector targets;
    CHECK(rig.GetParityRigSensorsRel().GetTargets(&targets));
    CHECK(targets == SdfPathVector{ SdfPath("/rig/a"), SdfPath("/rig/b") });
}

TEST_CASE("Single-apply API schemas")
{
    UsdStageRefPtr stage = UsdStage::CreateInMemory();
    UsdPrim prim = UsdGeomXform::Define(stage, SdfPath("/prim")).GetPrim();

    CHECK(!UsdexParityParitySensorAPI(prim));
    std::string whyNot;
    CHECK(UsdexParityParitySensorAPI::CanApply(prim, &whyNot));
    CHECK(whyNot.empty());
    UsdexParityParitySensorAPI sensor = UsdexParityParitySensorAPI::Apply(prim);
    REQUIRE(sensor);
    CHECK(prim.HasAPI<UsdexParityParitySensorAPI>());
    CHECK(prim.GetAppliedSchemas() == TfTokenVector{ TfToken("ParitySensorAPI") });
    CHECK(sensor.GetSchemaKind() == UsdSchemaKind::SingleApplyAPI);
    CHECK(sensor.IsAppliedAPISchema());
    CHECK(!sensor.IsMultipleApplyAPISchema());
    CHECK(sensor.GetSchemaClassPrimDefinition() != nullptr);
    CHECK(UsdexParityParitySensorAPI::Get(stage, SdfPath("/prim")));

    TfToken kind;
    CHECK(sensor.GetParitySensorKindAttr().Get(&kind));
    CHECK(kind == UsdexParityTokens->camera);
    sensor.CreateParitySensorRangeAttr(VtValue(10.0f), /* writeSparsely */ true);
    CHECK(!sensor.GetParitySensorRangeAttr().HasAuthoredValue());
    sensor.CreateParitySensorRangeAttr(VtValue(25.0f), /* writeSparsely */ true);
    float range = 0.0f;
    CHECK(sensor.GetParitySensorRangeAttr().Get(&range));
    CHECK(range == 25.0f);
    sensor.CreateParitySensorTargetRel().AddTarget(SdfPath("/prim"));
    SdfPathVector targets;
    CHECK(sensor.GetParitySensorTargetRel().GetTargets(&targets));
    CHECK(targets.size() == 1);

    CHECK(prim.RemoveAPI<UsdexParityParitySensorAPI>());
    CHECK(!sensor);
}

TEST_CASE("Multiple-apply API schemas")
{
    UsdStageRefPtr stage = UsdStage::CreateInMemory();
    UsdPrim prim = UsdGeomXform::Define(stage, SdfPath("/prim")).GetPrim();

    CHECK(UsdexParityParityDriveAPI::CanApply(prim, TfToken("x")));
    CHECK(!UsdexParityParityDriveAPI(prim, TfToken("x")));
    UsdexParityParityDriveAPI x = UsdexParityParityDriveAPI::Apply(prim, TfToken("x"));
    UsdexParityParityDriveAPI y = UsdexParityParityDriveAPI::Apply(prim, TfToken("y"));
    REQUIRE(x);
    REQUIRE(y);
    CHECK(x.GetName() == TfToken("x"));
    CHECK(prim.HasAPI<UsdexParityParityDriveAPI>(TfToken("x")));
    CHECK(prim.GetAppliedSchemas() == TfTokenVector{ TfToken("ParityDriveAPI:x"), TfToken("ParityDriveAPI:y") });
    CHECK(!UsdexParityParityDriveAPI(prim));
    CHECK(!UsdexParityParityDriveAPI(prim, TfToken("z")));

    std::vector<UsdexParityParityDriveAPI> all = UsdexParityParityDriveAPI::GetAll(prim);
    REQUIRE(all.size() == 2);
    CHECK(all[0].GetName() == TfToken("x"));
    CHECK(all[1].GetName() == TfToken("y"));
    CHECK(UsdexParityParityDriveAPI::Get(prim, TfToken("y")).GetName() == TfToken("y"));
    CHECK(UsdexParityParityDriveAPI::Get(stage, SdfPath("/prim.parityDrive:y")).GetName() == TfToken("y"));

    TfToken name;
    CHECK(UsdexParityParityDriveAPI::IsParityDriveAPIPath(SdfPath("/prim.parityDrive:x"), &name));
    CHECK(name == TfToken("x"));
    CHECK(!UsdexParityParityDriveAPI::IsParityDriveAPIPath(SdfPath("/prim.parityDrive:x:stiffness"), &name));
    CHECK(!UsdexParityParityDriveAPI::IsParityDriveAPIPath(SdfPath("/prim.other:x"), &name));
    CHECK(!UsdexParityParityDriveAPI::IsParityDriveAPIPath(SdfPath("/prim"), &name));
    CHECK(UsdexParityParityDriveAPI::IsSchemaPropertyBaseName(TfToken("stiffness")));
    CHECK(UsdexParityParityDriveAPI::IsSchemaPropertyBaseName(TfToken("target")));
    CHECK(!UsdexParityParityDriveAPI::IsSchemaPropertyBaseName(TfToken("x")));

    CHECK(x.GetStiffnessAttr().GetName() == TfToken("parityDrive:x:stiffness"));
    CHECK(y.GetTypeAttr().GetName() == TfToken("parityDrive:y:type"));
    TfToken type;
    CHECK(y.GetTypeAttr().Get(&type));
    CHECK(type == UsdexParityTokens->force);
    x.CreateStiffnessAttr(VtValue(0.0f), /* writeSparsely */ true);
    CHECK(!x.GetStiffnessAttr().HasAuthoredValue());
    x.CreateStiffnessAttr(VtValue(5.0f));
    float stiffness = 0.0f;
    CHECK(x.GetStiffnessAttr().Get(&stiffness));
    CHECK(stiffness == 5.0f);
    CHECK(!y.GetStiffnessAttr().HasAuthoredValue());
    x.CreateTargetRel().SetTargets({ SdfPath("/prim") });
    CHECK(prim.GetRelationship(TfToken("parityDrive:x:target")).HasAuthoredTargets());
}

TEST_CASE("Non-applied API schemas")
{
    UsdStageRefPtr stage = UsdStage::CreateInMemory();
    UsdPrim prim = UsdGeomXform::Define(stage, SdfPath("/prim")).GetPrim();

    UsdexParityParityInfoAPI info(prim);
    CHECK(info);
    CHECK(!UsdexParityParityInfoAPI());
    CHECK(info.GetSchemaKind() == UsdSchemaKind::NonAppliedAPI);
    CHECK(info.IsAPISchema());
    CHECK(!info.IsAppliedAPISchema());
    CHECK(prim.GetAppliedSchemas().empty());
    CHECK(info.CreateParityInfoNoteAttr(VtValue(std::string("note"))));
    std::string note;
    CHECK(info.GetParityInfoNoteAttr().Get(&note));
    CHECK(note == "note");
}

#ifdef USDEX_PARITY_DERIVED_PLUGIN_DIR
TEST_CASE("Typed schemas of another binaryless library")
{
    REQUIRE(PlugRegistry::GetInstance().GetPluginWithName("usdexParityDerived"));
    CHECK(TfType::Find<UsdexParityDerivedRig>().GetTypeName() == "UsdexParityDerivedRig");
    CHECK(TfType::Find<UsdexParityDerivedRig>().IsA<UsdexParityRig>());

    UsdStageRefPtr stage = UsdStage::CreateInMemory();
    UsdexParityDerivedRig derived = UsdexParityDerivedRig::Define(stage, SdfPath("/derived"));
    REQUIRE(derived);
    CHECK(derived.GetPrim().GetTypeName() == TfToken("ParityDerivedRig"));
    CHECK(derived.GetPrim().IsA<UsdexParityDerivedRig>());
    CHECK(derived.GetPrim().IsA<UsdexParityRig>());
    CHECK(derived.GetPrim().IsA<UsdGeomXform>());
    CHECK(UsdexParityRig(derived.GetPrim()));
    CHECK(!UsdexParityDerivedRig(UsdexParityRig::Define(stage, SdfPath("/rig")).GetPrim()));

    // the accessors of its own library's schema & of the one it inherits from
    int level = 0;
    CHECK(derived.GetLevelAttr().Get(&level));
    CHECK(level == 3);
    int count = 0;
    CHECK(derived.GetParityRigCountAttr().Get(&count));
    CHECK(count == 3);
    CHECK(derived.CreateParityRigCountAttr(VtValue(5)));
    CHECK(derived.GetParityRigCountAttr().Get(&count));
    CHECK(count == 5);

    const TfTokenVector& names = UsdexParityDerivedRig::GetSchemaAttributeNames(true);
    const TfTokenVector& rigNames = UsdexParityRig::GetSchemaAttributeNames(true);
    CHECK(names.size() == rigNames.size() + 1);
    CHECK(names.back() == UsdexParityDerivedTokens->parityDerivedRigLevel);
}

TEST_CASE("Deprecated schemas & properties")
{
    UsdStageRefPtr stage = UsdStage::CreateInMemory();
    // a schema that inherits from a deprecated schema is not deprecated itself
    UsdexParityDerivedLegacyThing thing = UsdexParityDerivedLegacyThing::Define(stage, SdfPath("/thing"));
    REQUIRE(thing);
    CHECK(thing.GetPrim().GetTypeName() == TfToken("ParityDerivedLegacyThing"));

    // uses of the deprecated declarations warn outside of their headers, which would fail this build that treats warnings as errors
#if defined(_MSC_VER)
#pragma warning(push)
#pragma warning(disable : 4996)
#elif defined(__GNUC__)
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wdeprecated-declarations"
#endif
    CHECK(TfType::Find<UsdexParityDerivedLegacyThing>().IsA<UsdexParityDerivedLegacyBase>());
    CHECK(UsdexParityDerivedLegacyBase(thing.GetPrim()));
    int count = 0;
    CHECK(thing.GetCountAttr().Get(&count));
    CHECK(count == 1);
    CHECK(thing.CreateCountAttr(VtValue(5)));
    CHECK(thing.GetCountAttr().Get(&count));
    CHECK(count == 5);
#if defined(_MSC_VER)
#pragma warning(pop)
#elif defined(__GNUC__)
#pragma GCC diagnostic pop
#endif
}
#endif
