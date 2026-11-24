# SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

import importlib
import json
import os
import sys

from pxr import Gf, Sdf, Tf, Usd, UsdGeom

# the binaryless package, or the codeful build's module, whose reprs qualify their class names with its name
UsdexParity = importlib.import_module(sys.argv[1])

results = []


def _errorName(error):
    if isinstance(error, Tf.ErrorException):
        return "Tf.ErrorException"
    # the compiled bindings raise Boost.Python.ArgumentError, which is a TypeError
    if isinstance(error, TypeError):
        return "TypeError"
    return type(error).__name__


def _format(value):
    if isinstance(value, Usd.Attribute):
        if not value:
            return "invalid attribute"
        return f"{value.GetName()} {value.GetTypeName()} {value.GetVariability()} authored={value.HasAuthoredValue()} value={value.Get()!r}"
    if isinstance(value, Usd.Relationship):
        if not value:
            return "invalid relationship"
        return f"{value.GetName()} targets={[str(target) for target in value.GetTargets()]}"
    if isinstance(value, Usd.SchemaBase):
        return f"{repr(value).removeprefix(UsdexParity.__name__ + '.')} valid={bool(value)}"
    if isinstance(value, Usd.PrimDefinition):
        return f"definition {sorted(value.GetPropertyNames())}"
    if isinstance(value, Tf.Type):
        return value.typeName
    if isinstance(value, (list, tuple)):
        return [_format(item) for item in value]
    if type(value).__name__ in ("_CanApplyResult", "_CanApplyAPIResult"):
        return f"{bool(value)} whyNot={value.whyNot!r}"
    return repr(value)


def record(label, call):
    if os.environ.get("USDEX_PARITY_TRACE"):
        print(label, file=sys.stderr, flush=True)
    try:
        value = _format(call())
    except Exception as error:
        value = f"raises {_errorName(error)}"
    results.append([label, value])


classes = [
    UsdexParity.ParityBase,
    UsdexParity.Rig,
    UsdexParity.ParityShape,
    UsdexParity.ParitySensorAPI,
    UsdexParity.ParityDriveAPI,
    UsdexParity.ParityInfoAPI,
]

# the module
record("tokens", lambda: sorted((name, getattr(UsdexParity.Tokens, name)) for name in dir(UsdexParity.Tokens) if not name.startswith("_")))
for cls in classes:
    record(f"{cls.__name__} TfType", cls._GetStaticTfType)
    record(f"{cls.__name__} local attribute names", lambda: cls.GetSchemaAttributeNames(False))
    record(f"{cls.__name__} attribute names", lambda: cls.GetSchemaAttributeNames(True))
    record(f"{cls.__name__} default attribute names", cls.GetSchemaAttributeNames)
record("typed class bases", lambda: [base.__name__ for base in UsdexParity.Rig.__mro__[:5]])
record("drive instance attribute names", lambda: UsdexParity.ParityDriveAPI.GetSchemaAttributeNames(False, "x"))
record("drive inherited instance attribute names", lambda: UsdexParity.ParityDriveAPI.GetSchemaAttributeNames(True, "y"))

stage = Usd.Stage.CreateInMemory()

