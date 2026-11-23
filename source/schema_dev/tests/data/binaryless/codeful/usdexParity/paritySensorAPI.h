//
// Copyright 2016 Pixar
//
// Licensed under the terms set forth in the LICENSE.txt file available at
// https://openusd.org/license.
//
#ifndef USDEXPARITY_GENERATED_PARITYSENSORAPI_H
#define USDEXPARITY_GENERATED_PARITYSENSORAPI_H

/// \file usdexParity/paritySensorAPI.h

#include "pxr/pxr.h"
#include "usdexParity/api.h"
#include "pxr/usd/usd/apiSchemaBase.h"
#include "pxr/usd/usd/prim.h"
#include "pxr/usd/usd/stage.h"
#include "usdexParity/tokens.h"

#include "pxr/base/vt/value.h"

#include "pxr/base/gf/vec3d.h"
#include "pxr/base/gf/vec3f.h"
#include "pxr/base/gf/matrix4d.h"

#include "pxr/base/tf/token.h"
#include "pxr/base/tf/type.h"

PXR_NAMESPACE_OPEN_SCOPE

class SdfAssetPath;

// -------------------------------------------------------------------------- //
// PARITYSENSORAPI                                                            //
// -------------------------------------------------------------------------- //

/// \class UsdexParityParitySensorAPI
///
/// A single-apply API schema.
///
/// For any described attribute \em Fallback \em Value or \em Allowed \em Values below
/// that are text/tokens, the actual token is published and defined in \ref UsdexParityTokens.
/// So to set an attribute to the value "rightHanded", use UsdexParityTokens->rightHanded
/// as the value.
///
class UsdexParityParitySensorAPI : public UsdAPISchemaBase
{
public:
    /// Compile time constant representing what kind of schema this class is.
    ///
    /// \sa UsdSchemaKind
    static const UsdSchemaKind schemaKind = UsdSchemaKind::SingleApplyAPI;

    /// Construct a UsdexParityParitySensorAPI on UsdPrim \p prim .
    /// Equivalent to UsdexParityParitySensorAPI::Get(prim.GetStage(), prim.GetPath())
    /// for a \em valid \p prim, but will not immediately throw an error for
    /// an invalid \p prim
    explicit UsdexParityParitySensorAPI(const UsdPrim& prim=UsdPrim())
        : UsdAPISchemaBase(prim)
    {
    }

    /// Construct a UsdexParityParitySensorAPI on the prim held by \p schemaObj .
    /// Should be preferred over UsdexParityParitySensorAPI(schemaObj.GetPrim()),
    /// as it preserves SchemaBase state.
    explicit UsdexParityParitySensorAPI(const UsdSchemaBase& schemaObj)
        : UsdAPISchemaBase(schemaObj)
    {
    }

    /// Destructor.
    USDEXPARITY_API
    virtual ~UsdexParityParitySensorAPI();

    /// Return a vector of names of all pre-declared attributes for this schema
    /// class and all its ancestor classes.  Does not include attributes that
    /// may be authored by custom/extended methods of the schemas involved.
    USDEXPARITY_API
    static const TfTokenVector &
    GetSchemaAttributeNames(bool includeInherited=true);

    /// Return a UsdexParityParitySensorAPI holding the prim adhering to this
    /// schema at \p path on \p stage.  If no prim exists at \p path on
    /// \p stage, or if the prim at that path does not adhere to this schema,
    /// return an invalid schema object.  This is shorthand for the following:
    ///
    /// \code
    /// UsdexParityParitySensorAPI(stage->GetPrimAtPath(path));
    /// \endcode
    ///
    USDEXPARITY_API
    static UsdexParityParitySensorAPI
    Get(const UsdStagePtr &stage, const SdfPath &path);


    /// Returns true if this <b>single-apply</b> API schema can be applied to 
    /// the given \p prim. If this schema can not be a applied to the prim, 
    /// this returns false and, if provided, populates \p whyNot with the 
    /// reason it can not be applied.
    /// 
    /// Note that if CanApply returns false, that does not necessarily imply
    /// that calling Apply will fail. Callers are expected to call CanApply
    /// before calling Apply if they want to ensure that it is valid to 
    /// apply a schema.
    /// 
    /// \sa UsdPrim::GetAppliedSchemas()
    /// \sa UsdPrim::HasAPI()
    /// \sa UsdPrim::CanApplyAPI()
    /// \sa UsdPrim::ApplyAPI()
    /// \sa UsdPrim::RemoveAPI()
    ///
    USDEXPARITY_API
    static bool 
    CanApply(const UsdPrim &prim, std::string *whyNot=nullptr);

