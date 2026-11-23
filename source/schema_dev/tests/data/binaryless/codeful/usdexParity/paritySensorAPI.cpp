//
// Copyright 2016 Pixar
//
// Licensed under the terms set forth in the LICENSE.txt file available at
// https://openusd.org/license.
//
#include "usdexParity/paritySensorAPI.h"
#include "pxr/usd/usd/schemaRegistry.h"
#include "pxr/usd/usd/typed.h"

#include "pxr/usd/sdf/types.h"
#include "pxr/usd/sdf/assetPath.h"

PXR_NAMESPACE_OPEN_SCOPE

// Register the schema with the TfType system.
TF_REGISTRY_FUNCTION(TfType)
{
    TfType::Define<UsdexParityParitySensorAPI,
        TfType::Bases< UsdAPISchemaBase > >();
    
}

/* virtual */
UsdexParityParitySensorAPI::~UsdexParityParitySensorAPI()
{
}

/* static */
UsdexParityParitySensorAPI
UsdexParityParitySensorAPI::Get(const UsdStagePtr &stage, const SdfPath &path)
{
    if (!stage) {
        TF_CODING_ERROR("Invalid stage");
        return UsdexParityParitySensorAPI();
    }
    return UsdexParityParitySensorAPI(stage->GetPrimAtPath(path));
}


/* virtual */
UsdSchemaKind UsdexParityParitySensorAPI::_GetSchemaKind() const
{
    return UsdexParityParitySensorAPI::schemaKind;
}

/* static */
bool
UsdexParityParitySensorAPI::CanApply(
    const UsdPrim &prim, std::string *whyNot)
{
    return prim.CanApplyAPI<UsdexParityParitySensorAPI>(whyNot);
}

/* static */
UsdexParityParitySensorAPI
UsdexParityParitySensorAPI::Apply(const UsdPrim &prim)
{
    if (prim.ApplyAPI<UsdexParityParitySensorAPI>()) {
        return UsdexParityParitySensorAPI(prim);
    }
    return UsdexParityParitySensorAPI();
}

/* static */
const TfType &
UsdexParityParitySensorAPI::_GetStaticTfType()
{
    static TfType tfType = TfType::Find<UsdexParityParitySensorAPI>();
    return tfType;
}

/* static */
bool 
UsdexParityParitySensorAPI::_IsTypedSchema()
{
    static bool isTyped = _GetStaticTfType().IsA<UsdTyped>();
    return isTyped;
}

/* virtual */
const TfType &
UsdexParityParitySensorAPI::_GetTfType() const
{
    return _GetStaticTfType();
}

UsdAttribute
UsdexParityParitySensorAPI::GetParitySensorKindAttr() const
{
    return GetPrim().GetAttribute(UsdexParityTokens->paritySensorKind);
}

UsdAttribute
UsdexParityParitySensorAPI::CreateParitySensorKindAttr(VtValue const &defaultValue, bool writeSparsely) const
{
    return UsdSchemaBase::_CreateAttr(UsdexParityTokens->paritySensorKind,
                       SdfValueTypeNames->Token,
                       /* custom = */ false,
                       SdfVariabilityVarying,
                       defaultValue,
                       writeSparsely);
}

UsdAttribute
UsdexParityParitySensorAPI::GetParitySensorRangeAttr() const
{
    return GetPrim().GetAttribute(UsdexParityTokens->paritySensorRange);
}

UsdAttribute
UsdexParityParitySensorAPI::CreateParitySensorRangeAttr(VtValue const &defaultValue, bool writeSparsely) const
{
    return UsdSchemaBase::_CreateAttr(UsdexParityTokens->paritySensorRange,
                       SdfValueTypeNames->Float,
                       /* custom = */ false,
                       SdfVariabilityVarying,
                       defaultValue,
                       writeSparsely);
}

UsdRelationship
UsdexParityParitySensorAPI::GetParitySensorTargetRel() const
{
    return GetPrim().GetRelationship(UsdexParityTokens->paritySensorTarget);
}

UsdRelationship
UsdexParityParitySensorAPI::CreateParitySensorTargetRel() const
{
    return GetPrim().CreateRelationship(UsdexParityTokens->paritySensorTarget,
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
UsdexParityParitySensorAPI::GetSchemaAttributeNames(bool includeInherited)
{
    static TfTokenVector localNames = {
        UsdexParityTokens->paritySensorKind,
        UsdexParityTokens->paritySensorRange,
    };
    static TfTokenVector allNames =
        _ConcatenateAttributeNames(
            UsdAPISchemaBase::GetSchemaAttributeNames(true),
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
