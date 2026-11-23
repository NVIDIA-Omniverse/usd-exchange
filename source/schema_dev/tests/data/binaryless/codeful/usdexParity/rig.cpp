//
// Copyright 2016 Pixar
//
// Licensed under the terms set forth in the LICENSE.txt file available at
// https://openusd.org/license.
//
#include "usdexParity/rig.h"
#include "pxr/usd/usd/schemaRegistry.h"
#include "pxr/usd/usd/typed.h"

#include "pxr/usd/sdf/types.h"
#include "pxr/usd/sdf/assetPath.h"

PXR_NAMESPACE_OPEN_SCOPE

// Register the schema with the TfType system.
TF_REGISTRY_FUNCTION(TfType)
{
    TfType::Define<UsdexParityRig,
        TfType::Bases< UsdexParityParityBase > >();
    
    // Register the usd prim typename as an alias under UsdSchemaBase. This
    // enables one to call
    // TfType::Find<UsdSchemaBase>().FindDerivedByName("ParityRig")
    // to find TfType<UsdexParityRig>, which is how IsA queries are
    // answered.
    TfType::AddAlias<UsdSchemaBase, UsdexParityRig>("ParityRig");
}

/* virtual */
UsdexParityRig::~UsdexParityRig()
{
}

/* static */
UsdexParityRig
UsdexParityRig::Get(const UsdStagePtr &stage, const SdfPath &path)
{
    if (!stage) {
        TF_CODING_ERROR("Invalid stage");
        return UsdexParityRig();
    }
    return UsdexParityRig(stage->GetPrimAtPath(path));
}

/* static */
UsdexParityRig
UsdexParityRig::Define(
    const UsdStagePtr &stage, const SdfPath &path)
{
    static TfToken usdPrimTypeName("ParityRig");
    if (!stage) {
        TF_CODING_ERROR("Invalid stage");
        return UsdexParityRig();
    }
    return UsdexParityRig(
        stage->DefinePrim(path, usdPrimTypeName));
}

/* virtual */
UsdSchemaKind UsdexParityRig::_GetSchemaKind() const
{
    return UsdexParityRig::schemaKind;
}

/* static */
const TfType &
UsdexParityRig::_GetStaticTfType()
{
    static TfType tfType = TfType::Find<UsdexParityRig>();
    return tfType;
}

/* static */
bool 
UsdexParityRig::_IsTypedSchema()
{
    static bool isTyped = _GetStaticTfType().IsA<UsdTyped>();
    return isTyped;
}

/* virtual */
const TfType &
UsdexParityRig::_GetTfType() const
{
    return _GetStaticTfType();
}

UsdAttribute
UsdexParityRig::GetParityRigCountAttr() const
{
    return GetPrim().GetAttribute(UsdexParityTokens->parityRigCount);
}

UsdAttribute
UsdexParityRig::CreateParityRigCountAttr(VtValue const &defaultValue, bool writeSparsely) const
{
    return UsdSchemaBase::_CreateAttr(UsdexParityTokens->parityRigCount,
                       SdfValueTypeNames->Int,
                       /* custom = */ false,
                       SdfVariabilityVarying,
                       defaultValue,
                       writeSparsely);
}

UsdAttribute
UsdexParityRig::GetParityRigEnabledAttr() const
{
    return GetPrim().GetAttribute(UsdexParityTokens->parityRigEnabled);
}

UsdAttribute
UsdexParityRig::CreateParityRigEnabledAttr(VtValue const &defaultValue, bool writeSparsely) const
{
    return UsdSchemaBase::_CreateAttr(UsdexParityTokens->parityRigEnabled,
                       SdfValueTypeNames->Bool,
                       /* custom = */ false,
                       SdfVariabilityVarying,
                       defaultValue,
                       writeSparsely);
}

UsdAttribute
UsdexParityRig::GetParityRigLabelAttr() const
{
    return GetPrim().GetAttribute(UsdexParityTokens->parityRigLabel);
}