# typed schemas
record("define without a stage", lambda: UsdexParity.Rig.Define(None, "/rig"))
record("get without a stage", lambda: UsdexParity.Rig.Get(None, "/rig"))
rig = UsdexParity.Rig.Define(stage, "/rig")
record("define", lambda: rig)
record("define again", lambda: UsdexParity.Rig.Define(stage, Sdf.Path("/rig")))
record("type name", lambda: rig.GetPrim().GetTypeName())
record("get", lambda: UsdexParity.Rig.Get(stage, "/rig"))
record("get missing", lambda: UsdexParity.Rig.Get(stage, Sdf.Path("/missing")))
record("default constructed", lambda: UsdexParity.Rig())
record("constructed from a schema object", lambda: UsdexParity.Rig(rig))
record("base class", lambda: UsdexParity.ParityBase(rig.GetPrim()))
xform = UsdGeom.Xform.Define(stage, "/xform")
record("other type", lambda: UsdexParity.Rig(xform.GetPrim()))
record("other type base", lambda: UsdexParity.ParityBase(xform.GetPrim()))
record("rig is a prim of its type", lambda: rig.GetPrim().IsA(UsdexParity.Rig._GetStaticTfType()))
record("rig is a base", lambda: rig.GetPrim().IsA(UsdexParity.ParityBase._GetStaticTfType()))
record("rig is an xform", lambda: rig.GetPrim().IsA(UsdGeom.Xform))
record("inherited API", lambda: rig.GetXformOpOrderAttr())
record("inherited xform op", lambda: rig.AddTranslateOp().GetOpName())
shape = UsdexParity.ParityShape.Define(stage, "/shape")
record("shape", lambda: shape)
record("shape inherited API", lambda: shape.GetDisplayColorAttr())
record("shape size", lambda: shape.GetParityShapeSizeAttr())

for name, schema in (("rig", rig), ("base", UsdexParity.ParityBase(rig.GetPrim()))):
    record(f"{name} kind", schema.GetSchemaKind)
    record(f"{name} concrete", schema.IsConcrete)
    record(f"{name} typed", schema.IsTyped)
    record(f"{name} API", schema.IsAPISchema)
    record(f"{name} applied", schema.IsAppliedAPISchema)
    record(f"{name} multiple-apply", schema.IsMultipleApplyAPISchema)
    record(f"{name} definition", schema.GetSchemaClassPrimDefinition)
    record(f"{name} path", schema.GetPath)

# attributes, their fallbacks, & the values they convert to
for getter in (
    "GetParityBaseMassAttr",
    "GetParityBaseModeAttr",
    "GetParityRigCountAttr",
    "GetParityRigEnabledAttr",
    "GetParityRigLabelAttr",
    "GetParityRigTextureAttr",
    "GetParityRigOffsetAttr",
    "GetParityRigTintAttr",
    "GetParityRigPointsAttr",
    "GetParityRigFrameAttr",
    "GetParityRigOrientationAttr",
    "GetParityRigUvsAttr",
    "GetParityRigTagsAttr",
    "GetAliasAttr",
):
    record(f"fallback {getter}", getattr(rig, getter))

record("create without a value", lambda: rig.CreateParityRigLabelAttr())
for creator, value in (
    ("CreateParityBaseMassAttr", 2),
    ("CreateParityBaseModeAttr", "manual"),
    ("CreateParityRigCountAttr", 7.0),
    ("CreateParityRigEnabledAttr", 0),
    ("CreateParityRigLabelAttr", "label"),
    ("CreateParityRigTextureAttr", "./texture.png"),
    ("CreateParityRigTextureAttr", Sdf.AssetPath("./other.png")),
    ("CreateParityRigOffsetAttr", [4, 5, 6]),
    ("CreateParityRigTintAttr", (1, 0, 0)),
    ("CreateParityRigTintAttr", Gf.Vec3d(0, 1, 0)),
    ("CreateParityRigPointsAttr", [(1, 2, 3), (4, 5, 6)]),
    ("CreateParityRigFrameAttr", Gf.Matrix4d(2)),
    ("CreateParityRigOrientationAttr", Gf.Quatf(0, 1, 0, 0)),
    ("CreateParityRigUvsAttr", [(0, 1)]),
    ("CreateParityRigTagsAttr", ["x", "y"]),
    ("CreateAliasAttr", 3),
):
    record(f"{creator}({value!r})", lambda: getattr(rig, creator)(value))
record("create with an invalid value", lambda: rig.CreateParityRigCountAttr("count"))
record("after an invalid value", rig.GetParityRigCountAttr)
record("create with keywords", lambda: rig.CreateParityBaseMassAttr(defaultValue=4.5, writeSparsely=False))

