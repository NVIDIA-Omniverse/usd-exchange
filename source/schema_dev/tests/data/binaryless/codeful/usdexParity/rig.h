//
// Copyright 2016 Pixar
//
// Licensed under the terms set forth in the LICENSE.txt file available at
// https://openusd.org/license.
//
#ifndef USDEXPARITY_GENERATED_RIG_H
#define USDEXPARITY_GENERATED_RIG_H

/// \file usdexParity/rig.h

#include "pxr/pxr.h"
#include "usdexParity/api.h"
#include "usdexParity/parityBase.h"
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
// PARITYRIG                                                                  //
// -------------------------------------------------------------------------- //

/// \class UsdexParityRig
///
/// A concrete typed schema, with a class name that differs from its schema name.
///
class UsdexParityRig : public UsdexParityParityBase
{
public:
    /// Compile time constant representing what kind of schema this class is.
    ///
    /// \sa UsdSchemaKind
    static const UsdSchemaKind schemaKind = UsdSchemaKind::ConcreteTyped;

    /// Construct a UsdexParityRig on UsdPrim \p prim .
    /// Equivalent to UsdexParityRig::Get(prim.GetStage(), prim.GetPath())
    /// for a \em valid \p prim, but will not immediately throw an error for
    /// an invalid \p prim
    explicit UsdexParityRig(const UsdPrim& prim=UsdPrim())
        : UsdexParityParityBase(prim)
    {
    }

    /// Construct a UsdexParityRig on the prim held by \p schemaObj .
    /// Should be preferred over UsdexParityRig(schemaObj.GetPrim()),
    /// as it preserves SchemaBase state.
    explicit UsdexParityRig(const UsdSchemaBase& schemaObj)
        : UsdexParityParityBase(schemaObj)
    {
    }

    /// Destructor.
    USDEXPARITY_API
    virtual ~UsdexParityRig();

    /// Return a vector of names of all pre-declared attributes for this schema
    /// class and all its ancestor classes.  Does not include attributes that
    /// may be authored by custom/extended methods of the schemas involved.
    USDEXPARITY_API
    static const TfTokenVector &
    GetSchemaAttributeNames(bool includeInherited=true);

    /// Return a UsdexParityRig holding the prim adhering to this
    /// schema at \p path on \p stage.  If no prim exists at \p path on
    /// \p stage, or if the prim at that path does not adhere to this schema,
    /// return an invalid schema object.  This is shorthand for the following:
    ///
    /// \code
    /// UsdexParityRig(stage->GetPrimAtPath(path));
    /// \endcode
    ///
    USDEXPARITY_API
    static UsdexParityRig
    Get(const UsdStagePtr &stage, const SdfPath &path);

    /// Attempt to ensure a \a UsdPrim adhering to this schema at \p path
    /// is defined (according to UsdPrim::IsDefined()) on this stage.
    ///
    /// If a prim adhering to this schema at \p path is already defined on this
    /// stage, return that prim.  Otherwise author an \a SdfPrimSpec with
    /// \a specifier == \a SdfSpecifierDef and this schema's prim type name for
    /// the prim at \p path at the current EditTarget.  Author \a SdfPrimSpec s
    /// with \p specifier == \a SdfSpecifierDef and empty typeName at the
    /// current EditTarget for any nonexistent, or existing but not \a Defined
    /// ancestors.
    ///
    /// The given \a path must be an absolute prim path that does not contain
    /// any variant selections.
    ///
    /// If it is impossible to author any of the necessary PrimSpecs, (for
    /// example, in case \a path cannot map to the current UsdEditTarget's
    /// namespace) issue an error and return an invalid \a UsdPrim.
    ///
    /// Note that this method may return a defined prim whose typeName does not
    /// specify this schema class, in case a stronger typeName opinion overrides
    /// the opinion at the current EditTarget.
    ///
    USDEXPARITY_API
    static UsdexParityRig
    Define(const UsdStagePtr &stage, const SdfPath &path);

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
    // PARITYRIGCOUNT 
    // --------------------------------------------------------------------- //
    /// An int.
    ///
    /// | ||
    /// | -- | -- |
    /// | Declaration | `int parity:rig:count = 3` |
    /// | C++ Type | int |
    /// | \ref Usd_Datatypes "Usd Type" | SdfValueTypeNames->Int |
    USDEXPARITY_API
    UsdAttribute GetParityRigCountAttr() const;