UsdAttribute
UsdexParityRig::CreateParityRigLabelAttr(VtValue const &defaultValue, bool writeSparsely) const
{
    return UsdSchemaBase::_CreateAttr(UsdexParityTokens->parityRigLabel,
                       SdfValueTypeNames->String,
                       /* custom = */ false,
                       SdfVariabilityVarying,
                       defaultValue,
                       writeSparsely);
}

UsdAttribute
UsdexParityRig::GetParityRigTextureAttr() const
{
    return GetPrim().GetAttribute(UsdexParityTokens->parityRigTexture);
}

UsdAttribute
UsdexParityRig::CreateParityRigTextureAttr(VtValue const &defaultValue, bool writeSparsely) const
{
    return UsdSchemaBase::_CreateAttr(UsdexParityTokens->parityRigTexture,
                       SdfValueTypeNames->Asset,
                       /* custom = */ false,
                       SdfVariabilityVarying,
                       defaultValue,
                       writeSparsely);
}

UsdAttribute
UsdexParityRig::GetParityRigOffsetAttr() const
{
    return GetPrim().GetAttribute(UsdexParityTokens->parityRigOffset);
}

UsdAttribute
UsdexParityRig::CreateParityRigOffsetAttr(VtValue const &defaultValue, bool writeSparsely) const
{
    return UsdSchemaBase::_CreateAttr(UsdexParityTokens->parityRigOffset,
                       SdfValueTypeNames->Float3,
                       /* custom = */ false,
                       SdfVariabilityVarying,
                       defaultValue,
                       writeSparsely);
}

UsdAttribute
UsdexParityRig::GetParityRigTintAttr() const
{
    return GetPrim().GetAttribute(UsdexParityTokens->parityRigTint);
}

UsdAttribute
UsdexParityRig::CreateParityRigTintAttr(VtValue const &defaultValue, bool writeSparsely) const
{
    return UsdSchemaBase::_CreateAttr(UsdexParityTokens->parityRigTint,
                       SdfValueTypeNames->Color3f,
                       /* custom = */ false,
                       SdfVariabilityVarying,
                       defaultValue,
                       writeSparsely);
}

UsdAttribute
UsdexParityRig::GetParityRigPointsAttr() const
{
    return GetPrim().GetAttribute(UsdexParityTokens->parityRigPoints);
}

UsdAttribute
UsdexParityRig::CreateParityRigPointsAttr(VtValue const &defaultValue, bool writeSparsely) const
{
    return UsdSchemaBase::_CreateAttr(UsdexParityTokens->parityRigPoints,
                       SdfValueTypeNames->Point3fArray,
                       /* custom = */ false,
                       SdfVariabilityVarying,
                       defaultValue,
                       writeSparsely);
}

UsdAttribute
UsdexParityRig::GetParityRigFrameAttr() const
{
    return GetPrim().GetAttribute(UsdexParityTokens->parityRigFrame);
}

UsdAttribute
UsdexParityRig::CreateParityRigFrameAttr(VtValue const &defaultValue, bool writeSparsely) const
{
    return UsdSchemaBase::_CreateAttr(UsdexParityTokens->parityRigFrame,
                       SdfValueTypeNames->Matrix4d,
                       /* custom = */ false,
                       SdfVariabilityVarying,
                       defaultValue,
                       writeSparsely);
}

UsdAttribute
UsdexParityRig::GetParityRigOrientationAttr() const
{
    return GetPrim().GetAttribute(UsdexParityTokens->parityRigOrientation);
}

UsdAttribute
UsdexParityRig::CreateParityRigOrientationAttr(VtValue const &defaultValue, bool writeSparsely) const
{
    return UsdSchemaBase::_CreateAttr(UsdexParityTokens->parityRigOrientation,
                       SdfValueTypeNames->Quatf,
                       /* custom = */ false,
                       SdfVariabilityVarying,
                       defaultValue,
                       writeSparsely);
}

