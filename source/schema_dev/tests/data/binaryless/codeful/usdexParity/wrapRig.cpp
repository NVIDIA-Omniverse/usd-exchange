//
// Copyright 2016 Pixar
//
// Licensed under the terms set forth in the LICENSE.txt file available at
// https://openusd.org/license.
//
#include "usdexParity/rig.h"
#include "pxr/usd/usd/schemaBase.h"

#include "pxr/usd/sdf/primSpec.h"

#include "pxr/usd/usd/pyConversions.h"
#include "pxr/base/tf/pyContainerConversions.h"
#include "pxr/base/tf/pyResultConversions.h"
#include "pxr/base/tf/pyUtils.h"
#include "pxr/base/tf/wrapTypeHelpers.h"

#include "pxr/external/boost/python.hpp"

#include <string>

PXR_NAMESPACE_USING_DIRECTIVE

using namespace pxr_boost::python;

namespace {

#define WRAP_CUSTOM                                                     \
    template <class Cls> static void _CustomWrapCode(Cls &_class)

// fwd decl.
WRAP_CUSTOM;

        
static UsdAttribute
_CreateParityRigCountAttr(UsdexParityRig &self,
                                      object defaultVal, bool writeSparsely) {
    return self.CreateParityRigCountAttr(
        UsdPythonToSdfType(defaultVal, SdfValueTypeNames->Int), writeSparsely);
}
        
static UsdAttribute
_CreateParityRigEnabledAttr(UsdexParityRig &self,
                                      object defaultVal, bool writeSparsely) {
    return self.CreateParityRigEnabledAttr(
        UsdPythonToSdfType(defaultVal, SdfValueTypeNames->Bool), writeSparsely);
}
        
static UsdAttribute
_CreateParityRigLabelAttr(UsdexParityRig &self,
                                      object defaultVal, bool writeSparsely) {
    return self.CreateParityRigLabelAttr(
        UsdPythonToSdfType(defaultVal, SdfValueTypeNames->String), writeSparsely);
}
        
static UsdAttribute
_CreateParityRigTextureAttr(UsdexParityRig &self,
                                      object defaultVal, bool writeSparsely) {
    return self.CreateParityRigTextureAttr(
        UsdPythonToSdfType(defaultVal, SdfValueTypeNames->Asset), writeSparsely);
}
        
static UsdAttribute
_CreateParityRigOffsetAttr(UsdexParityRig &self,
                                      object defaultVal, bool writeSparsely) {
    return self.CreateParityRigOffsetAttr(
        UsdPythonToSdfType(defaultVal, SdfValueTypeNames->Float3), writeSparsely);
}
        
static UsdAttribute
_CreateParityRigTintAttr(UsdexParityRig &self,
                                      object defaultVal, bool writeSparsely) {
    return self.CreateParityRigTintAttr(
        UsdPythonToSdfType(defaultVal, SdfValueTypeNames->Color3f), writeSparsely);
}
        
static UsdAttribute
_CreateParityRigPointsAttr(UsdexParityRig &self,
                                      object defaultVal, bool writeSparsely) {
    return self.CreateParityRigPointsAttr(
        UsdPythonToSdfType(defaultVal, SdfValueTypeNames->Point3fArray), writeSparsely);
}
        
static UsdAttribute
_CreateParityRigFrameAttr(UsdexParityRig &self,
                                      object defaultVal, bool writeSparsely) {
    return self.CreateParityRigFrameAttr(
        UsdPythonToSdfType(defaultVal, SdfValueTypeNames->Matrix4d), writeSparsely);
}
        
static UsdAttribute
_CreateParityRigOrientationAttr(UsdexParityRig &self,
                                      object defaultVal, bool writeSparsely) {
    return self.CreateParityRigOrientationAttr(
        UsdPythonToSdfType(defaultVal, SdfValueTypeNames->Quatf), writeSparsely);
}
        
static UsdAttribute
_CreateParityRigUvsAttr(UsdexParityRig &self,
                                      object defaultVal, bool writeSparsely) {
    return self.CreateParityRigUvsAttr(
        UsdPythonToSdfType(defaultVal, SdfValueTypeNames->TexCoord2fArray), writeSparsely);
}
        
static UsdAttribute
_CreateParityRigTagsAttr(UsdexParityRig &self,
                                      object defaultVal, bool writeSparsely) {
    return self.CreateParityRigTagsAttr(
        UsdPythonToSdfType(defaultVal, SdfValueTypeNames->TokenArray), writeSparsely);
}
        
static UsdAttribute
_CreateAliasAttr(UsdexParityRig &self,
                                      object defaultVal, bool writeSparsely) {
    return self.CreateAliasAttr(
        UsdPythonToSdfType(defaultVal, SdfValueTypeNames->Float), writeSparsely);
}

static std::string
_Repr(const UsdexParityRig &self)
{
    std::string primRepr = TfPyRepr(self.GetPrim());
    return TfStringPrintf(
        "UsdexParity.Rig(%s)",
        primRepr.c_str());
}

} // anonymous namespace

