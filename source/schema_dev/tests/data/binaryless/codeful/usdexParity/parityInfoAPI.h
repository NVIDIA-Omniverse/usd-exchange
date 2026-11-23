//
// Copyright 2016 Pixar
//
// Licensed under the terms set forth in the LICENSE.txt file available at
// https://openusd.org/license.
//
#ifndef USDEXPARITY_GENERATED_PARITYINFOAPI_H
#define USDEXPARITY_GENERATED_PARITYINFOAPI_H

/// \file usdexParity/parityInfoAPI.h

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
// PARITYINFOAPI                                                              //
// -------------------------------------------------------------------------- //

/// \class UsdexParityParityInfoAPI
///
/// A non-applied API schema.
///
class UsdexParityParityInfoAPI : public UsdAPISchemaBase
{
public:
    /// Compile time constant representing what kind of schema this class is.
    ///
    /// \sa UsdSchemaKind
    static const UsdSchemaKind schemaKind = UsdSchemaKind::NonAppliedAPI;

    /// Construct a UsdexParityParityInfoAPI on UsdPrim \p prim .
    /// Equivalent to UsdexParityParityInfoAPI::Get(prim.GetStage(), prim.GetPath())
    /// for a \em valid \p prim, but will not immediately throw an error for
    /// an invalid \p prim
    explicit UsdexParityParityInfoAPI(const UsdPrim& prim=UsdPrim())
        : UsdAPISchemaBase(prim)
    {
    }

    /// Construct a UsdexParityParityInfoAPI on the prim held by \p schemaObj .
    /// Should be preferred over UsdexParityParityInfoAPI(schemaObj.GetPrim()),
    /// as it preserves SchemaBase state.
    explicit UsdexParityParityInfoAPI(const UsdSchemaBase& schemaObj)
        : UsdAPISchemaBase(schemaObj)
    {
    }

    /// Destructor.
    USDEXPARITY_API
    virtual ~UsdexParityParityInfoAPI();

    /// Return a vector of names of all pre-declared attributes for this schema
    /// class and all its ancestor classes.  Does not include attributes that
    /// may be authored by custom/extended methods of the schemas involved.
    USDEXPARITY_API
    static const TfTokenVector &
    GetSchemaAttributeNames(bool includeInherited=true);

    /// Return a UsdexParityParityInfoAPI holding the prim adhering to this
    /// schema at \p path on \p stage.  If no prim exists at \p path on
    /// \p stage, or if the prim at that path does not adhere to this schema,
    /// return an invalid schema object.  This is shorthand for the following:
    ///
    /// \code
    /// UsdexParityParityInfoAPI(stage->GetPrimAtPath(path));
    /// \endcode
    ///
    USDEXPARITY_API
    static UsdexParityParityInfoAPI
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
    // PARITYINFONOTE 
    // --------------------------------------------------------------------- //
    /// A string.
    ///
    /// | ||
    /// | -- | -- |
    /// | Declaration | `string parity:info:note = ""` |
    /// | C++ Type | std::string |
    /// | \ref Usd_Datatypes "Usd Type" | SdfValueTypeNames->String |
    USDEXPARITY_API
    UsdAttribute GetParityInfoNoteAttr() const;

    /// See GetParityInfoNoteAttr(), and also 
    /// \ref Usd_Create_Or_Get_Property for when to use Get vs Create.
    /// If specified, author \p defaultValue as the attribute's default,
    /// sparsely (when it makes sense to do so) if \p writeSparsely is \c true -
    /// the default for \p writeSparsely is \c false.
    USDEXPARITY_API
    UsdAttribute CreateParityInfoNoteAttr(VtValue const &defaultValue = VtValue(), bool writeSparsely=false) const;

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