# sparse authoring
sparse = UsdexParity.Rig.Define(stage, "/sparse")
for creator, value in (
    ("CreateParityBaseMassAttr", 1.5),
    ("CreateParityBaseMassAttr", None),
    ("CreateParityBaseModeAttr", "auto"),
    ("CreateParityRigCountAttr", 3.0),
    ("CreateParityRigEnabledAttr", 1),
    ("CreateParityRigOffsetAttr", [1, 2, 3]),
    ("CreateParityRigTintAttr", Gf.Vec3f(0.5, 0.25, 0.125)),
    ("CreateParityRigPointsAttr", [(0, 0, 0), (1, 1, 1)]),
    ("CreateParityRigTagsAttr", ["a", "b"]),
    ("CreateParityRigUvsAttr", []),
    ("CreateAliasAttr", 0),
):
    record(f"sparse {creator}({value!r})", lambda: getattr(sparse, creator)(value, True))
record("sparse properties", lambda: sorted(sparse.GetPrim().GetPrimStack()[0].properties.keys()))
record("sparse different value", lambda: sparse.CreateParityBaseMassAttr(2.5, True))
record("sparse fallback after authoring", lambda: sparse.CreateParityBaseMassAttr(1.5, True))
record("sparse invalid value", lambda: sparse.CreateParityRigLabelAttr(1, True))

# relationships
record("relationship", rig.GetParityRigSensorsRel)
record("create relationship", lambda: rig.CreateParityRigSensorsRel())
rig.CreateParityRigSensorsRel().SetTargets(["/rig/a", "/rig/b"])
record("relationship targets", rig.GetParityRigSensorsRel)

# single-apply API schemas
prim = UsdGeom.Xform.Define(stage, "/prim").GetPrim()
record("sensor before apply", lambda: UsdexParity.ParitySensorAPI(prim))
record("sensor can apply", lambda: UsdexParity.ParitySensorAPI.CanApply(prim))
record("sensor can apply to a pseudo root", lambda: UsdexParity.ParitySensorAPI.CanApply(stage.GetPseudoRoot()))
sensor = UsdexParity.ParitySensorAPI.Apply(prim)
record("sensor apply", lambda: sensor)
record("sensor apply to a pseudo root", lambda: UsdexParity.ParitySensorAPI.Apply(stage.GetPseudoRoot()))
record("sensor applied", prim.GetAppliedSchemas)
record("sensor has API", lambda: prim.HasAPI(UsdexParity.ParitySensorAPI._GetStaticTfType()))
record("sensor get", lambda: UsdexParity.ParitySensorAPI.Get(stage, "/prim"))
record("sensor default constructed", lambda: UsdexParity.ParitySensorAPI())
record("sensor from schema object", lambda: UsdexParity.ParitySensorAPI(xform))
record("sensor kind", sensor.GetSchemaKind)
record("sensor applied API", sensor.IsAppliedAPISchema)
record("sensor multiple-apply", sensor.IsMultipleApplyAPISchema)
record("sensor definition", sensor.GetSchemaClassPrimDefinition)
record("sensor kind fallback", sensor.GetParitySensorKindAttr)
record("sensor sparse fallback", lambda: sensor.CreateParitySensorRangeAttr(10, True))
record("sensor sparse value", lambda: sensor.CreateParitySensorRangeAttr(25, True))
record("sensor kind value", lambda: sensor.CreateParitySensorKindAttr("lidar"))
sensor.CreateParitySensorTargetRel().AddTarget("/prim")
record("sensor target", sensor.GetParitySensorTargetRel)
prim.RemoveAPI(UsdexParity.ParitySensorAPI._GetStaticTfType())
record("sensor after remove", lambda: sensor)

