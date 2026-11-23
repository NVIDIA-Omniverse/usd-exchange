//
// Copyright 2016 Pixar
//
// Licensed under the terms set forth in the LICENSE.txt file available at
// https://openusd.org/license.
//
#ifndef USDEXPARITY_GENERATED_PARITYBASE_H
#define USDEXPARITY_GENERATED_PARITYBASE_H

/// \file usdexParity/parityBase.h

#include "pxr/pxr.h"
#include "usdexParity/api.h"
#include "pxr/usd/usdGeom/xform.h"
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
// PARITYBASE                                                                 //
// -------------------------------------------------------------------------- //

/// \class UsdexParityParityBase
///
/// An abstract typed schema, which another schema of its library inherits from.
/// 
/// Its documentation spans "several" lines.
///
/// For any described attribute \em Fallback \em Value or \em Allowed \em Values below
/// that are text/tokens, the actual token is published and defined in \ref UsdexParityTokens.
/// So to set an attribute to the value "rightHanded", use UsdexParityTokens->rightHanded
/// as the value.
///
class UsdexParityParityBase : public UsdGeomXform
{
public:
    /// Compile time constant representing what kind of schema this class is.
    ///
    /// \sa UsdSchemaKind
    static const UsdSchemaKind schemaKind = UsdSchemaKind::AbstractTyped;

    /// Construct a UsdexParityParityBase on UsdPrim \p prim .
    /// Equivalent to UsdexParityParityBase::Get(prim.GetStage(), prim.GetPath())
    /// for a \em valid \p prim, but will not immediately throw an error for
    /// an invalid \p prim
    explicit UsdexParityParityBase(const UsdPrim& prim=UsdPrim())
        : UsdGeomXform(prim)
    {
    }

    /// Construct a UsdexParityParityBase on the prim held by \p schemaObj .
    /// Should be preferred over UsdexParityParityBase(schemaObj.GetPrim()),
    /// as it preserves SchemaBase state.
    explicit UsdexParityParityBase(const UsdSchemaBase& schemaObj)
        : UsdGeomXform(schemaObj)
    {
    }

    /// Destructor.
    USDEXPARITY_API
    virtual ~UsdexParityParityBase();

    /// Return a vector of names of all pre-declared attributes for this schema
    /// class and all its ancestor classes.  Does not include attributes that
    /// may be authored by custom/extended methods of the schemas involved.
    USDEXPARITY_API
    static const TfTokenVector &
    GetSchemaAttributeNames(bool includeInherited=true);

    /// Return a UsdexParityParityBase holding the prim adhering to this
    /// schema at \p path on \p stage.  If no prim exists at \p path on
    /// \p stage, or if the prim at that path does not adhere to this schema,
    /// return an invalid schema object.  This is shorthand for the following:
    ///
    /// \code
    /// UsdexParityParityBase(stage->GetPrimAtPath(path));
    /// \endcode
    ///
    USDEXPARITY_API
    static UsdexParityParityBase
    Get(const UsdStagePtr &stage, const SdfPath &path);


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
    // PARITYBASEMASS 
    // --------------------------------------------------------------------- //
    /// A double with a fallback.
    ///
    /// | ||
    /// | -- | -- |
    /// | Declaration | `double parity:base:mass = 1.5` |
    /// | C++ Type | double |
    /// | \ref Usd_Datatypes "Usd Type" | SdfValueTypeNames->Double |
    USDEXPARITY_API
    UsdAttribute GetParityBaseMassAttr() const;

    /// See GetParityBaseMassAttr(), and also 
    /// \ref Usd_Create_Or_Get_Property for when to use Get vs Create.
    /// If specified, author \p defaultValue as the attribute's default,
    /// sparsely (when it makes sense to do so) if \p writeSparsely is \c true -
    /// the default for \p writeSparsely is \c false.
    USDEXPARITY_API
    UsdAttribute CreateParityBaseMassAttr(VtValue const &defaultValue = VtValue(), bool writeSparsely=false) const;

public:
    // --------------------------------------------------------------------- //
    // PARITYBASEMODE 
    // --------------------------------------------------------------------- //
    /// A uniform token with allowed tokens, including the empty token.
    ///
    /// | ||
    /// | -- | -- |
    /// | Declaration | `uniform token parity:base:mode = "auto"` |
    /// | C++ Type | TfToken |
    /// | \ref Usd_Datatypes "Usd Type" | SdfValueTypeNames->Token |
    /// | \ref SdfVariability "Variability" | SdfVariabilityUniform |
    /// | \ref UsdexParityTokens "Allowed Values" | auto, manual, "" |
    USDEXPARITY_API
    UsdAttribute GetParityBaseModeAttr() const;

    /// See GetParityBaseModeAttr(), and also 
    /// \ref Usd_Create_Or_Get_Property for when to use Get vs Create.
    /// If specified, author \p defaultValue as the attribute's default,
    /// sparsely (when it makes sense to do so) if \p writeSparsely is \c true -
    /// the default for \p writeSparsely is \c false.
    USDEXPARITY_API
    UsdAttribute CreateParityBaseModeAttr(VtValue const &defaultValue = VtValue(), bool writeSparsely=false) const;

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
