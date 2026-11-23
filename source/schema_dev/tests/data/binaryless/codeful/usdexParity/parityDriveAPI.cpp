//
// Copyright 2016 Pixar
//
// Licensed under the terms set forth in the LICENSE.txt file available at
// https://openusd.org/license.
//
#include "usdexParity/parityDriveAPI.h"
#include "pxr/usd/usd/schemaRegistry.h"
#include "pxr/usd/usd/typed.h"

#include "pxr/usd/sdf/types.h"
#include "pxr/usd/sdf/assetPath.h"

PXR_NAMESPACE_OPEN_SCOPE

// Register the schema with the TfType system.
TF_REGISTRY_FUNCTION(TfType)
{
    TfType::Define<UsdexParityParityDriveAPI,
        TfType::Bases< UsdAPISchemaBase > >();
    
}

/* virtual */
UsdexParityParityDriveAPI::~UsdexParityParityDriveAPI()
{
}

/* static */
UsdexParityParityDriveAPI
UsdexParityParityDriveAPI::Get(const UsdStagePtr &stage, const SdfPath &path)
{
    if (!stage) {
        TF_CODING_ERROR("Invalid stage");
        return UsdexParityParityDriveAPI();
    }
    TfToken name;
    if (!IsParityDriveAPIPath(path, &name)) {
        TF_CODING_ERROR("Invalid parityDrive path <%s>.", path.GetText());
        return UsdexParityParityDriveAPI();
    }
    return UsdexParityParityDriveAPI(stage->GetPrimAtPath(path.GetPrimPath()), name);
}

UsdexParityParityDriveAPI
UsdexParityParityDriveAPI::Get(const UsdPrim &prim, const TfToken &name)
{
    return UsdexParityParityDriveAPI(prim, name);
}

/* static */
std::vector<UsdexParityParityDriveAPI>
UsdexParityParityDriveAPI::GetAll(const UsdPrim &prim)
{
    std::vector<UsdexParityParityDriveAPI> schemas;
    
    for (const auto &schemaName :
         UsdAPISchemaBase::_GetMultipleApplyInstanceNames(prim, _GetStaticTfType())) {
        schemas.emplace_back(prim, schemaName);
    }

    return schemas;
}


/* static */
bool 
UsdexParityParityDriveAPI::IsSchemaPropertyBaseName(const TfToken &baseName)
{
    static TfTokenVector attrsAndRels = {
        UsdSchemaRegistry::GetMultipleApplyNameTemplateBaseName(
            UsdexParityTokens->parityDrive_MultipleApplyTemplate_Stiffness),
        UsdSchemaRegistry::GetMultipleApplyNameTemplateBaseName(
            UsdexParityTokens->parityDrive_MultipleApplyTemplate_Type),
        UsdSchemaRegistry::GetMultipleApplyNameTemplateBaseName(
            UsdexParityTokens->parityDrive_MultipleApplyTemplate_Target),
    };

    return find(attrsAndRels.begin(), attrsAndRels.end(), baseName)
            != attrsAndRels.end();
}

/* static */
bool
UsdexParityParityDriveAPI::IsParityDriveAPIPath(
    const SdfPath &path, TfToken *name)
{
    if (!path.IsPropertyPath()) {
        return false;
    }

    std::string propertyName = path.GetName();
    TfTokenVector tokens = SdfPath::TokenizeIdentifierAsTokens(propertyName);

    // The baseName of the  path can't be one of the 
    // schema properties. We should validate this in the creation (or apply)
    // API.
    TfToken baseName = *tokens.rbegin();
    if (IsSchemaPropertyBaseName(baseName)) {
        return false;
    }

    if (tokens.size() >= 2
        && tokens[0] == UsdexParityTokens->parityDrive) {
        *name = TfToken(propertyName.substr(
           UsdexParityTokens->parityDrive.GetString().size() + 1));
        return true;
    }

    return false;
}

/* virtual */
UsdSchemaKind UsdexParityParityDriveAPI::_GetSchemaKind() const
{
    return UsdexParityParityDriveAPI::schemaKind;
}

/* static */
bool
UsdexParityParityDriveAPI::CanApply(
    const UsdPrim &prim, const TfToken &name, std::string *whyNot)
{
    return prim.CanApplyAPI<UsdexParityParityDriveAPI>(name, whyNot);
}