    /// See GetParityRigCountAttr(), and also 
    /// \ref Usd_Create_Or_Get_Property for when to use Get vs Create.
    /// If specified, author \p defaultValue as the attribute's default,
    /// sparsely (when it makes sense to do so) if \p writeSparsely is \c true -
    /// the default for \p writeSparsely is \c false.
    USDEXPARITY_API
    UsdAttribute CreateParityRigCountAttr(VtValue const &defaultValue = VtValue(), bool writeSparsely=false) const;

public:
    // --------------------------------------------------------------------- //
    // PARITYRIGENABLED 
    // --------------------------------------------------------------------- //
    /// A bool.
    ///
    /// | ||
    /// | -- | -- |
    /// | Declaration | `bool parity:rig:enabled = 1` |
    /// | C++ Type | bool |
    /// | \ref Usd_Datatypes "Usd Type" | SdfValueTypeNames->Bool |
    USDEXPARITY_API
    UsdAttribute GetParityRigEnabledAttr() const;

    /// See GetParityRigEnabledAttr(), and also 
    /// \ref Usd_Create_Or_Get_Property for when to use Get vs Create.
    /// If specified, author \p defaultValue as the attribute's default,
    /// sparsely (when it makes sense to do so) if \p writeSparsely is \c true -
    /// the default for \p writeSparsely is \c false.
    USDEXPARITY_API
    UsdAttribute CreateParityRigEnabledAttr(VtValue const &defaultValue = VtValue(), bool writeSparsely=false) const;

public:
    // --------------------------------------------------------------------- //
    // PARITYRIGLABEL 
    // --------------------------------------------------------------------- //
    /// A string.
    ///
    /// | ||
    /// | -- | -- |
    /// | Declaration | `string parity:rig:label = "rig"` |
    /// | C++ Type | std::string |
    /// | \ref Usd_Datatypes "Usd Type" | SdfValueTypeNames->String |
    USDEXPARITY_API
    UsdAttribute GetParityRigLabelAttr() const;

    /// See GetParityRigLabelAttr(), and also 
    /// \ref Usd_Create_Or_Get_Property for when to use Get vs Create.
    /// If specified, author \p defaultValue as the attribute's default,
    /// sparsely (when it makes sense to do so) if \p writeSparsely is \c true -
    /// the default for \p writeSparsely is \c false.
    USDEXPARITY_API
    UsdAttribute CreateParityRigLabelAttr(VtValue const &defaultValue = VtValue(), bool writeSparsely=false) const;

public:
    // --------------------------------------------------------------------- //
    // PARITYRIGTEXTURE 
    // --------------------------------------------------------------------- //
    /// An asset path, without a fallback, as usdGenSchema would write the absolute path of one into generatedSchema.usda.
    ///
    /// | ||
    /// | -- | -- |
    /// | Declaration | `asset parity:rig:texture` |
    /// | C++ Type | SdfAssetPath |
    /// | \ref Usd_Datatypes "Usd Type" | SdfValueTypeNames->Asset |
    USDEXPARITY_API
    UsdAttribute GetParityRigTextureAttr() const;

    /// See GetParityRigTextureAttr(), and also 
    /// \ref Usd_Create_Or_Get_Property for when to use Get vs Create.
    /// If specified, author \p defaultValue as the attribute's default,
    /// sparsely (when it makes sense to do so) if \p writeSparsely is \c true -
    /// the default for \p writeSparsely is \c false.
    USDEXPARITY_API
    UsdAttribute CreateParityRigTextureAttr(VtValue const &defaultValue = VtValue(), bool writeSparsely=false) const;

public:
    // --------------------------------------------------------------------- //
    // PARITYRIGOFFSET 
    // --------------------------------------------------------------------- //
    /// A float3.
    ///
    /// | ||
    /// | -- | -- |
    /// | Declaration | `float3 parity:rig:offset = (1, 2, 3)` |
    /// | C++ Type | GfVec3f |
    /// | \ref Usd_Datatypes "Usd Type" | SdfValueTypeNames->Float3 |
    USDEXPARITY_API
    UsdAttribute GetParityRigOffsetAttr() const;

