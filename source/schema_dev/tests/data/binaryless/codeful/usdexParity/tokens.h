//
// Copyright 2016 Pixar
//
// Licensed under the terms set forth in the LICENSE.txt file available at
// https://openusd.org/license.
//
#ifndef USDEXPARITY_TOKENS_H
#define USDEXPARITY_TOKENS_H

/// \file usdexParity/tokens.h

// XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX
// 
// This is an automatically generated file (by usdGenSchema.py).
// Do not hand-edit!
// 
// XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX

#include "pxr/pxr.h"
#include "usdexParity/api.h"
#include "pxr/base/tf/staticData.h"
#include "pxr/base/tf/token.h"
#include <vector>

PXR_NAMESPACE_OPEN_SCOPE


/// \class UsdexParityTokensType
///
/// \link UsdexParityTokens \endlink provides static, efficient
/// \link TfToken TfTokens\endlink for use in all public USD API.
///
/// These tokens are auto-generated from the module's schema, representing
/// property names, for when you need to fetch an attribute or relationship
/// directly by name, e.g. UsdPrim::GetAttribute(), in the most efficient
/// manner, and allow the compiler to verify that you spelled the name
/// correctly.
///
/// UsdexParityTokens also contains all of the \em allowedTokens values
/// declared for schema builtin attributes of 'token' scene description type.
/// Use UsdexParityTokens like so:
///
/// \code
///     gprim.GetMyTokenValuedAttr().Set(UsdexParityTokens->acceleration);
/// \endcode
struct UsdexParityTokensType {
    USDEXPARITY_API UsdexParityTokensType();
    /// \brief "acceleration"
    /// 
    /// Possible value for UsdexParityParityDriveAPI::GetTypeAttr()
    const TfToken acceleration;
    /// \brief "auto"
    /// 
    /// Fallback value for UsdexParityParityBase::GetParityBaseModeAttr()
    const TfToken auto_;
    /// \brief "camera"
    /// 
    /// Fallback value for UsdexParityParitySensorAPI::GetParitySensorKindAttr()
    const TfToken camera;
    /// \brief "force"
    /// 
    /// Fallback value for UsdexParityParityDriveAPI::GetTypeAttr()
    const TfToken force;
    /// \brief "lidar"
    /// 
    /// Possible value for UsdexParityParitySensorAPI::GetParitySensorKindAttr()
    const TfToken lidar;
    /// \brief "manual"
    /// 
    /// Possible value for UsdexParityParityBase::GetParityBaseModeAttr()
    const TfToken manual;
    /// \brief "parity:base:mass"
    /// 
    /// UsdexParityParityBase
    const TfToken parityBaseMass;
    /// \brief "parity:base:mode"
    /// 
    /// UsdexParityParityBase
    const TfToken parityBaseMode;
    /// \brief "parityDrive"
    /// 
    /// Property namespace prefix for the UsdexParityParityDriveAPI schema.
    const TfToken parityDrive;
    /// \brief "parityDrive:__INSTANCE_NAME__:stiffness"
    /// 
    /// UsdexParityParityDriveAPI
    const TfToken parityDrive_MultipleApplyTemplate_Stiffness;
    /// \brief "parityDrive:__INSTANCE_NAME__:target"
    /// 
    /// UsdexParityParityDriveAPI
    const TfToken parityDrive_MultipleApplyTemplate_Target;
    /// \brief "parityDrive:__INSTANCE_NAME__:type"
    /// 
    /// UsdexParityParityDriveAPI
    const TfToken parityDrive_MultipleApplyTemplate_Type;
    /// \brief "parity:info:note"
    /// 
    /// UsdexParityParityInfoAPI
    const TfToken parityInfoNote;
    /// \brief "parityLibraryToken"
    /// 
    /// A library-wide token.
    const TfToken parityLibraryToken;
    /// \brief "parity:rig:count"
    /// 
    /// UsdexParityRig
    const TfToken parityRigCount;
    /// \brief "parity:rig:enabled"
    /// 
    /// UsdexParityRig
    const TfToken parityRigEnabled;
    /// \brief "parity:rig:frame"
    /// 
    /// UsdexParityRig
    const TfToken parityRigFrame;
    /// \brief "parity:rig:label"
    /// 
    /// UsdexParityRig
    const TfToken parityRigLabel;
    /// \brief "parity:rig:offset"
    /// 
    /// UsdexParityRig
    const TfToken parityRigOffset;
    /// \brief "parity:rig:orientation"
    /// 
    /// UsdexParityRig
    const TfToken parityRigOrientation;
    /// \brief "parity:rig:points"
    /// 
    /// UsdexParityRig
    const TfToken parityRigPoints;
    /// \brief "parity:rig:renamed"
    /// 
    /// UsdexParityRig
    const TfToken parityRigRenamed;
    /// \brief "parity:rig:sensors"
    /// 
    /// UsdexParityRig
    const TfToken parityRigSensors;
    /// \brief "parity:rig:tags"
    /// 
    /// UsdexParityRig
    const TfToken parityRigTags;
    /// \brief "parity:rig:texture"
    /// 
    /// UsdexParityRig
    const TfToken parityRigTexture;
    /// \brief "parity:rig:tint"
    /// 
    /// UsdexParityRig
    const TfToken parityRigTint;
    /// \brief "parity:rig:uvs"
    /// 
    /// UsdexParityRig
    const TfToken parityRigUvs;
    /// \brief "parity:sensor:kind"
    /// 
    /// UsdexParityParitySensorAPI
    const TfToken paritySensorKind;
    /// \brief "parity:sensor:range"
    /// 
    /// UsdexParityParitySensorAPI
    const TfToken paritySensorRange;
    /// \brief "parity:sensor:target"
    /// 
    /// UsdexParityParitySensorAPI
    const TfToken paritySensorTarget;
    /// \brief "parity:shape:size"
    /// 
    /// UsdexParityParityShape
    const TfToken parityShapeSize;
    /// \brief "radar"
    /// 
    /// Possible value for UsdexParityParitySensorAPI::GetParitySensorKindAttr()
    const TfToken radar;
    /// \brief "rigToken"
    /// 
    /// A schema token.
    const TfToken rigToken;
    /// \brief "ParityBase"
    /// 
    /// Schema identifer and family for UsdexParityParityBase
    const TfToken ParityBase;
    /// \brief "ParityDriveAPI"
    /// 
    /// Schema identifer and family for UsdexParityParityDriveAPI
    const TfToken ParityDriveAPI;
    /// \brief "ParityInfoAPI"
    /// 
    /// Schema identifer and family for UsdexParityParityInfoAPI
    const TfToken ParityInfoAPI;
    /// \brief "ParityRig"
    /// 
    /// Schema identifer and family for UsdexParityRig
    const TfToken ParityRig;
    /// \brief "ParitySensorAPI"
    /// 
    /// Schema identifer and family for UsdexParityParitySensorAPI
    const TfToken ParitySensorAPI;
    /// \brief "ParityShape"
    /// 
    /// Schema identifer and family for UsdexParityParityShape
    const TfToken ParityShape;
    /// A vector of all of the tokens listed above.
    const std::vector<TfToken> allTokens;
};

/// \var UsdexParityTokens
///
/// A global variable with static, efficient \link TfToken TfTokens\endlink
/// for use in all public USD API.  \sa UsdexParityTokensType
extern USDEXPARITY_API TfStaticData<UsdexParityTokensType> UsdexParityTokens;

PXR_NAMESPACE_CLOSE_SCOPE

#endif