/* static */
UsdexParityParityDriveAPI
UsdexParityParityDriveAPI::Apply(const UsdPrim &prim, const TfToken &name)
{
    if (prim.ApplyAPI<UsdexParityParityDriveAPI>(name)) {
        return UsdexParityParityDriveAPI(prim, name);
    }
    return UsdexParityParityDriveAPI();
}

/* static */
const TfType &
UsdexParityParityDriveAPI::_GetStaticTfType()
{
    static TfType tfType = TfType::Find<UsdexParityParityDriveAPI>();
    return tfType;
}

/* static */
bool 
UsdexParityParityDriveAPI::_IsTypedSchema()
{
    static bool isTyped = _GetStaticTfType().IsA<UsdTyped>();
    return isTyped;
}

/* virtual */
const TfType &
UsdexParityParityDriveAPI::_GetTfType() const
{
    return _GetStaticTfType();
}

/// Returns the property name prefixed with the correct namespace prefix, which
/// is composed of the the API's propertyNamespacePrefix metadata and the
/// instance name of the API.
static inline
TfToken
_GetNamespacedPropertyName(const TfToken instanceName, const TfToken propName)
{
    return UsdSchemaRegistry::MakeMultipleApplyNameInstance(propName, instanceName);
}

UsdAttribute
UsdexParityParityDriveAPI::GetStiffnessAttr() const
{
    return GetPrim().GetAttribute(
        _GetNamespacedPropertyName(
            GetName(),
            UsdexParityTokens->parityDrive_MultipleApplyTemplate_Stiffness));
}

UsdAttribute
UsdexParityParityDriveAPI::CreateStiffnessAttr(VtValue const &defaultValue, bool writeSparsely) const
{
    return UsdSchemaBase::_CreateAttr(
                       _GetNamespacedPropertyName(
                            GetName(),
                           UsdexParityTokens->parityDrive_MultipleApplyTemplate_Stiffness),
                       SdfValueTypeNames->Float,
                       /* custom = */ false,
                       SdfVariabilityVarying,
                       defaultValue,
                       writeSparsely);
}

UsdAttribute
UsdexParityParityDriveAPI::GetTypeAttr() const
{
    return GetPrim().GetAttribute(
        _GetNamespacedPropertyName(
            GetName(),
            UsdexParityTokens->parityDrive_MultipleApplyTemplate_Type));
}

UsdAttribute
UsdexParityParityDriveAPI::CreateTypeAttr(VtValue const &defaultValue, bool writeSparsely) const
{
    return UsdSchemaBase::_CreateAttr(
                       _GetNamespacedPropertyName(
                            GetName(),
                           UsdexParityTokens->parityDrive_MultipleApplyTemplate_Type),
                       SdfValueTypeNames->Token,
                       /* custom = */ false,
                       SdfVariabilityUniform,
                       defaultValue,
                       writeSparsely);
}

UsdRelationship
UsdexParityParityDriveAPI::GetTargetRel() const
{
    return GetPrim().GetRelationship(
        _GetNamespacedPropertyName(
            GetName(),
            UsdexParityTokens->parityDrive_MultipleApplyTemplate_Target));
}

UsdRelationship
UsdexParityParityDriveAPI::CreateTargetRel() const
{
    return GetPrim().CreateRelationship(
                       _GetNamespacedPropertyName(
                           GetName(),
                           UsdexParityTokens->parityDrive_MultipleApplyTemplate_Target),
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
UsdexParityParityDriveAPI::GetSchemaAttributeNames(bool includeInherited)
{
    static TfTokenVector localNames = {
        UsdexParityTokens->parityDrive_MultipleApplyTemplate_Stiffness,
        UsdexParityTokens->parityDrive_MultipleApplyTemplate_Type,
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

/*static*/
TfTokenVector
UsdexParityParityDriveAPI::GetSchemaAttributeNames(
    bool includeInherited, const TfToken &instanceName)
{
    const TfTokenVector &attrNames = GetSchemaAttributeNames(includeInherited);
    if (instanceName.IsEmpty()) {
        return attrNames;
    }
    TfTokenVector result;
    result.reserve(attrNames.size());
    for (const TfToken &attrName : attrNames) {
        result.push_back(
            UsdSchemaRegistry::MakeMultipleApplyNameInstance(attrName, instanceName));
    }
    return result;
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