    /// See GetParityRigOffsetAttr(), and also 
    /// \ref Usd_Create_Or_Get_Property for when to use Get vs Create.
    /// If specified, author \p defaultValue as the attribute's default,
    /// sparsely (when it makes sense to do so) if \p writeSparsely is \c true -
    /// the default for \p writeSparsely is \c false.
    USDEXPARITY_API
    UsdAttribute CreateParityRigOffsetAttr(VtValue const &defaultValue = VtValue(), bool writeSparsely=false) const;

public:
    // --------------------------------------------------------------------- //
    // PARITYRIGTINT 
    // --------------------------------------------------------------------- //
    /// A color.
    ///
    /// | ||
    /// | -- | -- |
    /// | Declaration | `color3f parity:rig:tint = (0.5, 0.25, 0.125)` |
    /// | C++ Type | GfVec3f |
    /// | \ref Usd_Datatypes "Usd Type" | SdfValueTypeNames->Color3f |
    USDEXPARITY_API
    UsdAttribute GetParityRigTintAttr() const;

    /// See GetParityRigTintAttr(), and also 
    /// \ref Usd_Create_Or_Get_Property for when to use Get vs Create.
    /// If specified, author \p defaultValue as the attribute's default,
    /// sparsely (when it makes sense to do so) if \p writeSparsely is \c true -
    /// the default for \p writeSparsely is \c false.
    USDEXPARITY_API
    UsdAttribute CreateParityRigTintAttr(VtValue const &defaultValue = VtValue(), bool writeSparsely=false) const;

public:
    // --------------------------------------------------------------------- //
    // PARITYRIGPOINTS 
    // --------------------------------------------------------------------- //
    /// An array of points.
    ///
    /// | ||
    /// | -- | -- |
    /// | Declaration | `point3f[] parity:rig:points = [(0, 0, 0), (1, 1, 1)]` |
    /// | C++ Type | VtArray<GfVec3f> |
    /// | \ref Usd_Datatypes "Usd Type" | SdfValueTypeNames->Point3fArray |
    USDEXPARITY_API
    UsdAttribute GetParityRigPointsAttr() const;

    /// See GetParityRigPointsAttr(), and also 
    /// \ref Usd_Create_Or_Get_Property for when to use Get vs Create.
    /// If specified, author \p defaultValue as the attribute's default,
    /// sparsely (when it makes sense to do so) if \p writeSparsely is \c true -
    /// the default for \p writeSparsely is \c false.
    USDEXPARITY_API
    UsdAttribute CreateParityRigPointsAttr(VtValue const &defaultValue = VtValue(), bool writeSparsely=false) const;

public:
    // --------------------------------------------------------------------- //
    // PARITYRIGFRAME 
    // --------------------------------------------------------------------- //
    /// A matrix.
    ///
    /// | ||
    /// | -- | -- |
    /// | Declaration | `matrix4d parity:rig:frame = ( (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1) )` |
    /// | C++ Type | GfMatrix4d |
    /// | \ref Usd_Datatypes "Usd Type" | SdfValueTypeNames->Matrix4d |
    USDEXPARITY_API
    UsdAttribute GetParityRigFrameAttr() const;

    /// See GetParityRigFrameAttr(), and also 
    /// \ref Usd_Create_Or_Get_Property for when to use Get vs Create.
    /// If specified, author \p defaultValue as the attribute's default,
    /// sparsely (when it makes sense to do so) if \p writeSparsely is \c true -
    /// the default for \p writeSparsely is \c false.
    USDEXPARITY_API
    UsdAttribute CreateParityRigFrameAttr(VtValue const &defaultValue = VtValue(), bool writeSparsely=false) const;

public:
    // --------------------------------------------------------------------- //
    // PARITYRIGORIENTATION 
    // --------------------------------------------------------------------- //
    /// A quaternion.
    ///
    /// | ||
    /// | -- | -- |
    /// | Declaration | `quatf parity:rig:orientation = (1, 0, 0, 0)` |
    /// | C++ Type | GfQuatf |
    /// | \ref Usd_Datatypes "Usd Type" | SdfValueTypeNames->Quatf |
    USDEXPARITY_API
    UsdAttribute GetParityRigOrientationAttr() const;

