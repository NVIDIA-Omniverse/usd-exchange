//
// Copyright 2016 Pixar
//
// Licensed under the terms set forth in the LICENSE.txt file available at
// https://openusd.org/license.
//
#include "usdexParity/parityBase.h"
#include "pxr/usd/usd/schemaRegistry.h"
#include "pxr/usd/usd/typed.h"

#include "pxr/usd/sdf/types.h"
#include "pxr/usd/sdf/assetPath.h"

PXR_NAMESPACE_OPEN_SCOPE

// Register the schema with the TfType system.
TF_REGISTRY_FUNCTION(TfType)
{
    TfType::Define<UsdexParityParityBase,
        TfType::Bases< UsdGeomXform > >();
    
}

/* virtual */
UsdexParityParityBase::~UsdexParityParityBase()
{
}

/* static */
UsdexParityParityBase
UsdexParityParityBase::Get(const UsdStagePtr &stage, const SdfPath &path)
{
    if (!stage) {
        TF_CODING_ERROR("Invalid stage");
        return UsdexParityParityBase();
    }
    return UsdexParityParityBase(stage->GetPrimAtPath(path));
}


/* virtual */
UsdSchemaKind UsdexParityParityBase::_GetSchemaKind() const
{
    return UsdexParityParityBase::schemaKind;
}

/* static */
const TfType &
UsdexParityParityBase::_GetStaticTfType()
{
    static TfType tfType = TfType::Find<UsdexParityParityBase>();
    return tfType;
}

/* static */
bool 
UsdexParityParityBase::_IsTypedSchema()
{
    static bool isTyped = _GetStaticTfType().IsA<UsdTyped>();
    return isTyped;
}

/* virtual */
const TfType &
UsdexParityParityBase::_GetTfType() const
{
    return _GetStaticTfType();
}

UsdAttribute
UsdexParityParityBase::GetParityBaseMassAttr() const
{
    return GetPrim().GetAttribute(UsdexParityTokens->parityBaseMass);
}

UsdAttribute
UsdexParityParityBase::CreateParityBaseMassAttr(VtValue const &defaultValue, bool writeSparsely) const
{
    return UsdSchemaBase::_CreateAttr(UsdexParityTokens->parityBaseMass,
                       SdfValueTypeNames->Double,
                       /* custom = */ false,
                       SdfVariabilityVarying,
                       defaultValue,
                       writeSparsely);
}

UsdAttribute
UsdexParityParityBase::GetParityBaseModeAttr() const
{
    return GetPrim().GetAttribute(UsdexParityTokens->parityBaseMode);
}

UsdAttribute
UsdexParityParityBase::CreateParityBaseModeAttr(VtValue const &defaultValue, bool writeSparsely) const
{
    return UsdSchemaBase::_CreateAttr(UsdexParityTokens->parityBaseMode,
                       SdfValueTypeNames->Token,
                       /* custom = */ false,
                       SdfVariabilityUniform,
                       defaultValue,
                       writeSparsely);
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
UsdexParityParityBase::GetSchemaAttributeNames(bool includeInherited)
{
    static TfTokenVector localNames = {
        UsdexParityTokens->parityBaseMass,
        UsdexParityTokens->parityBaseMode,
    };
    static TfTokenVector allNames =
        _ConcatenateAttributeNames(
            UsdGeomXform::GetSchemaAttributeNames(true),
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