# multiple-apply API schemas
drives = UsdGeom.Xform.Define(stage, "/drives").GetPrim()
record("drive can apply", lambda: UsdexParity.ParityDriveAPI.CanApply(drives, "x"))
record("drive before apply", lambda: UsdexParity.ParityDriveAPI(drives, "x"))
x = UsdexParity.ParityDriveAPI.Apply(drives, "x")
y = UsdexParity.ParityDriveAPI.Apply(drives, "y")
record("drive apply", lambda: [x, y])
record("drive applied", drives.GetAppliedSchemas)
record("drive has API", lambda: drives.HasAPI(UsdexParity.ParityDriveAPI._GetStaticTfType(), "x"))
record("drive get all", lambda: UsdexParity.ParityDriveAPI.GetAll(drives))
record("drive get by name", lambda: UsdexParity.ParityDriveAPI.Get(drives, "y"))
record("drive get by path", lambda: UsdexParity.ParityDriveAPI.Get(stage, "/drives.parityDrive:y"))
record("drive get by keywords", lambda: UsdexParity.ParityDriveAPI.Get(stage=stage, path=Sdf.Path("/drives.parityDrive:x")))
record("drive get by prim keywords", lambda: UsdexParity.ParityDriveAPI.Get(prim=drives, name="x"))
record("drive get by invalid path", lambda: UsdexParity.ParityDriveAPI.Get(stage, "/drives.other:x"))
record("drive get without a stage", lambda: UsdexParity.ParityDriveAPI.Get(None, "/drives.parityDrive:x"))
record("drive constructed with a prim only", lambda: UsdexParity.ParityDriveAPI(drives))
record("drive default constructed", lambda: UsdexParity.ParityDriveAPI())
record("drive constructed from a schema object", lambda: UsdexParity.ParityDriveAPI(x, "y"))
record("drive unapplied name", lambda: UsdexParity.ParityDriveAPI(drives, "z"))
for path in (
    "/drives.parityDrive:x",
    "/drives.parityDrive:x:y",
    "/drives.parityDrive:x:stiffness",
    "/drives.parityDrive",
    "/drives.other:x",
    "/drives",
):
    record(f"is drive path {path}", lambda: UsdexParity.ParityDriveAPI.IsParityDriveAPIPath(path))
record("is drive Sdf.Path", lambda: UsdexParity.ParityDriveAPI.IsParityDriveAPIPath(Sdf.Path("/drives.parityDrive:y")))
record("drive kind", x.GetSchemaKind)
record("drive multiple-apply", x.IsMultipleApplyAPISchema)
record("drive definition", x.GetSchemaClassPrimDefinition)
record("drive stiffness", x.GetStiffnessAttr)
record("drive type", y.GetTypeAttr)
record("drive sparse fallback", lambda: x.CreateStiffnessAttr(0, True))
record("drive value", lambda: x.CreateStiffnessAttr(5))
record("drive other instance", y.GetStiffnessAttr)
record("drive type value", lambda: y.CreateTypeAttr("acceleration"))
x.CreateTargetRel().SetTargets(["/drives"])
record("drive target", x.GetTargetRel)
record("drive unapplied stiffness", lambda: UsdexParity.ParityDriveAPI(drives, "z").GetStiffnessAttr())

# non-applied API schemas
record("info", lambda: UsdexParity.ParityInfoAPI(drives))
record("info default constructed", lambda: UsdexParity.ParityInfoAPI())
record("info get", lambda: UsdexParity.ParityInfoAPI.Get(stage, "/drives"))
record("info kind", lambda: UsdexParity.ParityInfoAPI(drives).GetSchemaKind())
record("info applied", lambda: UsdexParity.ParityInfoAPI(drives).IsAppliedAPISchema())
record("info definition", lambda: UsdexParity.ParityInfoAPI(drives).GetSchemaClassPrimDefinition())
record("info note", lambda: UsdexParity.ParityInfoAPI(drives).GetParityInfoNoteAttr())
record("info create note", lambda: UsdexParity.ParityInfoAPI(drives).CreateParityInfoNoteAttr("note"))

record("layer", lambda: stage.GetRootLayer().ExportToString().splitlines())

print(json.dumps(results, indent=1))