    /// See GetParityRigOrientationAttr(), and also 
    /// \ref Usd_Create_Or_Get_Property for when to use Get vs Create.
    /// If specified, author \p defaultValue as the attribute's default,
    /// sparsely (when it makes sense to do so) if \p writeSparsely is \c true -
    /// the default for \p writeSparsely is \c false.
    USDEXPARITY_API
    UsdAttribute CreateParityRigOrientationAttr(VtValue const &defaultValue = VtValue(), bool writeSparsely=false) const;

public:
    // --------------------------------------------------------------------- //
    // PARITYRIGUVS 
    // --------------------------------------------------------------------- //
    /// An array of texture coordinates, without a fallback.
    ///
    /// | ||
    /// | -- | -- |
    /// | Declaration | `texCoord2f[] parity:rig:uvs` |
    /// | C++ Type | VtArray<GfVec2f> |
    /// | \ref Usd_Datatypes "Usd Type" | SdfValueTypeNames->TexCoord2fArray |
    USDEXPARITY_API
    UsdAttribute GetParityRigUvsAttr() const;

    /// See GetParityRigUvsAttr(), and also 
    /// \ref Usd_Create_Or_Get_Property for when to use Get vs Create.
    /// If specified, author \p defaultValue as the attribute's default,
    /// sparsely (when it makes sense to do so) if \p writeSparsely is \c true -
    /// the default for \p writeSparsely is \c false.
    USDEXPARITY_API
    UsdAttribute CreateParityRigUvsAttr(VtValue const &defaultValue = VtValue(), bool writeSparsely=false) const;

public:
    // --------------------------------------------------------------------- //
    // PARITYRIGTAGS 
    // --------------------------------------------------------------------- //
    /// An array of tokens.
    ///
    /// | ||
    /// | -- | -- |
    /// | Declaration | `token[] parity:rig:tags = ["a", "b"]` |
    /// | C++ Type | VtArray<TfToken> |
    /// | \ref Usd_Datatypes "Usd Type" | SdfValueTypeNames->TokenArray |
    USDEXPARITY_API
    UsdAttribute GetParityRigTagsAttr() const;

    /// See GetParityRigTagsAttr(), and also 
    /// \ref Usd_Create_Or_Get_Property for when to use Get vs Create.
    /// If specified, author \p defaultValue as the attribute's default,
    /// sparsely (when it makes sense to do so) if \p writeSparsely is \c true -
    /// the default for \p writeSparsely is \c false.
    USDEXPARITY_API
    UsdAttribute CreateParityRigTagsAttr(VtValue const &defaultValue = VtValue(), bool writeSparsely=false) const;

public:
    // --------------------------------------------------------------------- //
    // ALIAS 
    // --------------------------------------------------------------------- //
    /// A float whose accessors are renamed.
    ///
    /// | ||
    /// | -- | -- |
    /// | Declaration | `float parity:rig:renamed = 0` |
    /// | C++ Type | float |
    /// | \ref Usd_Datatypes "Usd Type" | SdfValueTypeNames->Float |
    USDEXPARITY_API
    UsdAttribute GetAliasAttr() const;

    /// See GetAliasAttr(), and also 
    /// \ref Usd_Create_Or_Get_Property for when to use Get vs Create.
    /// If specified, author \p defaultValue as the attribute's default,
    /// sparsely (when it makes sense to do so) if \p writeSparsely is \c true -
    /// the default for \p writeSparsely is \c false.
    USDEXPARITY_API
    UsdAttribute CreateAliasAttr(VtValue const &defaultValue = VtValue(), bool writeSparsely=false) const;

public:
    // --------------------------------------------------------------------- //
    // PARITYRIGSENSORS 
    // --------------------------------------------------------------------- //
    /// A relationship.
    ///
    USDEXPARITY_API
    UsdRelationship GetParityRigSensorsRel() const;

    /// See GetParityRigSensorsRel(), and also 
    /// \ref Usd_Create_Or_Get_Property for when to use Get vs Create
    USDEXPARITY_API
    UsdRelationship CreateParityRigSensorsRel() const;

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
