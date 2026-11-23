//
// Copyright 2016 Pixar
//
// Licensed under the terms set forth in the LICENSE.txt file available at
// https://openusd.org/license.
//
// GENERATED FILE.  DO NOT EDIT.
#include "pxr/external/boost/python/class.hpp"
#include "usdexParity/tokens.h"

PXR_NAMESPACE_USING_DIRECTIVE

#define _ADD_TOKEN(cls, name) \
    cls.add_static_property(#name, +[]() { return UsdexParityTokens->name.GetString(); });

void wrapUsdexParityTokens()
{
    pxr_boost::python::class_<UsdexParityTokensType, pxr_boost::python::noncopyable>
        cls("Tokens", pxr_boost::python::no_init);
    _ADD_TOKEN(cls, acceleration);
    _ADD_TOKEN(cls, auto_);
    _ADD_TOKEN(cls, camera);
    _ADD_TOKEN(cls, force);
    _ADD_TOKEN(cls, lidar);
    _ADD_TOKEN(cls, manual);
    _ADD_TOKEN(cls, parityBaseMass);
    _ADD_TOKEN(cls, parityBaseMode);
    _ADD_TOKEN(cls, parityDrive);
    _ADD_TOKEN(cls, parityDrive_MultipleApplyTemplate_Stiffness);
    _ADD_TOKEN(cls, parityDrive_MultipleApplyTemplate_Target);
    _ADD_TOKEN(cls, parityDrive_MultipleApplyTemplate_Type);
    _ADD_TOKEN(cls, parityInfoNote);
    _ADD_TOKEN(cls, parityLibraryToken);
    _ADD_TOKEN(cls, parityRigCount);
    _ADD_TOKEN(cls, parityRigEnabled);
    _ADD_TOKEN(cls, parityRigFrame);
    _ADD_TOKEN(cls, parityRigLabel);
    _ADD_TOKEN(cls, parityRigOffset);
    _ADD_TOKEN(cls, parityRigOrientation);
    _ADD_TOKEN(cls, parityRigPoints);
    _ADD_TOKEN(cls, parityRigRenamed);
    _ADD_TOKEN(cls, parityRigSensors);
    _ADD_TOKEN(cls, parityRigTags);
    _ADD_TOKEN(cls, parityRigTexture);
    _ADD_TOKEN(cls, parityRigTint);
    _ADD_TOKEN(cls, parityRigUvs);
    _ADD_TOKEN(cls, paritySensorKind);
    _ADD_TOKEN(cls, paritySensorRange);
    _ADD_TOKEN(cls, paritySensorTarget);
    _ADD_TOKEN(cls, parityShapeSize);
    _ADD_TOKEN(cls, radar);
    _ADD_TOKEN(cls, rigToken);
    _ADD_TOKEN(cls, ParityBase);
    _ADD_TOKEN(cls, ParityDriveAPI);
    _ADD_TOKEN(cls, ParityInfoAPI);
    _ADD_TOKEN(cls, ParityRig);
    _ADD_TOKEN(cls, ParitySensorAPI);
    _ADD_TOKEN(cls, ParityShape);
}