    /// Applies this <b>single-apply</b> API schema to the given \p prim.
    /// This information is stored by adding "ParitySensorAPI" to the 
    /// token-valued, listOp metadata \em apiSchemas on the prim.
    /// 
    /// \return A valid UsdexParityParitySensorAPI object is returned upon success. 
    /// An invalid (or empty) UsdexParityParitySensorAPI object is returned upon 
    /// failure. See \ref UsdPrim::ApplyAPI() for conditions 
    /// resulting in failure. 
    /// 
    /// \sa UsdPrim::GetAppliedSchemas()
    /// \sa UsdPrim::HasAPI()
    /// \sa UsdPrim::CanApplyAPI()
    /// \sa UsdPrim::ApplyAPI()
    /// \sa UsdPrim::RemoveAPI()
    ///
    USDEXPARITY_API
    static UsdexParityParitySensorAPI 
    Apply(const UsdPrim &prim);

protected:
    /// Returns the kind of schema this class belongs to.
    ///
    /// \sa UsdSchemaKind
    USDEXPARITY_API
    UsdSchemaKind _GetSchemaKind() const override;

private:
    // needs to invoke _GetStaticTfType.
    friend class UsdSchemaRegistry;
    USDEXPARITY_API
    static const TfType &_GetStaticTfType();

    static bool _IsTypedSchema();

    // override SchemaBase virtuals.
    USDEXPARITY_API
    const TfType &_GetTfType() const override;

public:
    // --------------------------------------------------------------------- //
    // PARITYSENSORKIND 
    // --------------------------------------------------------------------- //
    /// A token with allowed tokens, whose documentation ends with a quote, e.g. "camera"
    ///
    /// | ||
    /// | -- | -- |
    /// | Declaration | `token parity:sensor:kind = "camera"` |
    /// | C++ Type | TfToken |
    /// | \ref Usd_Datatypes "Usd Type" | SdfValueTypeNames->Token |
    /// | \ref UsdexParityTokens "Allowed Values" | camera, lidar, radar |
    USDEXPARITY_API
    UsdAttribute GetParitySensorKindAttr() const;

    /// See GetParitySensorKindAttr(), and also 
    /// \ref Usd_Create_Or_Get_Property for when to use Get vs Create.
    /// If specified, author \p defaultValue as the attribute's default,
    /// sparsely (when it makes sense to do so) if \p writeSparsely is \c true -
    /// the default for \p writeSparsely is \c false.
    USDEXPARITY_API
    UsdAttribute CreateParitySensorKindAttr(VtValue const &defaultValue = VtValue(), bool writeSparsely=false) const;

public:
    // --------------------------------------------------------------------- //
    // PARITYSENSORRANGE 
    // --------------------------------------------------------------------- //
    /// A float.
    ///
    /// | ||
    /// | -- | -- |
    /// | Declaration | `float parity:sensor:range = 10` |
    /// | C++ Type | float |
    /// | \ref Usd_Datatypes "Usd Type" | SdfValueTypeNames->Float |
    USDEXPARITY_API
    UsdAttribute GetParitySensorRangeAttr() const;

    /// See GetParitySensorRangeAttr(), and also 
    /// \ref Usd_Create_Or_Get_Property for when to use Get vs Create.
    /// If specified, author \p defaultValue as the attribute's default,
    /// sparsely (when it makes sense to do so) if \p writeSparsely is \c true -
    /// the default for \p writeSparsely is \c false.
    USDEXPARITY_API
    UsdAttribute CreateParitySensorRangeAttr(VtValue const &defaultValue = VtValue(), bool writeSparsely=false) const;

public:
    // --------------------------------------------------------------------- //
    // PARITYSENSORTARGET 
    // --------------------------------------------------------------------- //
    /// A relationship.
    ///
    USDEXPARITY_API
    UsdRelationship GetParitySensorTargetRel() const;

    /// See GetParitySensorTargetRel(), and also 
    /// \ref Usd_Create_Or_Get_Property for when to use Get vs Create
    USDEXPARITY_API
    UsdRelationship CreateParitySensorTargetRel() const;

public:
    // ===================================================================== //
    // Feel free to add custom code below this line, it will be preserved by 
    // the code generator. 
    //
    // Just remember to: 
    //  - Close the class declaration with }; 
    //  - Close the namespace with PXR_NAMESPACE_CLOSE_SCOPE
    //  - Close the include guard with #endif
    // ===================================================================== //
    // --(BEGIN CUSTOM CODE)--
};

PXR_NAMESPACE_CLOSE_SCOPE

#endif