void wrapUsdexParityRig()
{
    typedef UsdexParityRig This;

    class_<This, bases<UsdexParityParityBase> >
        cls("Rig");

    cls
        .def(init<UsdPrim>(arg("prim")))
        .def(init<UsdSchemaBase const&>(arg("schemaObj")))
        .def(TfTypePythonClass())

        .def("Get", &This::Get, (arg("stage"), arg("path")))
        .staticmethod("Get")

        .def("Define", &This::Define, (arg("stage"), arg("path")))
        .staticmethod("Define")

        .def("GetSchemaAttributeNames",
             &This::GetSchemaAttributeNames,
             arg("includeInherited")=true,
             return_value_policy<TfPySequenceToList>())
        .staticmethod("GetSchemaAttributeNames")

        .def("_GetStaticTfType", (TfType const &(*)()) TfType::Find<This>,
             return_value_policy<return_by_value>())
        .staticmethod("_GetStaticTfType")

        .def(!self)

        
        .def("GetParityRigCountAttr",
             &This::GetParityRigCountAttr)
        .def("CreateParityRigCountAttr",
             &_CreateParityRigCountAttr,
             (arg("defaultValue")=object(),
              arg("writeSparsely")=false))
        
        .def("GetParityRigEnabledAttr",
             &This::GetParityRigEnabledAttr)
        .def("CreateParityRigEnabledAttr",
             &_CreateParityRigEnabledAttr,
             (arg("defaultValue")=object(),
              arg("writeSparsely")=false))
        
        .def("GetParityRigLabelAttr",
             &This::GetParityRigLabelAttr)
        .def("CreateParityRigLabelAttr",
             &_CreateParityRigLabelAttr,
             (arg("defaultValue")=object(),
              arg("writeSparsely")=false))
        
        .def("GetParityRigTextureAttr",
             &This::GetParityRigTextureAttr)
        .def("CreateParityRigTextureAttr",
             &_CreateParityRigTextureAttr,
             (arg("defaultValue")=object(),
              arg("writeSparsely")=false))
        
        .def("GetParityRigOffsetAttr",
             &This::GetParityRigOffsetAttr)
        .def("CreateParityRigOffsetAttr",
             &_CreateParityRigOffsetAttr,
             (arg("defaultValue")=object(),
              arg("writeSparsely")=false))
        
        .def("GetParityRigTintAttr",
             &This::GetParityRigTintAttr)
        .def("CreateParityRigTintAttr",
             &_CreateParityRigTintAttr,
             (arg("defaultValue")=object(),
              arg("writeSparsely")=false))
        
        .def("GetParityRigPointsAttr",
             &This::GetParityRigPointsAttr)
        .def("CreateParityRigPointsAttr",
             &_CreateParityRigPointsAttr,
             (arg("defaultValue")=object(),
              arg("writeSparsely")=false))
        
        .def("GetParityRigFrameAttr",
             &This::GetParityRigFrameAttr)
        .def("CreateParityRigFrameAttr",
             &_CreateParityRigFrameAttr,
             (arg("defaultValue")=object(),
              arg("writeSparsely")=false))
        
        .def("GetParityRigOrientationAttr",
             &This::GetParityRigOrientationAttr)
        .def("CreateParityRigOrientationAttr",
             &_CreateParityRigOrientationAttr,
             (arg("defaultValue")=object(),
              arg("writeSparsely")=false))
        
        .def("GetParityRigUvsAttr",
             &This::GetParityRigUvsAttr)
        .def("CreateParityRigUvsAttr",
             &_CreateParityRigUvsAttr,
             (arg("defaultValue")=object(),
              arg("writeSparsely")=false))
        
        .def("GetParityRigTagsAttr",
             &This::GetParityRigTagsAttr)
        .def("CreateParityRigTagsAttr",
             &_CreateParityRigTagsAttr,
             (arg("defaultValue")=object(),
              arg("writeSparsely")=false))
        
        .def("GetAliasAttr",
             &This::GetAliasAttr)
        .def("CreateAliasAttr",
             &_CreateAliasAttr,
             (arg("defaultValue")=object(),
              arg("writeSparsely")=false))

        
        .def("GetParityRigSensorsRel",
             &This::GetParityRigSensorsRel)
        .def("CreateParityRigSensorsRel",
             &This::CreateParityRigSensorsRel)
        .def("__repr__", ::_Repr)
    ;

    _CustomWrapCode(cls);
}

// ===================================================================== //
// Feel free to add custom code below this line, it will be preserved by 
// the code generator.  The entry point for your custom code should look
// minimally like the following:
//
// WRAP_CUSTOM {
//     _class
//         .def("MyCustomMethod", ...)
//     ;
// }
//
// Of course any other ancillary or support code may be provided.
// 
// Just remember to wrap code in the appropriate delimiters:
// 'namespace {', '}'.
//
// ===================================================================== //
// --(BEGIN CUSTOM CODE)--

namespace {

WRAP_CUSTOM {
}

}