UsdAttribute
UsdexParityRig::GetParityRigUvsAttr() const
{
    return GetPrim().GetAttribute(UsdexParityTokens->parityRigUvs);
}

UsdAttribute
UsdexParityRig::CreateParityRigUvsAttr(VtValue const &defaultValue, bool writeSparsely) const
{
    return UsdSchemaBase::_CreateAttr(UsdexParityTokens->parityRigUvs,
                       SdfValueTypeNames->TexCoord2fArray,
                       /* custom = */ false,
                       SdfVariabilityVarying,
                       defaultValue,
                       writeSparsely);
}

UsdAttribute
UsdexParityRig::GetParityRigTagsAttr() const
{
    return GetPrim().GetAttribute(UsdexParityTokens->parityRigTags);
}

UsdAttribute
UsdexParityRig::CreateParityRigTagsAttr(VtValue const &defaultValue, bool writeSparsely) const
{
    return UsdSchemaBase::_CreateAttr(UsdexParityTokens->parityRigTags,
                       SdfValueTypeNames->TokenArray,
                       /* custom = */ false,
                       SdfVariabilityVarying,
                       defaultValue,
                       writeSparsely);
}

UsdAttribute
UsdexParityRig::GetAliasAttr() const
{
    return GetPrim().GetAttribute(UsdexParityTokens->parityRigRenamed);
}

UsdAttribute
UsdexParityRig::CreateAliasAttr(VtValue const &defaultValue, bool writeSparsely) const
{
    return UsdSchemaBase::_CreateAttr(UsdexParityTokens->parityRigRenamed,
                       SdfValueTypeNames->Float,
                       /* custom = */ false,
                       SdfVariabilityVarying,
                       defaultValue,
                       writeSparsely);
}

UsdRelationship
UsdexParityRig::GetParityRigSensorsRel() const
{
    return GetPrim().GetRelationship(UsdexParityTokens->parityRigSensors);
}

UsdRelationship
UsdexParityRig::CreateParityRigSensorsRel() const
{
    return GetPrim().CreateRelationship(UsdexParityTokens->parityRigSensors,
                       /* custom = */ false);
}

namespace {
static inline TfTokenVector
_ConcatenateAttributeNames(const TfTokenVector& left,const TfTokenVector& right)
{
    TfTokenVector result;
    result.reserve(left.size() + right.size());
    result.insert(result.end(), left.begin(), left.end());
    result.insert(result.end(), right.begin(), right.end());
    return result;
}
}

/*static*/
const TfTokenVector&
UsdexParityRig::GetSchemaAttributeNames(bool includeInherited)
{
    static TfTokenVector localNames = {
        UsdexParityTokens->parityRigCount,
        UsdexParityTokens->parityRigEnabled,
        UsdexParityTokens->parityRigLabel,
        UsdexParityTokens->parityRigTexture,
        UsdexParityTokens->parityRigOffset,
        UsdexParityTokens->parityRigTint,
        UsdexParityTokens->parityRigPoints,
        UsdexParityTokens->parityRigFrame,
        UsdexParityTokens->parityRigOrientation,
        UsdexParityTokens->parityRigUvs,
        UsdexParityTokens->parityRigTags,
        UsdexParityTokens->parityRigRenamed,
    };
    static TfTokenVector allNames =
        _ConcatenateAttributeNames(
            UsdexParityParityBase::GetSchemaAttributeNames(true),
            localNames);

    if (includeInherited)
        return allNames;
    else
        return localNames;
}

PXR_NAMESPACE_CLOSE_SCOPE

// ===================================================================== //
// Feel free to add custom code below this line. It will be preserved by
// the code generator.
//
// Just remember to wrap code in the appropriate delimiters:
// 'PXR_NAMESPACE_OPEN_SCOPE', 'PXR_NAMESPACE_CLOSE_SCOPE'.
// ===================================================================== //
// --(BEGIN CUSTOM CODE)--
