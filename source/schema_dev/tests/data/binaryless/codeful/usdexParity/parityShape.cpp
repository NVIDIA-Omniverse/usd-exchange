//
// Copyright 2016 Pixar
//
// Licensed under the terms set forth in the LICENSE.txt file available at
// https://openusd.org/license.
//
#include "usdexParity/parityShape.h"
#include "pxr/usd/usd/schemaRegistry.h"
#include "pxr/usd/usd/typed.h"

#include "pxr/usd/sdf/types.h"
#include "pxr/usd/sdf/assetPath.h"

PXR_NAMESPACE_OPEN_SCOPE

// Register the schema with the TfType system.
TF_REGISTRY_FUNCTION(TfType)
{
    TfType::Define<UsdexParityParityShape,
        TfType::Bases< UsdGeomGprim > >();
    
    // Register the usd prim typename as an alias under UsdSchemaBase. This
    // enables one to call
    // TfType::Find<UsdSchemaBase>().FindDerivedByName("ParityShape")
    // to find TfType<UsdexParityParityShape>, which is how IsA queries are
    // answered.
    TfType::AddAlias<UsdSchemaBase, UsdexParityParityShape>("ParityShape");
}

/* virtual */
UsdexParityParityShape::~UsdexParityParityShape()
{
}

/* static */
UsdexParityParityShape
UsdexParityParityShape::Get(const UsdStagePtr &stage, const SdfPath &path)
{
    if (!stage) {
        TF_CODING_ERROR("Invalid stage");
        return UsdexParityParityShape();
    }
    return UsdexParityParityShape(stage->GetPrimAtPath(path));
}

/* static */
UsdexParityParityShape
UsdexParityParityShape::Define(
    const UsdStagePtr &stage, const SdfPath &path)
{
    static TfToken usdPrimTypeName("ParityShape");
    if (!stage) {
        TF_CODING_ERROR("Invalid stage");
        return UsdexParityParityShape();
    }
    return UsdexParityParityShape(
        stage->DefinePrim(path, usdPrimTypeName));
}

/* virtual */
UsdSchemaKind UsdexParityParityShape::_GetSchemaKind() const
{
    return UsdexParityParityShape::schemaKind;
}

/* static */
const TfType &
UsdexParityParityShape::_GetStaticTfType()
{
    static TfType tfType = TfType::Find<UsdexParityParityShape>();
    return tfType;
}

/* static */
bool 
UsdexParityParityShape::_IsTypedSchema()
{
    static bool isTyped = _GetStaticTfType().IsA<UsdTyped>();
    return isTyped;
}

/* virtual */
const TfType &
UsdexParityParityShape::_GetTfType() const
{
    return _GetStaticTfType();
}

UsdAttribute
UsdexParityParityShape::GetParityShapeSizeAttr() const
{
    return GetPrim().GetAttribute(UsdexParityTokens->parityShapeSize);
}

UsdAttribute
UsdexParityParityShape::CreateParityShapeSizeAttr(VtValue const &defaultValue, bool writeSparsely) const
{
    return UsdSchemaBase::_CreateAttr(UsdexParityTokens->parityShapeSize,
                       SdfValueTypeNames->Half,
                       /* custom = */ false,
                       SdfVariabilityVarying,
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
UsdexParityParityShape::GetSchemaAttributeNames(bool includeInherited)
{
    static TfTokenVector localNames = {
        UsdexParityTokens->parityShapeSize,
    };
    static TfTokenVector allNames =
        _ConcatenateAttributeNames(
            UsdGeomGprim::GetSchemaAttributeNames(true),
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
