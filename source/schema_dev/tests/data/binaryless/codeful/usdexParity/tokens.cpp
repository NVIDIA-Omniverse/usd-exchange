//
// Copyright 2016 Pixar
//
// Licensed under the terms set forth in the LICENSE.txt file available at
// https://openusd.org/license.
//
#include "usdexParity/tokens.h"

PXR_NAMESPACE_OPEN_SCOPE

UsdexParityTokensType::UsdexParityTokensType() :
    acceleration("acceleration", TfToken::Immortal),
    auto_("auto", TfToken::Immortal),
    camera("camera", TfToken::Immortal),
    force("force", TfToken::Immortal),
    lidar("lidar", TfToken::Immortal),
    manual("manual", TfToken::Immortal),
    parityBaseMass("parity:base:mass", TfToken::Immortal),
    parityBaseMode("parity:base:mode", TfToken::Immortal),
    parityDrive("parityDrive", TfToken::Immortal),
    parityDrive_MultipleApplyTemplate_Stiffness("parityDrive:__INSTANCE_NAME__:stiffness", TfToken::Immortal),
    parityDrive_MultipleApplyTemplate_Target("parityDrive:__INSTANCE_NAME__:target", TfToken::Immortal),
    parityDrive_MultipleApplyTemplate_Type("parityDrive:__INSTANCE_NAME__:type", TfToken::Immortal),
    parityInfoNote("parity:info:note", TfToken::Immortal),
    parityLibraryToken("parityLibraryToken", TfToken::Immortal),
    parityRigCount("parity:rig:count", TfToken::Immortal),
    parityRigEnabled("parity:rig:enabled", TfToken::Immortal),
    parityRigFrame("parity:rig:frame", TfToken::Immortal),
    parityRigLabel("parity:rig:label", TfToken::Immortal),
    parityRigOffset("parity:rig:offset", TfToken::Immortal),
    parityRigOrientation("parity:rig:orientation", TfToken::Immortal),
    parityRigPoints("parity:rig:points", TfToken::Immortal),
    parityRigRenamed("parity:rig:renamed", TfToken::Immortal),
    parityRigSensors("parity:rig:sensors", TfToken::Immortal),
    parityRigTags("parity:rig:tags", TfToken::Immortal),
    parityRigTexture("parity:rig:texture", TfToken::Immortal),
    parityRigTint("parity:rig:tint", TfToken::Immortal),
    parityRigUvs("parity:rig:uvs", TfToken::Immortal),
    paritySensorKind("parity:sensor:kind", TfToken::Immortal),
    paritySensorRange("parity:sensor:range", TfToken::Immortal),
    paritySensorTarget("parity:sensor:target", TfToken::Immortal),
    parityShapeSize("parity:shape:size", TfToken::Immortal),
    radar("radar", TfToken::Immortal),
    rigToken("rigToken", TfToken::Immortal),
    ParityBase("ParityBase", TfToken::Immortal),
    ParityDriveAPI("ParityDriveAPI", TfToken::Immortal),
    ParityInfoAPI("ParityInfoAPI", TfToken::Immortal),
    ParityRig("ParityRig", TfToken::Immortal),
    ParitySensorAPI("ParitySensorAPI", TfToken::Immortal),
    ParityShape("ParityShape", TfToken::Immortal),
    allTokens({
        acceleration,
        auto_,
        camera,
        force,
        lidar,
        manual,
        parityBaseMass,
        parityBaseMode,
        parityDrive,
        parityDrive_MultipleApplyTemplate_Stiffness,
        parityDrive_MultipleApplyTemplate_Target,
        parityDrive_MultipleApplyTemplate_Type,
        parityInfoNote,
        parityLibraryToken,
        parityRigCount,
        parityRigEnabled,
        parityRigFrame,
        parityRigLabel,
        parityRigOffset,
        parityRigOrientation,
        parityRigPoints,
        parityRigRenamed,
        parityRigSensors,
        parityRigTags,
        parityRigTexture,
        parityRigTint,
        parityRigUvs,
        paritySensorKind,
        paritySensorRange,
        paritySensorTarget,
        parityShapeSize,
        radar,
        rigToken,
        ParityBase,
        ParityDriveAPI,
        ParityInfoAPI,
        ParityRig,
        ParitySensorAPI,
        ParityShape
    })
{
}

TfStaticData<UsdexParityTokensType> UsdexParityTokens;

PXR_NAMESPACE_CLOSE_SCOPE
