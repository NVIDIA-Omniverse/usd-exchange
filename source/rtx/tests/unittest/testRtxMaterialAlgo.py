# SPDX-FileCopyrightText: Copyright (c) 2023-2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

import os
import re
from typing import Any, List

import usd_validation_nvidia
import usdex.core
import usdex.rtx
import usdex.test
from pxr import Gf, Sdf, Sdr, Tf, Usd, UsdGeom, UsdShade, UsdUtils, Vt

# Description of a simple plane mesh with connected UVs
FACE_VERTEX_COUNTS = Vt.IntArray([4])
FACE_VERTEX_INDICES = Vt.IntArray([0, 1, 2, 3])
POINTS = Vt.Vec3fArray(
    [
        Gf.Vec3f(0.0, 0.0, 0.0),
        Gf.Vec3f(0.0, 0.0, 1.0),
        Gf.Vec3f(1.0, 0.0, 1.0),
        Gf.Vec3f(1.0, 0.0, 0.0),
    ]
)
UVS = usdex.core.Vec2fPrimvarData(
    UsdGeom.Tokens.faceVarying, Vt.Vec2fArray([Gf.Vec2f(0.0, 0.0), Gf.Vec2f(0.0, 1.0), Gf.Vec2f(1.0, 1.0)]), Vt.IntArray([0, 1, 2, 1])
)


def computeEffectiveShaderInputValue(shaderInput):
    """Given a shader input compute the effective value of it accounting for connections"""
    # This is complicated by the differing functions available across OpenUsd versions
    if hasattr(shaderInput, "GetValueProducingAttributes"):
        return shaderInput.GetValueProducingAttributes()[0].Get()
    else:
        return shaderInput.GetValueProducingAttribute()[0].Get()


def assertMetadataValueEqual(testCase: usdex.test.TestCase, actual: Any, expected: Any):
    if isinstance(expected, Gf.Vec3f):
        testCase.assertTrue(Gf.IsClose(actual, expected, 1e-6), msg=f"{actual} != {expected}")
    else:
        testCase.assertEqual(actual, expected)


def assertLimitMetadata(
    testCase: usdex.test.TestCase,
    shaderInput: UsdShade.Input,
    expectedSdrMetadata: dict[str, str],
    expectedLimits: dict[str, dict[str, Any]],
):
    testCase.assertTrue(shaderInput.HasSdrMetadata())
    testCase.assertFalse(shaderInput.HasSdrMetadataByKey("default"))
    for key, value in expectedSdrMetadata.items():
        testCase.assertEqual(shaderInput.GetSdrMetadataByKey(key), value)
        testCase.assertNotIn(key, shaderInput.GetAttr().GetCustomData())

    limits = shaderInput.GetAttr().GetMetadata("limits")
    testCase.assertTrue(limits)
    for subDictKey, expectedSubDict in expectedLimits.items():
        testCase.assertIn(subDictKey, limits)
        for key, expectedValue in expectedSubDict.items():
            testCase.assertIn(key, limits[subDictKey])
            assertMetadataValueEqual(testCase, limits[subDictKey][key], expectedValue)


def checkMdlSdrComplianceIssue(issue):
    """Bypass `ShaderSdrCompliance` issues raised for MDL shaders when the runtime cannot parse them

    That rule resolves each shader id through `Sdr`, and the MDL parser ships with Omniverse rather than OpenUSD, so every MDL
    shader is reported as non compliant unless the runtime under test provides one.
    """
    if "mdl" in Sdr.Registry().GetAllShaderNodeSourceTypes():
        return False
    return bool(re.match(r"sourceType 'mdl' specified on shader prim .* not found in sdrRegistry\.", issue.message))


class MaterialAlgoTest(usdex.test.TestCase):

    defaultValidationIssuePredicates = [checkMdlSdrComplianceIssue]

    def setUp(self):
        super().setUp()

        self.validationEngine.disable_rule(usd_validation_nvidia.NormalsExistChecker)

    @staticmethod
    def allowedIssuePredicates() -> List[usd_validation_nvidia.IssuePredicates]:
        """Return a list of callables that determine if an issue can be bypassed by tests"""

        def checkUnresolvableDependenciesIssue(issue):
            # special case for MDL material libraries
            if re.match(r"Found unresolvable external dependency '.*\.(mdl)'\.", issue.message):
                return True

        # Allows any issue reporting `The path "Omni*.mdl" does not exist.` to be bypassed.
        omniMdlPredicate = usd_validation_nvidia.IssuePredicates.And(
            usd_validation_nvidia.IssuePredicates.ContainsMessage("The path Omni"),
            usd_validation_nvidia.IssuePredicates.ContainsMessage(".mdl does not exist."),
        )

        return [omniMdlPredicate, checkUnresolvableDependenciesIssue, checkMdlSdrComplianceIssue]

    @staticmethod
    def getExpectedResolveDiagMsgs(*specs):
        # Each spec is a (failCount, mdlName) pair describing one composition of the stage. The whole sequence is
        # doubled because the native usdz-package validator and usd-validation-nvidia's own dependency analysis each
        # localize the stage via UsdUtilsComputeAllDependencies, so every unresolvable reference resolves (and warns) twice.
        single = []
        for failCount, mdlName in specs:
            # OpenUSD 26.08+ de-duplicates the repeated identical reference-resolution warnings emitted during composition
            if not MaterialAlgoTest.isUsdOlderThan("0.26.08"):
                failCount = min(failCount, 1)
            single += [(Tf.TF_DIAGNOSTIC_WARNING_TYPE, f".*Failed to resolve reference @{mdlName}@")] * failCount
        return single * 2

    def _createTestStage(self):
        stage = Usd.Stage.CreateInMemory()
        usdex.core.configureStage(stage, self.defaultPrimName, self.defaultUpAxis, self.defaultLinearUnits, self.defaultAuthoringMetadata)
        defaultPrimPath = stage.GetDefaultPrim().GetPath()
        UsdGeom.Xform.Define(stage, defaultPrimPath)

        # Define two non-xformable (Geometry and Looks) prims with no transforms
        materialsScopeName = UsdUtils.GetMaterialsScopeName()
        geometryScopeName = "Geometry"
        geometryScopePath = defaultPrimPath.AppendChild(geometryScopeName)

        UsdGeom.Scope.Define(stage, geometryScopePath)
        UsdGeom.Scope.Define(stage, defaultPrimPath.AppendChild(materialsScopeName))

        # Define xformable (Xform) prim with a UsdGeomCylinder (Cylinder) as a child
        xformPath = geometryScopePath.AppendChild("Xform")
        cylinderPath = xformPath.AppendChild("Cylinder")
        UsdGeom.Xform.Define(stage, xformPath)
        UsdGeom.Cylinder.Define(stage, cylinderPath)

        # Add a GeomMesh (Plane) as another child of Xform
        path = xformPath.AppendChild("Plane")
        plane = usdex.core.definePolyMesh(stage, path, FACE_VERTEX_COUNTS, FACE_VERTEX_INDICES, POINTS, uvs=UVS)
        transform = Gf.Transform()
        transform.SetTranslation(Gf.Vec3d(0.0, 0.0, 5.0))
        transform.SetScale(Gf.Vec3d(5.0, 1.0, 5.0))
        usdex.core.setLocalTransform(plane.GetPrim(), transform)

        self.assertIsValidUsd(stage)
        return stage

    def assertFractionalOpacityEnabled(self, stage):
        """Validate that the fractionalCutoutOpacity render setting has been explicitly authored and is enabled"""
        # We check the root layer because only custom data stored there is respected, but in reality we should have authored this into the current
        # edit target for the stage. The current logic is sufficient for testing.
        layer = stage.GetRootLayer()

        # Custom layer data should exist and contain "renderSettings"
        self.assertTrue(layer.HasCustomLayerData)
        self.assertIn("renderSettings", layer.customLayerData)
        renderSettings = layer.customLayerData["renderSettings"]

        # The render settings should contain "rtx:raytracing:fractionalCutoutOpacity" and the value should be True
        self.assertIn("rtx:raytracing:fractionalCutoutOpacity", renderSettings)
        self.assertTrue(renderSettings["rtx:raytracing:fractionalCutoutOpacity"])

    def _validateOmniPBRMaterial(self, stage, material, mdlShader, previewShader, color, opacity, roughness, metallic):
        """Validate that the OmniPbr Material is setup as expected"""

        # The Material Interface should include a Color3f named "color" that holds the specified value
        shaderInput = material.GetInput("color")
        self.assertTrue(shaderInput)
        self.assertEqual(shaderInput.GetTypeName(), Sdf.ValueTypeNames.Color3f)
        self.assertTrue(Gf.IsClose(shaderInput.Get(), color, 1e-6))
        assertLimitMetadata(
            self,
            shaderInput,
            {
                "uisoftmin": "0, 0, 0",
                "uisoftmax": "1, 1, 1",
            },
            {"soft": {"minimum": Gf.Vec3f(0.0, 0.0, 0.0), "maximum": Gf.Vec3f(1.0, 1.0, 1.0)}},
        )
        self.assertFalse(shaderInput.HasSdrMetadataByKey("uimin"))
        self.assertFalse(shaderInput.HasSdrMetadataByKey("uimax"))
        self.assertNotIn("hard", shaderInput.GetAttr().GetMetadata("limits"))

        # The Material Interface should include a Float named "Opacity" that holds the specified value
        shaderInput = material.GetInput("opacity")
        self.assertTrue(shaderInput)
        self.assertEqual(shaderInput.GetTypeName(), Sdf.ValueTypeNames.Float)
        self.assertAlmostEqual(shaderInput.Get(), opacity)
        assertLimitMetadata(
            self,
            shaderInput,
            {"uimin": "0", "uimax": "1"},
            {"hard": {"minimum": 0.0, "maximum": 1.0}},
        )

        # The Material Interface should include a Float named "Roughness" that holds the specified value
        shaderInput = material.GetInput("roughness")
        self.assertTrue(shaderInput)
        self.assertEqual(shaderInput.GetTypeName(), Sdf.ValueTypeNames.Float)
        self.assertAlmostEqual(shaderInput.Get(), roughness)
        assertLimitMetadata(
            self,
            shaderInput,
            {"uimin": "0", "uimax": "1"},
            {"hard": {"minimum": 0.0, "maximum": 1.0}},
        )

        # The Material Interface should include a Float named "Roughness" that holds the specified value
        shaderInput = material.GetInput("metallic")
        self.assertTrue(shaderInput)
        self.assertEqual(shaderInput.GetTypeName(), Sdf.ValueTypeNames.Float)
        self.assertAlmostEqual(shaderInput.Get(), metallic)
        assertLimitMetadata(
            self,
            shaderInput,
            {"uimin": "0", "uimax": "1"},
            {"hard": {"minimum": 0.0, "maximum": 1.0}},
        )

        # Validate the MDL Shader
        shader = mdlShader

        # The MDL Shader should include a Color3f named "diffuse_color_constant" that has the effective specified value
        shaderInput = shader.GetInput("diffuse_color_constant")
        self.assertTrue(shaderInput)
        self.assertEqual(shaderInput.GetTypeName(), Sdf.ValueTypeNames.Color3f)
        self.assertTrue(Gf.IsClose(computeEffectiveShaderInputValue(shaderInput), color, 1e-6))

        # The MDL Shader should include a Float named "opacity_constant" that has the effective specified value
        shaderInput = shader.GetInput("opacity_constant")
        self.assertTrue(shaderInput)
        self.assertEqual(shaderInput.GetTypeName(), Sdf.ValueTypeNames.Float)
        self.assertAlmostEqual(computeEffectiveShaderInputValue(shaderInput), opacity)

        # The MDL Shader should include a Float named "reflection_roughness_constant" that has the effective specified value
        shaderInput = shader.GetInput("reflection_roughness_constant")
        self.assertTrue(shaderInput)
        self.assertEqual(shaderInput.GetTypeName(), Sdf.ValueTypeNames.Float)
        self.assertAlmostEqual(computeEffectiveShaderInputValue(shaderInput), roughness)

        # The MDL Shader should include a Float named "metallic_constant" that has the effective specified value
        shaderInput = shader.GetInput("metallic_constant")
        self.assertTrue(shaderInput)
        self.assertEqual(shaderInput.GetTypeName(), Sdf.ValueTypeNames.Float)
        self.assertAlmostEqual(computeEffectiveShaderInputValue(shaderInput), metallic)

        # When opacity is not 1.0 the MDL Shader should include a Bool named "enable_opacity" that is True.
        # The Fractional Opacity render setting will also be enabled.
        if opacity < 1.0:

            shaderInput = shader.GetInput("enable_opacity")
            self.assertTrue(shaderInput)
            self.assertEqual(shaderInput.GetTypeName(), Sdf.ValueTypeNames.Bool)
            self.assertTrue(shaderInput.Get())

            self.assertFractionalOpacityEnabled(stage)

        # Validate the default Shader
        shader = previewShader

        # The Shader should include a Color3f named "diffuseColor" that has the effective specified value
        shaderInput = shader.GetInput("diffuseColor")
        self.assertTrue(shaderInput)
        self.assertEqual(shaderInput.GetTypeName(), Sdf.ValueTypeNames.Color3f)
        self.assertTrue(Gf.IsClose(computeEffectiveShaderInputValue(shaderInput), color, 1e-6))

        # The Shader should include a Float named "opacity" that has the effective specified value
        shaderInput = shader.GetInput("opacity")
        self.assertTrue(shaderInput)
        self.assertEqual(shaderInput.GetTypeName(), Sdf.ValueTypeNames.Float)
        self.assertAlmostEqual(computeEffectiveShaderInputValue(shaderInput), opacity)

        # The Shader should include a Float named "roughness" that has the effective specified value
        shaderInput = shader.GetInput("roughness")
        self.assertTrue(shaderInput)
        self.assertEqual(shaderInput.GetTypeName(), Sdf.ValueTypeNames.Float)
        self.assertAlmostEqual(computeEffectiveShaderInputValue(shaderInput), roughness)

        # The Shader should include a Float named "metallic" that has the effective specified value
        shaderInput = shader.GetInput("metallic")
        self.assertTrue(shaderInput)
        self.assertEqual(shaderInput.GetTypeName(), Sdf.ValueTypeNames.Float)
        self.assertAlmostEqual(computeEffectiveShaderInputValue(shaderInput), metallic)

    def _validateOmniGlassMaterial(self, material, mdlShader, previewShader, color, ior, roughness):

        # The Material Interface should include a Color3f named "color" that holds the specified value
        shaderInput = material.GetInput("color")
        self.assertTrue(shaderInput)
        self.assertEqual(shaderInput.GetTypeName(), Sdf.ValueTypeNames.Color3f)
        self.assertTrue(Gf.IsClose(shaderInput.Get(), color, 1e-6))
        assertLimitMetadata(
            self,
            shaderInput,
            {
                "uimin": "0, 0, 0",
                "uimax": "1, 1, 1",
            },
            {"hard": {"minimum": Gf.Vec3f(0.0, 0.0, 0.0), "maximum": Gf.Vec3f(1.0, 1.0, 1.0)}},
        )

        # The Material Interface should include a Float named "IOR" that holds the specified value
        shaderInput = material.GetInput("ior")
        self.assertTrue(shaderInput)
        self.assertEqual(shaderInput.GetTypeName(), Sdf.ValueTypeNames.Float)
        self.assertAlmostEqual(shaderInput.Get(), ior, places=5)
        assertLimitMetadata(
            self,
            shaderInput,
            {
                "uimin": "1",
                "uisoftmax": "4",
            },
            {"hard": {"minimum": 1.0}, "soft": {"maximum": 4.0}},
        )

        # The Material Interface should include a Float named "roughness" that holds the specified value
        shaderInput = material.GetInput("roughness")
        self.assertTrue(shaderInput)
        self.assertEqual(shaderInput.GetTypeName(), Sdf.ValueTypeNames.Float)
        self.assertAlmostEqual(shaderInput.Get(), roughness)
        assertLimitMetadata(
            self,
            shaderInput,
            {"uimin": "0", "uimax": "1"},
            {"hard": {"minimum": 0.0, "maximum": 1.0}},
        )

        # The Material Interface should include a Float named "opacity" that holds the specified value (not connected to the MDL Shader)
        shaderInput = material.GetInput("opacity")
        self.assertTrue(shaderInput)
        self.assertEqual(shaderInput.GetTypeName(), Sdf.ValueTypeNames.Float)
        self.assertAlmostEqual(shaderInput.Get(), 0.2)
        assertLimitMetadata(
            self,
            shaderInput,
            {"uimin": "0", "uimax": "1"},
            {"hard": {"minimum": 0.0, "maximum": 1.0}},
        )

        # Validate the MDL Shader
        shader = mdlShader

        # The MDL Shader should include a Color3f named "glass_color" that has the effective specified value
        shaderInput = shader.GetInput("glass_color")
        self.assertTrue(shaderInput)
        self.assertEqual(shaderInput.GetTypeName(), Sdf.ValueTypeNames.Color3f)
        self.assertTrue(Gf.IsClose(computeEffectiveShaderInputValue(shaderInput), color, 1e-6))

        # The MDL Shader should include a Float named "glass_ior" that has the effective specified value
        shaderInput = shader.GetInput("glass_ior")
        self.assertTrue(shaderInput)
        self.assertEqual(shaderInput.GetTypeName(), Sdf.ValueTypeNames.Float)
        self.assertAlmostEqual(computeEffectiveShaderInputValue(shaderInput), ior, places=5)

        # The MDL Shader should include a Float named "frosting_roughness" that has the effective specified value
        shaderInput = shader.GetInput("frosting_roughness")
        self.assertTrue(shaderInput)
        self.assertEqual(shaderInput.GetTypeName(), Sdf.ValueTypeNames.Float)
        self.assertAlmostEqual(computeEffectiveShaderInputValue(shaderInput), roughness)

        # Validate the default Shader
        shader = previewShader

        # The Shader should include a Color3f named "diffuseColor" that has the effective specified value
        shaderInput = shader.GetInput("diffuseColor")
        self.assertTrue(shaderInput)
        self.assertEqual(shaderInput.GetTypeName(), Sdf.ValueTypeNames.Color3f)
        self.assertTrue(Gf.IsClose(computeEffectiveShaderInputValue(shaderInput), color, 1e-6))

        # The Shader should include a Float named "ior" that has the effective specified value
        shaderInput = shader.GetInput("ior")
        self.assertTrue(shaderInput)
        self.assertEqual(shaderInput.GetTypeName(), Sdf.ValueTypeNames.Float)
        self.assertAlmostEqual(computeEffectiveShaderInputValue(shaderInput), ior, places=5)

        # The Shader should include a Float named "roughness" that has the effective specified value
        shaderInput = shader.GetInput("roughness")
        self.assertTrue(shaderInput)
        self.assertEqual(shaderInput.GetTypeName(), Sdf.ValueTypeNames.Float)
        self.assertAlmostEqual(computeEffectiveShaderInputValue(shaderInput), roughness)
        self.assertTrue(shaderInput.HasConnectedSource())
        source, sourceName, sourceType = shaderInput.GetConnectedSource()
        self.assertEqual(sourceType, UsdShade.AttributeType.Input)
        self.assertEqual(source.GetInput(sourceName), material.GetInput("roughness"))

        # The Shader should include a Float named "opacity" that has a value of 0.2 and is connected to the material interface
        shaderInput = shader.GetInput("opacity")
        self.assertTrue(shaderInput)
        self.assertEqual(shaderInput.GetTypeName(), Sdf.ValueTypeNames.Float)
        self.assertAlmostEqual(computeEffectiveShaderInputValue(shaderInput), 0.2)
        self.assertTrue(shaderInput.HasConnectedSource())
        source, sourceName, sourceType = shaderInput.GetConnectedSource()
        self.assertEqual(sourceType, UsdShade.AttributeType.Input)
        self.assertEqual(source.GetInput(sourceName), material.GetInput("opacity"))

    def _validateMaterial(self, material):
        self.assertTrue(material.GetPrim())
        self.assertTrue(isinstance(material, UsdShade.Material))

    def _validateShader(self, shader, shaderType):
        if shaderType == "OmniPBR":
            self.assertTrue(shader.GetPrim())
            self.assertTrue(isinstance(shader, UsdShade.Shader))
            asset = shader.GetSourceAsset("mdl")
            self.assertEqual(asset, Sdf.AssetPath("OmniPBR.mdl"))
            subAsset = shader.GetSourceAssetSubIdentifier("mdl")
            self.assertEqual(subAsset, "OmniPBR")
        elif shaderType == "OmniGlass":
            self.assertTrue(shader.GetPrim())
            self.assertTrue(isinstance(shader, UsdShade.Shader))
            asset = shader.GetSourceAsset("mdl")
            self.assertEqual(asset, Sdf.AssetPath("OmniGlass.mdl"))
            subAsset = shader.GetSourceAssetSubIdentifier("mdl")
            self.assertEqual(subAsset, "OmniGlass")
        elif shaderType == "UsdPreviewSurface":
            self.assertTrue(shader.GetPrim())
            self.assertTrue(isinstance(shader, UsdShade.Shader))
            shaderId = shader.GetShaderId()
            self.assertEqual(shaderId, "UsdPreviewSurface")
        else:
            self.assertTrue(False, msg=f"Shader validation is not supported for {shaderType}")

    def _validateMdlConnection(self, material, shader, connected=True):
        if connected:
            mdlShaderOutput = shader.GetOutput("out")
            self.assertTrue(mdlShaderOutput.GetAttr().IsDefined())

            surfaceOutput = material.GetSurfaceOutput("mdl")
            self.assertTrue(surfaceOutput.HasConnectedSource())
            surface = surfaceOutput.GetConnectedSource()[0]
            self.assertEqual(surface.GetOutput("out").GetAttr(), mdlShaderOutput.GetAttr())

            displacementOutput = material.GetDisplacementOutput("mdl")
            self.assertTrue(displacementOutput.HasConnectedSource())
            displacement = displacementOutput.GetConnectedSource()[0]
            self.assertEqual(displacement.GetOutput("out").GetAttr(), mdlShaderOutput.GetAttr())

            volumeOutput = material.GetVolumeOutput("mdl")
            self.assertTrue(volumeOutput.HasConnectedSource())
            volume = volumeOutput.GetConnectedSource()[0]
            self.assertEqual(volume.GetOutput("out").GetAttr(), mdlShaderOutput.GetAttr())
        else:
            surface = material.GetSurfaceOutput("mdl")
            self.assertFalse(surface.GetAttr())

            displacement = material.GetDisplacementOutput("mdl")
            self.assertFalse(displacement.GetAttr())

            volume = material.GetVolumeOutput("mdl")
            self.assertFalse(volume.GetAttr())

    def _validatePreviewShaderConnection(self, material, shader):
        surfaceOutput = material.GetSurfaceOutput()
        self.assertTrue(surfaceOutput.HasConnectedSource())
        surface = surfaceOutput.GetConnectedSource()[0]
        self.assertEqual(surface.GetOutput(UsdShade.Tokens.surface).GetAttr(), shader.GetOutput(UsdShade.Tokens.surface).GetAttr())

        displacementOutput = material.GetDisplacementOutput()
        self.assertFalse(displacementOutput.HasConnectedSource())

        volumeOutput = material.GetVolumeOutput()
        self.assertFalse(volumeOutput.HasConnectedSource())
        self.assertFalse(shader.GetOutput(UsdShade.Tokens.volume))

    def testMdlMaterialCreation(self):
        stage = self._createTestStage()
        materialScopePath = stage.GetDefaultPrim().GetPath().AppendChild(UsdUtils.GetMaterialsScopeName())
        materialScope = stage.GetPrimAtPath(materialScopePath)
        cylinder = stage.GetPrimAtPath("/Root/Geometry/Xform/Cylinder")

        material = usdex.core.createMaterial(materialScope, "TestMaterial")
        self._validateMaterial(material)
        shader = usdex.rtx.createMdlShader(material, "TestShader", Sdf.AssetPath("OmniPBR.mdl"), "OmniPBR")
        self._validateShader(shader, "OmniPBR")
        self._validateMdlConnection(material, shader)

        # test creating a new shader on a previously connected connected material
        shader2 = usdex.rtx.createMdlShader(material, "TestShader2", Sdf.AssetPath("OmniPBR.mdl"), "OmniPBR")
        self._validateShader(shader2, "OmniPBR")
        self._validateMdlConnection(material, shader2)

        # test connectMaterialOutputs = False
        material2 = usdex.core.createMaterial(materialScope, "TestMaterial2")
        self._validateMaterial(material2)

        unconnectedShader = usdex.rtx.createMdlShader(material2, "unconnectedShader", Sdf.AssetPath("OmniGlass.mdl"), "OmniGlass", False)
        self._validateShader(unconnectedShader, "OmniGlass")
        self._validateMdlConnection(material2, unconnectedShader, connected=False)

        usdex.core.bindMaterial(cylinder, material)
        self.assertTrue(cylinder.HasAPI(UsdShade.MaterialBindingAPI))

        with usdex.test.ScopedDiagnosticChecker(self, [(Tf.TF_DIAGNOSTIC_WARNING_TYPE, ".*invalid location")]):
            testShader = usdex.rtx.createMdlShader(UsdShade.Material(), "badShader", Sdf.AssetPath("OmniPBR.mdl"), "OmniPBR", False)
        self.assertFalse(testShader.GetPrim())

        expected = MaterialAlgoTest.getExpectedResolveDiagMsgs((1, "OmniGlass.mdl"), (2, "OmniPBR.mdl"))
        with usdex.test.ScopedDiagnosticChecker(self, expected):
            self.assertIsValidUsd(stage, issuePredicates=self.allowedIssuePredicates())

    def testInvalidMdlShaderCreation(self):
        stage = self._createTestStage()
        path = stage.GetDefaultPrim().GetPath().AppendChild(UsdUtils.GetMaterialsScopeName())
        parent = stage.GetPrimAtPath(path)
        name = "Material"

        # Construct valid default arguments
        material = usdex.core.createMaterial(parent, name)
        mdlPath = Sdf.AssetPath("OmniPBR.mdl")
        module = "OmniPBR"

        # An invalid parent will result in an invalid Shader schema being returned
        invalid_parent = UsdShade.Material(stage.GetPrimAtPath("/Root/InvalidPath"))
        with usdex.test.ScopedDiagnosticChecker(self, [(Tf.TF_DIAGNOSTIC_WARNING_TYPE, ".*invalid location")]):
            shader = usdex.rtx.createMdlShader(invalid_parent, name, mdlPath, module)
        self.assertIsInstance(shader, UsdShade.Shader)
        self.assertFalse(shader)

        # An invalid name will result in an invalid Shader schema being returned
        with usdex.test.ScopedDiagnosticChecker(self, [(Tf.TF_DIAGNOSTIC_WARNING_TYPE, ".*invalid location")]):
            shader = usdex.rtx.createMdlShader(material, "", mdlPath, module)
        self.assertIsInstance(shader, UsdShade.Shader)
        self.assertFalse(shader)

        with usdex.test.ScopedDiagnosticChecker(self, [(Tf.TF_DIAGNOSTIC_WARNING_TYPE, ".*invalid location")]):
            shader = usdex.rtx.createMdlShader(material, "1_Material", mdlPath, module)
        self.assertIsInstance(shader, UsdShade.Shader)
        self.assertFalse(shader)

        with usdex.test.ScopedDiagnosticChecker(self, [(Tf.TF_DIAGNOSTIC_WARNING_TYPE, ".*invalid location")]):
            shader = usdex.rtx.createMdlShader(material, "Glass.mdl", mdlPath, module)
        self.assertIsInstance(shader, UsdShade.Shader)
        self.assertFalse(shader)
        self.assertIsValidUsd(stage)

    def testComputeEffectiveSurfaceShader(self):
        stage = self._createTestStage()

        # An un-initialized Material will result in an invalid shader schema being returned
        material = UsdShade.Material()
        shader = usdex.rtx.computeEffectiveMdlSurfaceShader(material)
        self.assertIsInstance(shader, UsdShade.Shader)
        self.assertFalse(shader)
        shader = usdex.core.computeEffectivePreviewSurfaceShader(material)
        self.assertIsInstance(shader, UsdShade.Shader)
        self.assertFalse(shader)

        # An invalid UsdShade.Material will result in an invalid shader schema being returned
        material = UsdShade.Material(stage.GetPrimAtPath("/Root"))
        shader = usdex.rtx.computeEffectiveMdlSurfaceShader(material)
        self.assertIsInstance(shader, UsdShade.Shader)
        self.assertFalse(shader)
        shader = usdex.core.computeEffectivePreviewSurfaceShader(material)
        self.assertIsInstance(shader, UsdShade.Shader)
        self.assertFalse(shader)

        # A Material with no connected shaders will result in an invalid shader schema being returned
        path = stage.GetDefaultPrim().GetPath().AppendChild(UsdUtils.GetMaterialsScopeName())
        parent = stage.GetPrimAtPath(path)
        name = "Material"
        material = usdex.core.createMaterial(parent, name)
        shader = usdex.rtx.computeEffectiveMdlSurfaceShader(material)
        self.assertIsInstance(shader, UsdShade.Shader)
        self.assertFalse(shader)
        shader = usdex.core.computeEffectivePreviewSurfaceShader(material)
        self.assertIsInstance(shader, UsdShade.Shader)
        self.assertFalse(shader)

        # With only the MDL render context connected, that shader will be returned for MDL, but an invalid shader schema being returned for preview
        path = material.GetPrim().GetPath().AppendChild("MdlShader")
        mdlShader = UsdShade.Shader.Define(stage, path)
        output = mdlShader.CreateOutput("out", Sdf.ValueTypeNames.Token)
        material.CreateSurfaceOutput("mdl").ConnectToSource(output)
        shader = usdex.rtx.computeEffectiveMdlSurfaceShader(material)
        self.assertIsInstance(shader, UsdShade.Shader)
        self.assertTrue(shader)
        self.assertEqual(shader.GetPrim(), mdlShader.GetPrim())
        shader = usdex.core.computeEffectivePreviewSurfaceShader(material)
        self.assertIsInstance(shader, UsdShade.Shader)
        self.assertFalse(shader)

        # With both render contexts connected, that associated shader will be returned for each context
        path = material.GetPrim().GetPath().AppendChild("PreviewSurface")
        previewShader = UsdShade.Shader.Define(stage, path)
        output = previewShader.CreateOutput("out", Sdf.ValueTypeNames.Token)
        material.CreateSurfaceOutput().ConnectToSource(output)
        shader = usdex.rtx.computeEffectiveMdlSurfaceShader(material)
        self.assertIsInstance(shader, UsdShade.Shader)
        self.assertTrue(shader)
        self.assertEqual(shader.GetPrim(), mdlShader.GetPrim())
        shader = usdex.core.computeEffectivePreviewSurfaceShader(material)
        self.assertIsInstance(shader, UsdShade.Shader)
        self.assertTrue(shader)
        self.assertEqual(shader.GetPrim(), previewShader.GetPrim())

        # With only the universal render context connected, that shader will be returned for both render contexts
        material.GetSurfaceOutput("mdl").GetAttr().ClearConnections()
        shader = usdex.rtx.computeEffectiveMdlSurfaceShader(material)
        self.assertIsInstance(shader, UsdShade.Shader)
        self.assertTrue(shader)
        self.assertEqual(shader.GetPrim(), previewShader.GetPrim())
        shader = usdex.core.computeEffectivePreviewSurfaceShader(material)
        self.assertIsInstance(shader, UsdShade.Shader)
        self.assertTrue(shader)
        self.assertEqual(shader.GetPrim(), previewShader.GetPrim())

    def testMaterialDefinition(self):
        stage = self._createTestStage()
        materialScopePath = stage.GetDefaultPrim().GetPath().AppendChild(UsdUtils.GetMaterialsScopeName())
        materialScope = stage.GetPrimAtPath(materialScopePath)
        mdlShaderName = "MDLShader"
        usdShaderName = "PreviewSurface"

        badStage = None
        badPrim = Usd.Prim()

        red = usdex.core.sRgbToLinear(Gf.Vec3f(0.8, 0.1, 0.1))
        green = usdex.core.sRgbToLinear(Gf.Vec3f(0.1, 0.8, 0.1))
        blue = usdex.core.sRgbToLinear(Gf.Vec3f(0.1, 0.1, 0.8))

        # OmniPBR test stage overload
        materialPath = materialScopePath.AppendChild("TestMaterial")
        mdlShaderPath = materialPath.AppendChild(mdlShaderName)
        previewShaderPath = materialPath.AppendChild(usdShaderName)
        material = usdex.rtx.definePbrMaterial(stage, materialPath, red)
        mdlShader = UsdShade.Shader(stage.GetPrimAtPath(mdlShaderPath))
        previewShader = UsdShade.Shader(stage.GetPrimAtPath(previewShaderPath))
        self._validateMaterial(material)
        self._validateShader(mdlShader, "OmniPBR")
        self._validateShader(previewShader, "UsdPreviewSurface")
        self._validateMdlConnection(material, mdlShader)
        self._validatePreviewShaderConnection(material, previewShader)
        self._validateOmniPBRMaterial(stage, material, mdlShader, previewShader, red, 1.0, 0.5, 0.0)

        # OmniPBR test prim overload
        materialPath = materialScopePath.AppendChild("TestMaterial2")
        mdlShaderPath = materialPath.AppendChild(mdlShaderName)
        previewShaderPath = materialPath.AppendChild(usdShaderName)
        material = usdex.rtx.definePbrMaterial(materialScope, "TestMaterial2", blue, 0.2, 0.2, 0.8)
        mdlShader = UsdShade.Shader(stage.GetPrimAtPath(mdlShaderPath))
        previewShader = UsdShade.Shader(stage.GetPrimAtPath(previewShaderPath))
        self._validateMaterial(material)
        self._validateShader(mdlShader, "OmniPBR")
        self._validateShader(previewShader, "UsdPreviewSurface")
        self._validateMdlConnection(material, mdlShader)
        self._validatePreviewShaderConnection(material, previewShader)
        self._validateOmniPBRMaterial(stage, material, mdlShader, previewShader, blue, 0.2, 0.2, 0.8)

        # OmniGlass test stage overload
        materialPath = materialScopePath.AppendChild("TestGlassMaterial")
        mdlShaderPath = materialPath.AppendChild(mdlShaderName)
        previewShaderPath = materialPath.AppendChild(usdShaderName)
        material = usdex.rtx.defineGlassMaterial(stage, materialPath, green)
        mdlShader = UsdShade.Shader(stage.GetPrimAtPath(mdlShaderPath))
        previewShader = UsdShade.Shader(stage.GetPrimAtPath(previewShaderPath))
        self._validateMaterial(material)
        self._validateShader(mdlShader, "OmniGlass")
        self._validateShader(previewShader, "UsdPreviewSurface")
        self._validateMdlConnection(material, mdlShader)
        self._validatePreviewShaderConnection(material, previewShader)
        self._validateOmniGlassMaterial(material, mdlShader, previewShader, green, 1.491, 0.02)

        # OmniGlass test prim overload
        materialPath = materialScopePath.AppendChild("TestGlassMaterial2")
        mdlShaderPath = materialPath.AppendChild(mdlShaderName)
        previewShaderPath = materialPath.AppendChild(usdShaderName)
        material = usdex.rtx.defineGlassMaterial(materialScope, "TestGlassMaterial2", blue, 2.2, 0.33)
        mdlShader = UsdShade.Shader(stage.GetPrimAtPath(mdlShaderPath))
        previewShader = UsdShade.Shader(stage.GetPrimAtPath(previewShaderPath))
        self._validateMaterial(material)
        self._validateShader(mdlShader, "OmniGlass")
        self._validateShader(previewShader, "UsdPreviewSurface")
        self._validateMdlConnection(material, mdlShader)
        self._validatePreviewShaderConnection(material, previewShader)
        self._validateOmniGlassMaterial(material, mdlShader, previewShader, blue, 2.2, 0.33)

        # test bad stage
        materialPath = materialScopePath.AppendChild("badMaterial")
        mdlShaderPath = materialPath.AppendChild(mdlShaderName)
        previewShaderPath = materialPath.AppendChild(usdShaderName)
        with usdex.test.ScopedDiagnosticChecker(self, [(Tf.TF_DIAGNOSTIC_RUNTIME_ERROR_TYPE, ".*invalid location")]):
            material = usdex.rtx.definePbrMaterial(badStage, materialPath, red)
        mdlShader = UsdShade.Shader(stage.GetPrimAtPath(mdlShaderPath))
        previewShader = UsdShade.Shader(stage.GetPrimAtPath(previewShaderPath))
        self.assertFalse(material)
        self.assertFalse(mdlShader)
        self.assertFalse(previewShader)

        materialPath = materialScopePath.AppendChild("badGlassMaterial")
        mdlShaderPath = materialPath.AppendChild(mdlShaderName)
        previewShaderPath = materialPath.AppendChild(usdShaderName)
        with usdex.test.ScopedDiagnosticChecker(self, [(Tf.TF_DIAGNOSTIC_RUNTIME_ERROR_TYPE, ".*invalid location")]):
            material = usdex.rtx.defineGlassMaterial(badStage, materialPath, green)
        mdlShader = UsdShade.Shader(stage.GetPrimAtPath(mdlShaderPath))
        previewShader = UsdShade.Shader(stage.GetPrimAtPath(previewShaderPath))
        self.assertFalse(material)
        self.assertFalse(mdlShader)
        self.assertFalse(previewShader)

        # test bad prim
        materialPath = materialScopePath.AppendChild("badMaterial3")
        mdlShaderPath = materialPath.AppendChild(mdlShaderName)
        previewShaderPath = materialPath.AppendChild(usdShaderName)
        with usdex.test.ScopedDiagnosticChecker(self, [(Tf.TF_DIAGNOSTIC_RUNTIME_ERROR_TYPE, ".*invalid location")]):
            material = usdex.rtx.definePbrMaterial(badPrim, "badMaterial3", red)
        mdlShader = UsdShade.Shader(stage.GetPrimAtPath(mdlShaderPath))
        previewShader = UsdShade.Shader(stage.GetPrimAtPath(previewShaderPath))
        self.assertFalse(material)
        self.assertFalse(mdlShader)
        self.assertFalse(previewShader)

        materialPath = materialScopePath.AppendChild("badGlassMaterial2")
        mdlShaderPath = materialPath.AppendChild(mdlShaderName)
        previewShaderPath = materialPath.AppendChild(usdShaderName)
        with usdex.test.ScopedDiagnosticChecker(self, [(Tf.TF_DIAGNOSTIC_RUNTIME_ERROR_TYPE, ".*invalid location")]):
            material = usdex.rtx.defineGlassMaterial(badPrim, "badGlassMaterial2", green)
        mdlShader = UsdShade.Shader(stage.GetPrimAtPath(mdlShaderPath))
        previewShader = UsdShade.Shader(stage.GetPrimAtPath(previewShaderPath))
        self.assertFalse(material)
        self.assertFalse(mdlShader)
        self.assertFalse(previewShader)

        expected = MaterialAlgoTest.getExpectedResolveDiagMsgs((2, "OmniGlass.mdl"), (2, "OmniPBR.mdl"))
        with usdex.test.ScopedDiagnosticChecker(self, expected):
            self.assertIsValidUsd(stage, issuePredicates=self.allowedIssuePredicates())

    def testTexturedMaterialDefinition(self):
        stage = self._createTestStage()
        materialScopePath = stage.GetDefaultPrim().GetPath().AppendChild(UsdUtils.GetMaterialsScopeName())
        cylinder = stage.GetPrimAtPath("/Root/Geometry/Xform/Cylinder")
        plane = stage.GetPrimAtPath("/Root/Geometry/Xform/Plane")
        mdlShaderName = "MDLShader"
        usdShaderName = "PreviewSurface"
        colorTexture = self.tmpFile(name="BaseColor", ext="png")
        colorTexture2 = self.tmpFile(name="BaseColor", ext="png")
        normalTexture = self.tmpFile(name="N", ext="png")
        normalTexture2 = self.tmpFile(name="N", ext="png")
        opacityTexture = self.tmpFile(name="Opacity", ext="png")
        opacityTexture2 = "invalid"
        ormTexture = self.tmpFile(name="OMR", ext="png")
        ormTexture2 = self.tmpFile(name="OMR", ext="png")
        roughnessTexture = self.tmpFile(name="R", ext="png")
        roughnessTexture2 = self.tmpFile(name="R", ext="png")
        metallicTexture = self.tmpFile(name="M", ext="png")
        metallicTexture2 = self.tmpFile(name="M", ext="png")
        emissiveTexture = self.tmpFile(name="EmissiveColor", ext="png")
        emissiveTexture2 = self.tmpFile(name="EmissiveColor", ext="png")

        red = usdex.core.sRgbToLinear(Gf.Vec3f(0.8, 0.1, 0.1))

        # OmniPBR test stage overload
        materialPath = materialScopePath.AppendChild("ORM_Material")
        mdlShaderPath = materialPath.AppendChild(mdlShaderName)
        previewShaderPath = materialPath.AppendChild(usdShaderName)
        opacity = 1.0
        roughness = 0.77
        metallic = 0.33
        material = usdex.rtx.definePbrMaterial(stage, materialPath, color=red, roughness=roughness, metallic=metallic)
        usdex.core.bindMaterial(cylinder, material)
        usdex.core.bindMaterial(plane, material)
        mdlShader = UsdShade.Shader(stage.GetPrimAtPath(mdlShaderPath))
        previewShader = UsdShade.Shader(stage.GetPrimAtPath(previewShaderPath))
        self._validateMaterial(material)
        self._validateShader(mdlShader, "OmniPBR")
        self._validateShader(previewShader, "UsdPreviewSurface")
        self._validateMdlConnection(material, mdlShader)
        self._validatePreviewShaderConnection(material, previewShader)
        self._validateOmniPBRMaterial(stage, material, mdlShader, previewShader, red, 1.0, roughness, metallic)

        # Color
        def checkColorTexture(matPrim, tex, color, fallback=None, diffLayer=False):
            self.assertTrue(usdex.rtx.addColorTextureToPbrMaterial(matPrim, tex))
            # Check that "color" was removed if the texture was applied with the same edit target
            if diffLayer:
                self.assertTrue(matPrim.GetInput("color"))
            else:
                self.assertFalse(matPrim.GetInput("color"))
            # Check that many other inputs were modified and set
            primStShader = UsdShade.Shader(stage.GetPrimAtPath(materialPath.AppendChild("TexCoordReader")))
            self.assertTrue(isinstance(primStShader, UsdShade.Shader))
            colorTexShader = UsdShade.Shader(stage.GetPrimAtPath(materialPath.AppendChild("ColorTexture")))
            self.assertTrue(isinstance(colorTexShader, UsdShade.Shader))
            self.assertEqual(computeEffectiveShaderInputValue(matPrim.GetInput("ColorTexture")).path, tex)
            self.assertEqual(matPrim.GetInput("ColorTexture").GetAttr().GetColorSpace(), "auto")
            self.assertEqual(computeEffectiveShaderInputValue(mdlShader.GetInput("diffuse_color_constant")), color)
            self.assertEqual(computeEffectiveShaderInputValue(mdlShader.GetInput("diffuse_texture")).path, tex)
            self.assertTrue(mdlShader.GetInput("diffuse_texture").HasConnectedSource())
            fallback = color if fallback is None else fallback
            self.assertEqual(
                computeEffectiveShaderInputValue(colorTexShader.GetInput("fallback")), Gf.Vec4f(fallback[0], fallback[1], fallback[2], 1.0)
            )
            self.assertTrue(colorTexShader.GetInput("file").HasConnectedSource())
            source, sourceName, sourceType = colorTexShader.GetInput("file").GetConnectedSource()
            self.assertEqual(sourceType, UsdShade.AttributeType.Input)
            self.assertEqual(source.GetInput(sourceName), matPrim.GetInput("ColorTexture"))
            self.assertEqual(computeEffectiveShaderInputValue(colorTexShader.GetInput("sourceColorSpace")), "auto")
            self.assertTrue(previewShader.GetInput("diffuseColor").HasConnectedSource())

        checkColorTexture(material, colorTexture2, red)
        checkColorTexture(material, colorTexture, red)

        # Normal
        def checkNormalTexture(matPrim, tex):
            self.assertTrue(usdex.rtx.addNormalTextureToPbrMaterial(matPrim, tex))
            normalTexShader = UsdShade.Shader(stage.GetPrimAtPath(materialPath.AppendChild("NormalTexture")))
            self.assertTrue(isinstance(normalTexShader, UsdShade.Shader))
            self.assertEqual(computeEffectiveShaderInputValue(matPrim.GetInput("NormalTexture")).path, tex)
            self.assertEqual(matPrim.GetInput("NormalTexture").GetAttr().GetColorSpace(), "raw")
            self.assertEqual(computeEffectiveShaderInputValue(mdlShader.GetInput("normalmap_texture")).path, tex)
            self.assertTrue(mdlShader.GetInput("normalmap_texture").HasConnectedSource())
            self.assertEqual(computeEffectiveShaderInputValue(normalTexShader.GetInput("fallback")), Gf.Vec4f(0.0, 0.0, 1.0, 1.0))
            self.assertTrue(normalTexShader.GetInput("file").HasConnectedSource())
            source, sourceName, sourceType = normalTexShader.GetInput("file").GetConnectedSource()
            self.assertEqual(sourceType, UsdShade.AttributeType.Input)
            self.assertEqual(source.GetInput(sourceName), matPrim.GetInput("NormalTexture"))
            self.assertEqual(computeEffectiveShaderInputValue(normalTexShader.GetInput("sourceColorSpace")), "raw")
            self.assertTrue(previewShader.GetInput("normal").HasConnectedSource())

        checkNormalTexture(material, normalTexture2)
        checkNormalTexture(material, normalTexture)

        # ORM
        def checkOrmTexture(matPrim, tex, r, m, fallback=None, diffLayer=False):
            self.assertTrue(usdex.rtx.addOrmTextureToPbrMaterial(matPrim, tex))
            if diffLayer:
                self.assertTrue(matPrim.GetInput("roughness"))
                self.assertTrue(matPrim.GetInput("metallic"))
            else:
                self.assertFalse(matPrim.GetInput("roughness"))
                self.assertFalse(matPrim.GetInput("metallic"))
            ormTexShader = UsdShade.Shader(stage.GetPrimAtPath(materialPath.AppendChild("ORMTexture")))
            self.assertTrue(isinstance(ormTexShader, UsdShade.Shader))
            self.assertEqual(computeEffectiveShaderInputValue(matPrim.GetInput("ORMTexture")).path, tex)
            self.assertEqual(matPrim.GetInput("ORMTexture").GetAttr().GetColorSpace(), "raw")
            self.assertEqual(computeEffectiveShaderInputValue(mdlShader.GetInput("ORM_texture")).path, tex)
            self.assertTrue(mdlShader.GetInput("ORM_texture").HasConnectedSource())
            self.assertAlmostEqual(computeEffectiveShaderInputValue(mdlShader.GetInput("reflection_roughness_texture_influence")), 1.0)
            self.assertAlmostEqual(computeEffectiveShaderInputValue(mdlShader.GetInput("metallic_texture_influence")), 1.0)
            self.assertAlmostEqual(computeEffectiveShaderInputValue(mdlShader.GetInput("reflection_roughness_constant")), r)
            self.assertAlmostEqual(computeEffectiveShaderInputValue(mdlShader.GetInput("metallic_constant")), m)
            fallback = Gf.Vec4f(1, r, m, 1) if fallback is None else fallback
            self.assertEqual(computeEffectiveShaderInputValue(ormTexShader.GetInput("fallback")), fallback)
            self.assertTrue(ormTexShader.GetInput("file").HasConnectedSource())
            source, sourceName, sourceType = ormTexShader.GetInput("file").GetConnectedSource()
            self.assertEqual(sourceType, UsdShade.AttributeType.Input)
            self.assertEqual(source.GetInput(sourceName), matPrim.GetInput("ORMTexture"))
            self.assertEqual(computeEffectiveShaderInputValue(ormTexShader.GetInput("sourceColorSpace")), "raw")
            self.assertTrue(previewShader.GetInput("roughness").HasConnectedSource())
            self.assertTrue(previewShader.GetInput("metallic").HasConnectedSource())

        checkOrmTexture(material, ormTexture2, roughness, metallic)
        checkOrmTexture(material, ormTexture, roughness, metallic)

        # Make a new material to test R & M separately
        materialPath = materialScopePath.AppendChild("RM_Material")
        mdlShaderPath = materialPath.AppendChild(mdlShaderName)
        previewShaderPath = materialPath.AppendChild(usdShaderName)
        material = usdex.rtx.definePbrMaterial(stage, materialPath, color=red, roughness=roughness, metallic=metallic)
        usdex.core.bindMaterial(cylinder, material)
        usdex.core.bindMaterial(plane, material)
        mdlShader = UsdShade.Shader(stage.GetPrimAtPath(mdlShaderPath))
        previewShader = UsdShade.Shader(stage.GetPrimAtPath(previewShaderPath))

        # Color & Normal
        checkColorTexture(material, colorTexture, red)
        checkNormalTexture(material, normalTexture)

        # Add and check roughness
        def checkRoughnessTexture(matPrim, tex, r, fallback=None, diffLayer=False):
            self.assertTrue(usdex.rtx.addRoughnessTextureToPbrMaterial(matPrim, tex))
            if diffLayer:
                self.assertTrue(matPrim.GetInput("roughness"))
            else:
                self.assertFalse(matPrim.GetInput("roughness"))
            roughnessTexShader = UsdShade.Shader(stage.GetPrimAtPath(materialPath.AppendChild("RoughnessTexture")))
            self.assertTrue(isinstance(roughnessTexShader, UsdShade.Shader))
            self.assertEqual(computeEffectiveShaderInputValue(matPrim.GetInput("RoughnessTexture")).path, tex)
            self.assertEqual(matPrim.GetInput("RoughnessTexture").GetAttr().GetColorSpace(), "raw")
            self.assertEqual(computeEffectiveShaderInputValue(mdlShader.GetInput("reflectionroughness_texture")).path, tex)
            self.assertTrue(mdlShader.GetInput("reflectionroughness_texture").HasConnectedSource())
            self.assertAlmostEqual(computeEffectiveShaderInputValue(mdlShader.GetInput("reflection_roughness_texture_influence")), 1.0)
            self.assertAlmostEqual(computeEffectiveShaderInputValue(mdlShader.GetInput("reflection_roughness_constant")), r)
            fallback = r if fallback is None else fallback
            self.assertAlmostEqual(computeEffectiveShaderInputValue(roughnessTexShader.GetInput("fallback"))[0], fallback)
            self.assertTrue(roughnessTexShader.GetInput("file").HasConnectedSource())
            source, sourceName, sourceType = roughnessTexShader.GetInput("file").GetConnectedSource()
            self.assertEqual(sourceType, UsdShade.AttributeType.Input)
            self.assertEqual(source.GetInput(sourceName), matPrim.GetInput("RoughnessTexture"))
            self.assertEqual(computeEffectiveShaderInputValue(roughnessTexShader.GetInput("sourceColorSpace")), "raw")
            self.assertTrue(previewShader.GetInput("roughness").HasConnectedSource())

        checkRoughnessTexture(material, roughnessTexture2, roughness)
        checkRoughnessTexture(material, roughnessTexture, roughness)

        # Add and check metallic
        def checkMetallicTexture(matPrim, tex, m, fallback=None, diffLayer=False):
            self.assertTrue(usdex.rtx.addMetallicTextureToPbrMaterial(matPrim, tex))
            # Check that "Metallic" was removed if the texture was applied with the same edit target
            if diffLayer:
                self.assertTrue(matPrim.GetInput("metallic"))
            else:
                self.assertFalse(matPrim.GetInput("metallic"))
            metallicTexShader = UsdShade.Shader(stage.GetPrimAtPath(materialPath.AppendChild("MetallicTexture")))
            self.assertTrue(isinstance(metallicTexShader, UsdShade.Shader))
            self.assertEqual(computeEffectiveShaderInputValue(matPrim.GetInput("MetallicTexture")).path, tex)
            self.assertEqual(matPrim.GetInput("MetallicTexture").GetAttr().GetColorSpace(), "raw")
            self.assertEqual(computeEffectiveShaderInputValue(mdlShader.GetInput("metallic_texture")).path, tex)
            self.assertTrue(mdlShader.GetInput("metallic_texture").HasConnectedSource())
            self.assertAlmostEqual(computeEffectiveShaderInputValue(mdlShader.GetInput("metallic_texture_influence")), 1.0)
            self.assertAlmostEqual(computeEffectiveShaderInputValue(mdlShader.GetInput("metallic_constant")), m)
            fallback = m if fallback is None else fallback
            self.assertAlmostEqual(computeEffectiveShaderInputValue(metallicTexShader.GetInput("fallback"))[0], fallback)
            self.assertTrue(metallicTexShader.GetInput("file").HasConnectedSource())
            source, sourceName, sourceType = metallicTexShader.GetInput("file").GetConnectedSource()
            self.assertEqual(sourceType, UsdShade.AttributeType.Input)
            self.assertEqual(source.GetInput(sourceName), matPrim.GetInput("MetallicTexture"))
            self.assertEqual(computeEffectiveShaderInputValue(metallicTexShader.GetInput("sourceColorSpace")), "raw")
            self.assertTrue(previewShader.GetInput("metallic").HasConnectedSource())

        checkMetallicTexture(material, metallicTexture2, metallic)
        checkMetallicTexture(material, metallicTexture, metallic)

        # Add and check opacity
        def checkOpacityTexture(matPrim, tex, o, fallback=None, diffLayer=False):
            self.assertTrue(usdex.rtx.addOpacityTextureToPbrMaterial(matPrim, tex))
            if diffLayer:
                self.assertTrue(matPrim.GetInput("opacity"))
            else:
                self.assertFalse(matPrim.GetInput("opacity"))
            opacityTexShader = UsdShade.Shader(stage.GetPrimAtPath(materialPath.AppendChild("OpacityTexture")))
            self.assertTrue(isinstance(opacityTexShader, UsdShade.Shader))
            self.assertEqual(computeEffectiveShaderInputValue(matPrim.GetInput("OpacityTexture")).path, tex)
            self.assertEqual(matPrim.GetInput("OpacityTexture").GetAttr().GetColorSpace(), "raw")
            self.assertEqual(computeEffectiveShaderInputValue(mdlShader.GetInput("opacity_texture")).path, tex)
            self.assertTrue(mdlShader.GetInput("opacity_texture").HasConnectedSource())

            # Opacity threshold on a PBR greater than 0 (float epsilon) otherwise cutout textures don't work properly
            shaderInput = mdlShader.GetInput("opacity_threshold")
            self.assertTrue(shaderInput)
            self.assertEqual(shaderInput.GetTypeName(), Sdf.ValueTypeNames.Float)
            self.assertGreater(computeEffectiveShaderInputValue(shaderInput), 0)

            self.assertEqual(computeEffectiveShaderInputValue(mdlShader.GetInput("enable_opacity_texture")), True)
            self.assertAlmostEqual(computeEffectiveShaderInputValue(mdlShader.GetInput("opacity_constant")), o)
            fallback = o if fallback is None else fallback
            self.assertAlmostEqual(computeEffectiveShaderInputValue(opacityTexShader.GetInput("fallback"))[0], fallback)
            self.assertTrue(opacityTexShader.GetInput("file").HasConnectedSource())
            source, sourceName, sourceType = opacityTexShader.GetInput("file").GetConnectedSource()
            self.assertEqual(sourceType, UsdShade.AttributeType.Input)
            self.assertEqual(source.GetInput(sourceName), matPrim.GetInput("OpacityTexture"))
            self.assertEqual(computeEffectiveShaderInputValue(opacityTexShader.GetInput("sourceColorSpace")), "raw")
            self.assertTrue(previewShader.GetInput("opacity").HasConnectedSource())

            # IOR on a PBR should be 1.0 otherwise there's excess color rather than transparency
            shaderInput = previewShader.GetInput("ior")
            self.assertTrue(shaderInput)
            self.assertEqual(shaderInput.GetTypeName(), Sdf.ValueTypeNames.Float)
            self.assertAlmostEqual(computeEffectiveShaderInputValue(shaderInput), 1.0)

            # Opacity threshold on a PBR greater than 0 (float epsilon) otherwise cutout textures don't work properly
            shaderInput = previewShader.GetInput("opacityThreshold")
            self.assertTrue(shaderInput)
            self.assertEqual(shaderInput.GetTypeName(), Sdf.ValueTypeNames.Float)
            self.assertGreater(computeEffectiveShaderInputValue(shaderInput), 0)

        checkOpacityTexture(material, opacityTexture2, opacity)
        # The second time there'll be no fallback color to read from the material input
        checkOpacityTexture(material, opacityTexture, opacity, fallback=1.0)

        # Add and check emissive color
        def checkEmissiveColor(matPrim):
            emissive_color = Gf.Vec3f(1.0, 1.0, 0.0)
            default_emissive_intensity = 1000.0
            self.assertTrue(usdex.rtx.addEmissiveColorToPbrMaterial(matPrim, emissive_color))
            self.assertEqual(computeEffectiveShaderInputValue(matPrim.GetInput("emissiveEnable")), True)
            self.assertEqual(computeEffectiveShaderInputValue(matPrim.GetInput("emissiveColor")), emissive_color)
            self.assertEqual(computeEffectiveShaderInputValue(matPrim.GetInput("emissiveIntensity")), default_emissive_intensity)
            assertLimitMetadata(
                self,
                matPrim.GetInput("emissiveColor"),
                {"uimin": "0, 0, 0", "uimax": "1, 1, 1"},
                {"hard": {"minimum": Gf.Vec3f(0.0, 0.0, 0.0), "maximum": Gf.Vec3f(1.0, 1.0, 1.0)}},
            )
            self.assertFalse(matPrim.GetInput("emissiveEnable").HasSdrMetadataByKey("default"))
            assertLimitMetadata(
                self,
                matPrim.GetInput("emissiveIntensity"),
                {"uimin": "0", "uisoftmax": "1000"},
                {"hard": {"minimum": 0.0}, "soft": {"maximum": 1000.0}},
            )

            emissive_intensity = 3000.0
            self.assertTrue(usdex.rtx.addEmissiveColorToPbrMaterial(matPrim, emissive_color, emissive_intensity))
            self.assertEqual(computeEffectiveShaderInputValue(matPrim.GetInput("emissiveEnable")), True)
            self.assertEqual(computeEffectiveShaderInputValue(matPrim.GetInput("emissiveColor")), emissive_color)
            self.assertEqual(computeEffectiveShaderInputValue(matPrim.GetInput("emissiveIntensity")), emissive_intensity)

        def checkInvalidEmissiveColor(matPrim):
            # Invalid emissive color
            emissive_color = Gf.Vec3f(-1.0, 1.0, 0.0)
            emissive_intensity = 100.0
            with usdex.test.ScopedDiagnosticChecker(
                self, [(Tf.TF_DIAGNOSTIC_RUNTIME_ERROR_TYPE, r".*Color value .* is invalid: each component must be at least 0\.0\.")]
            ):
                result = usdex.rtx.addEmissiveColorToPbrMaterial(matPrim, emissive_color, emissive_intensity)
            self.assertFalse(result)

            # Invalid emissive color (component above the hard maximum)
            emissive_color = Gf.Vec3f(1.1, 1.0, 0.0)
            with usdex.test.ScopedDiagnosticChecker(
                self, [(Tf.TF_DIAGNOSTIC_RUNTIME_ERROR_TYPE, ".*Color value .* is invalid: each component must be at most 1.0.")]
            ):
                result = usdex.rtx.addEmissiveColorToPbrMaterial(matPrim, emissive_color, emissive_intensity)
            self.assertFalse(result)

            # Invalid emissive intensity
            emissive_color = Gf.Vec3f(1.0, 1.0, 0.0)
            emissive_intensity = -1.0
            with usdex.test.ScopedDiagnosticChecker(
                self, [(Tf.TF_DIAGNOSTIC_RUNTIME_ERROR_TYPE, r".*Intensity value .* is invalid: must be at least 0.0 \(no upper bound\).")]
            ):
                result = usdex.rtx.addEmissiveColorToPbrMaterial(matPrim, emissive_color, emissive_intensity)
            self.assertFalse(result)

        # Add and check emissive texture
        def checkEmissiveTexture(matPrim, tex, e, intensity=1000.0, fallback=None, diffLayer=False):
            default_intensity = 1000.0
            if intensity != default_intensity:
                self.assertTrue(usdex.rtx.addEmissiveTextureToPbrMaterial(matPrim, tex, intensity))
            else:
                self.assertTrue(usdex.rtx.addEmissiveTextureToPbrMaterial(matPrim, tex))

            if diffLayer:
                self.assertTrue(matPrim.GetInput("emissiveColor"))
            else:
                self.assertFalse(matPrim.GetInput("emissiveColor"))
            # Check that many other inputs were modified and set
            primStShader = UsdShade.Shader(stage.GetPrimAtPath(materialPath.AppendChild("TexCoordReader")))
            self.assertTrue(isinstance(primStShader, UsdShade.Shader))
            emissiveTexShader = UsdShade.Shader(stage.GetPrimAtPath(materialPath.AppendChild("EmissiveTexture")))
            self.assertTrue(isinstance(emissiveTexShader, UsdShade.Shader))
            self.assertEqual(computeEffectiveShaderInputValue(matPrim.GetInput("EmissiveTexture")).path, tex)
            self.assertEqual(matPrim.GetInput("EmissiveTexture").GetAttr().GetColorSpace(), "auto")
            self.assertEqual(computeEffectiveShaderInputValue(mdlShader.GetInput("emissive_color")), e)
            self.assertEqual(computeEffectiveShaderInputValue(mdlShader.GetInput("enable_emission")), True)
            self.assertEqual(computeEffectiveShaderInputValue(mdlShader.GetInput("emissive_intensity")), intensity)
            self.assertEqual(computeEffectiveShaderInputValue(mdlShader.GetInput("emissive_color_texture")).path, tex)
            self.assertTrue(mdlShader.GetInput("emissive_color_texture").HasConnectedSource())
            fallback = e if fallback is None else fallback
            self.assertEqual(
                computeEffectiveShaderInputValue(emissiveTexShader.GetInput("fallback")), Gf.Vec4f(fallback[0], fallback[1], fallback[2], 1.0)
            )
            self.assertTrue(emissiveTexShader.GetInput("file").HasConnectedSource())
            source, sourceName, sourceType = emissiveTexShader.GetInput("file").GetConnectedSource()
            self.assertEqual(sourceType, UsdShade.AttributeType.Input)
            self.assertEqual(source.GetInput(sourceName), matPrim.GetInput("EmissiveTexture"))
            self.assertEqual(computeEffectiveShaderInputValue(emissiveTexShader.GetInput("sourceColorSpace")), "auto")
            self.assertTrue(previewShader.GetInput("emissiveColor").HasConnectedSource())

        def checkInvalidEmissiveTexture(tex):
            # Invalid material
            material = UsdShade.Material()
            with usdex.test.ScopedDiagnosticChecker(self, [(Tf.TF_DIAGNOSTIC_WARNING_TYPE, ".*UsdShadeMaterial .* is not a valid material.*")]):
                result = usdex.rtx.addEmissiveTextureToPbrMaterial(material, tex)
            self.assertFalse(result)

            # Materials that do not have UsdShadePreviewSurface assigned
            empty_material = UsdShade.Material.Define(stage, materialScopePath.AppendChild("empty_material"))
            with usdex.test.ScopedDiagnosticChecker(
                self, [(Tf.TF_DIAGNOSTIC_WARNING_TYPE, ".*UsdShadeMaterial .* does not have a valid USD Preview Surface Shader.*")]
            ):
                result = usdex.rtx.addEmissiveTextureToPbrMaterial(empty_material, tex)
            self.assertFalse(result)

        emissive_color = Gf.Vec3f(1.0, 1.0, 0.0)
        checkEmissiveColor(material)
        checkEmissiveTexture(material, emissiveTexture2, emissive_color)
        checkEmissiveTexture(material, emissiveTexture, emissive_color, intensity=3000.0)
        # Invalid emissive color
        checkInvalidEmissiveColor(material)
        # Invalid emissive texture
        checkInvalidEmissiveTexture(emissiveTexture)

        # OmniGlass does not support the OmniPBR emissive color inputs.
        glassMaterial = usdex.rtx.defineGlassMaterial(stage, materialScopePath.AppendChild("EmissiveOnGlass"), color=Gf.Vec3f(0.2))
        with usdex.test.ScopedDiagnosticChecker(
            self, [(Tf.TF_DIAGNOSTIC_WARNING_TYPE, ".*does not have a valid OmniPBR MDL Shader.*correct source asset <OmniPBR.mdl>.*OmniGlass.mdl.*")]
        ):
            self.assertFalse(usdex.rtx.addEmissiveColorToPbrMaterial(glassMaterial, emissive_color))
        self.assertFalse(glassMaterial.GetInput("emissiveColor"))
        self.assertFalse(glassMaterial.GetInput("emissiveEnable"))
        self.assertFalse(glassMaterial.GetInput("emissiveIntensity"))

        # Make a new material to mess with from the session layer (not unlike a .live layer)
        materialPath = materialScopePath.AppendChild("RootLayer_Material")
        mdlShaderPath = materialPath.AppendChild(mdlShaderName)
        previewShaderPath = materialPath.AppendChild(usdShaderName)
        material = usdex.rtx.definePbrMaterial(stage, materialPath, color=red, roughness=roughness, metallic=metallic)
        checkEmissiveColor(material)
        usdex.core.bindMaterial(cylinder, material)
        usdex.core.bindMaterial(plane, material)
        mdlShader = UsdShade.Shader(stage.GetPrimAtPath(mdlShaderPath))
        previewShader = UsdShade.Shader(stage.GetPrimAtPath(previewShaderPath))

        stage.SetEditTarget(Usd.EditTarget(stage.GetSessionLayer()))
        with usdex.test.ScopedDiagnosticChecker(self, [(Tf.TF_DIAGNOSTIC_WARNING_TYPE, ".*doesn't exist in the current edit target layer")] * 7):
            checkColorTexture(material, colorTexture, red, diffLayer=True)
            checkNormalTexture(material, normalTexture)
            checkOrmTexture(material, ormTexture, roughness, metallic, diffLayer=True)
            # Setting roughness and metallic after ORM is problematic and not a real use case, so the fallback will be zeroed out
            checkRoughnessTexture(material, roughnessTexture, roughness, fallback=0.0, diffLayer=True)
            checkMetallicTexture(material, metallicTexture, metallic, fallback=0.0, diffLayer=True)
            checkOpacityTexture(material, opacityTexture, opacity, diffLayer=True)
            checkEmissiveTexture(material, emissiveTexture, emissive_color, diffLayer=True)

        specs = [(1, "OmniPBR.mdl"), (1, "OmniGlass.mdl")]
        # older USD re-warns per composition arc; 26.08+ caches the resolve failure so OmniPBR only warns once
        if self.isUsdOlderThan("0.26.08"):
            specs.append((2, "OmniPBR.mdl"))
        expected = MaterialAlgoTest.getExpectedResolveDiagMsgs(*specs)
        with usdex.test.ScopedDiagnosticChecker(self, expected):
            self.assertIsValidUsd(stage, issuePredicates=self.allowedIssuePredicates())

    def testDeprecatedDiffuseTexture(self):
        colorTexture = self.tmpFile(name="BaseColor", ext="png")

        stage = self._createTestStage()
        materialScopePath = stage.GetDefaultPrim().GetPath().AppendChild(UsdUtils.GetMaterialsScopeName())
        material = usdex.rtx.definePbrMaterial(stage, materialScopePath.AppendChild("TestMaterial"), color=Gf.Vec3f(0.8, 0.1, 0.1))

        with usdex.test.ScopedDiagnosticChecker(self, [(Tf.TF_DIAGNOSTIC_WARNING_TYPE, ".*Use `addColorTextureToPbrMaterial` instead")]):
            self.assertTrue(usdex.rtx.addDiffuseTextureToPbrMaterial(material, colorTexture))

        self.assertEqual(material.GetInput("ColorTexture").Get().path, colorTexture)
        mdlShader = usdex.rtx.computeEffectiveMdlSurfaceShader(material)
        self.assertTrue(mdlShader)
        self.assertTrue(mdlShader.GetInput("diffuse_texture").HasConnectedSource())
        source, sourceName, sourceType = mdlShader.GetInput("diffuse_texture").GetConnectedSource()
        self.assertEqual(source.GetInput(sourceName), material.GetInput("ColorTexture"))

        expected = MaterialAlgoTest.getExpectedResolveDiagMsgs((1, "OmniPBR.mdl"))
        with usdex.test.ScopedDiagnosticChecker(self, expected):
            self.assertIsValidUsd(stage, issuePredicates=self.allowedIssuePredicates())

    def testInvalidTexturedMaterialDefinition(self):
        stage = self._createTestStage()
        materialScopePath = stage.GetDefaultPrim().GetPath().AppendChild(UsdUtils.GetMaterialsScopeName())
        mdlShaderName = "MDLShader"
        usdShaderName = "PreviewSurface"
        red = usdex.core.sRgbToLinear(Gf.Vec3f(0.8, 0.1, 0.1))

        # OmniPBR test stage overload
        materialPath = materialScopePath.AppendChild("TestMaterial")
        mdlShaderPath = materialPath.AppendChild(mdlShaderName)
        previewShaderPath = materialPath.AppendChild(usdShaderName)

        def checkNoTextureAdds(material):
            with usdex.test.ScopedDiagnosticChecker(self, [(Tf.TF_DIAGNOSTIC_WARNING_TYPE, ".*Cannot add texture")] * 7):
                self.assertFalse(usdex.rtx.addColorTextureToPbrMaterial(material, "my_color_texture_path"))
                self.assertFalse(usdex.rtx.addNormalTextureToPbrMaterial(material, "my_normal_texture_path"))
                self.assertFalse(usdex.rtx.addOrmTextureToPbrMaterial(material, "my_orm_texture_path"))
                self.assertFalse(usdex.rtx.addRoughnessTextureToPbrMaterial(material, "my_roughness_texture_path"))
                self.assertFalse(usdex.rtx.addMetallicTextureToPbrMaterial(material, "my_metallic_texture_path"))
                self.assertFalse(usdex.rtx.addOpacityTextureToPbrMaterial(material, "my_opacity_texture_path"))
                self.assertFalse(usdex.rtx.addEmissiveTextureToPbrMaterial(material, "my_emissive_texture_path"))

        # different MDL
        # "Cannot add texture <%s>, the MDL UsdShadShader <%s> does not have the correct source asset <OmniPBR.mdl>. It is using <OmniGlass.mdl>"
        material = usdex.rtx.defineGlassMaterial(stage, materialPath, color=Gf.Vec3f(0.2))
        checkNoTextureAdds(material)
        self.assertTrue(stage.RemovePrim(materialPath))

        # Missing MDL shader
        # "Cannot add texture <%s>, UsdShadeMaterial <%s> does not have a valid MDL Shader"
        material = usdex.rtx.definePbrMaterial(stage, materialPath, color=red)
        self.assertTrue(stage.RemovePrim(mdlShaderPath))
        checkNoTextureAdds(material)
        self.assertTrue(stage.RemovePrim(materialPath))

        # Missing USD Preview Surface shader
        # "Cannot add texture <%s>, UsdShadeMaterial <%s> does not have a valid USD Preview Surface Shader"
        material = usdex.rtx.definePbrMaterial(stage, materialPath, color=red)
        self.assertTrue(stage.RemovePrim(previewShaderPath))
        checkNoTextureAdds(material)
        self.assertTrue(stage.RemovePrim(materialPath))

        # Invalid material
        # "Cannot add texture <%s>, UsdShadeMaterial <%s> is not a valid material"
        checkNoTextureAdds(UsdShade.Material())

        self.assertIsValidUsd(stage)

    def testCreateMdlShaderInput(self):
        stage = self._createTestStage()
        materialScopePath = stage.GetDefaultPrim().GetPath().AppendChild(UsdUtils.GetMaterialsScopeName())
        cylinder = stage.GetPrimAtPath("/Root/Geometry/Xform/Cylinder")
        plane = stage.GetPrimAtPath("/Root/Geometry/Xform/Plane")
        colorTexture = self.tmpFile(name="BaseColor", ext="png")
        normalTexture = self.tmpFile(name="N", ext="png")
        color = usdex.core.sRgbToLinear(Gf.Vec3f(0.0, 0.5, 0.5))

        materialPath = materialScopePath.AppendChild("Color_Material")

        # Invalid material
        invalidMaterial = UsdShade.Material()
        with usdex.test.ScopedDiagnosticChecker(self, [(Tf.TF_DIAGNOSTIC_WARNING_TYPE, ".*cannot create MDL shader input")]):
            shaderInput = usdex.rtx.createMdlShaderInput(invalidMaterial, "invalid_material_input", "invalid_value", Sdf.ValueTypeNames.Asset)
        self.assertIsInstance(shaderInput, UsdShade.Input)
        self.assertFalse(shaderInput)

        # Invalid MDL shader
        noShaderMaterial = usdex.core.createMaterial(stage.GetDefaultPrim(), "NoShaderMaterial")
        with usdex.test.ScopedDiagnosticChecker(self, [(Tf.TF_DIAGNOSTIC_WARNING_TYPE, ".*Cannot create MDL shader input")]):
            shaderInput = usdex.rtx.createMdlShaderInput(noShaderMaterial, "invalid_mdl_shader_input", "invalid_value", Sdf.ValueTypeNames.Asset)
        self.assertIsInstance(shaderInput, UsdShade.Input)
        self.assertFalse(shaderInput)

        # OmniPBR test stage overload
        material = usdex.rtx.definePbrMaterial(stage, materialPath, color=color)
        self.assertTrue(usdex.rtx.addColorTextureToPbrMaterial(material, colorTexture))
        usdex.core.bindMaterial(cylinder, material)
        usdex.core.bindMaterial(plane, material)

        def checkMdlShaderInput(matPrim, name, value, typeName, colorSpace=None):
            shaderInput = usdex.rtx.createMdlShaderInput(matPrim, name, value, typeName, colorSpace)
            self.assertIsInstance(shaderInput, UsdShade.Input)
            self.assertTrue(shaderInput)
            attr = shaderInput.GetAttr()
            if typeName == Sdf.ValueTypeNames.Asset:
                self.assertEqual(computeEffectiveShaderInputValue(shaderInput).path, value)
            else:
                self.assertEqual(computeEffectiveShaderInputValue(shaderInput), value)
            self.assertEqual(shaderInput.GetBaseName(), name)
            self.assertEqual(shaderInput.GetTypeName(), typeName)
            self.assertEqual(attr.GetColorSpace(), "" if colorSpace is None else usdex.core.getColorSpaceToken(colorSpace))

        checkMdlShaderInput(material, "project_uvw", True, Sdf.ValueTypeNames.Bool)
        checkMdlShaderInput(material, "diffuse_texture", normalTexture, Sdf.ValueTypeNames.Asset, usdex.core.ColorSpace.eSrgb)
        checkMdlShaderInput(material, "diffuse_texture", normalTexture, Sdf.ValueTypeNames.Asset, usdex.core.ColorSpace.eRaw)
        checkMdlShaderInput(material, "diffuse_texture", colorTexture, Sdf.ValueTypeNames.Asset, usdex.core.ColorSpace.eAuto)
        checkMdlShaderInput(material, "normalmap_texture", normalTexture, Sdf.ValueTypeNames.Asset, usdex.core.ColorSpace.eRaw)
        checkMdlShaderInput(material, "opacity_mode", 1, Sdf.ValueTypeNames.Int)
        checkMdlShaderInput(material, "bump_factor", 2.0, Sdf.ValueTypeNames.Float)
        checkMdlShaderInput(material, "texture_translate", Gf.Vec2f(1.0, 1.0), Sdf.ValueTypeNames.Float2)
        checkMdlShaderInput(material, "diffuse_tint", Gf.Vec3f(1.0, 1.0, 0.0), Sdf.ValueTypeNames.Color3f)
        checkMdlShaderInput(material, "example_token", "token_string", Sdf.ValueTypeNames.Token)

        # Attempt to change the type (it should work in this edit target)
        checkMdlShaderInput(material, "opacity_mode", "mono_alpha", Sdf.ValueTypeNames.Token)

        # Change the edit target to the session layer and attempt to write an input with a different type
        stage.SetEditTarget(Usd.EditTarget(stage.GetSessionLayer()))

        # Attempt to change the type (it should NOT work in this edit target)
        with usdex.test.ScopedDiagnosticChecker(
            self,
            [
                (Tf.TF_DIAGNOSTIC_RUNTIME_ERROR_TYPE, ".*input already exists as type <token>"),
                (Tf.TF_DIAGNOSTIC_WARNING_TYPE, ".*doesn't exist in the current edit target layer"),
            ],
        ):
            shaderInput = usdex.rtx.createMdlShaderInput(material, "opacity_mode", 1, Sdf.ValueTypeNames.Int)
        self.assertIsInstance(shaderInput, UsdShade.Input)
        self.assertFalse(shaderInput)

        expected = MaterialAlgoTest.getExpectedResolveDiagMsgs((1, "OmniPBR.mdl"))
        with usdex.test.ScopedDiagnosticChecker(self, expected):
            self.assertIsValidUsd(stage, issuePredicates=self.allowedIssuePredicates())

    def testColorBoundTolerance(self):
        def assertInUnitInterval(color):
            for index in range(3):
                self.assertGreaterEqual(color[index], 0.0)
                self.assertLessEqual(color[index], 1.0)

        stage = Usd.Stage.CreateInMemory()
        usdex.core.configureStage(stage, self.defaultPrimName, self.defaultUpAxis, self.defaultLinearUnits, self.defaultAuthoringMetadata)
        materials = stage.GetDefaultPrim().GetPath().AppendChild(UsdUtils.GetMaterialsScopeName())
        UsdGeom.Scope.Define(stage, materials)

        near = Gf.Vec3f(-1.0e-7, 0.25, 1.0 + 1.0e-7)
        snapped = Gf.Vec3f(0.0, 0.25, 1.0)
        endpoints = usdex.core.sRgbToLinear(Gf.Vec3f(0.0, 0.5, 1.0))

        # 2e-6 and 1e-5 are outside the 1e-6 snap window, so the range check rejects them.
        out_of_range = (
            Gf.Vec3f(-2.0e-6, 0.0, 0.0),
            Gf.Vec3f(1.0 + 2.0e-6, 0.0, 0.0),
            Gf.Vec3f(-1.0e-5, 0.0, 0.0),
            Gf.Vec3f(1.0 + 1.0e-5, 0.0, 0.0),
        )
        for color in out_of_range:
            with usdex.test.ScopedDiagnosticChecker(self, [(Tf.TF_DIAGNOSTIC_RUNTIME_ERROR_TYPE, ".*Color value .* is outside range")]):
                self.assertFalse(usdex.rtx.defineGlassMaterial(stage, materials.AppendChild("BadGlass"), color))

        material = usdex.rtx.definePbrMaterial(stage, materials.AppendChild("NearPbr"), near)
        self.assertTrue(material)
        # Exact equality: 1e-7 is inside the 1e-6 comparison tolerance, so IsClose would pass without snapping.
        self.assertEqual(material.GetInput("color").Get(), snapped)

        self.assertTrue(usdex.rtx.addEmissiveColorToPbrMaterial(material, near, 100.0))
        self.assertEqual(material.GetInput("emissiveColor").Get(), snapped)
        self.assertTrue(usdex.rtx.addEmissiveColorToPbrMaterial(material, endpoints, 100.0))
        assertInUnitInterval(material.GetInput("emissiveColor").Get())

        # 2e-6 and 1e-5 are outside the 1e-6 snap window, so both sides are rejected.
        below_zero = r".*each component must be at least 0\.0\."
        above_one = ".*each component must be at most 1.0."
        with usdex.test.ScopedDiagnosticChecker(self, [(Tf.TF_DIAGNOSTIC_RUNTIME_ERROR_TYPE, below_zero)]):
            self.assertFalse(usdex.rtx.addEmissiveColorToPbrMaterial(material, Gf.Vec3f(-2.0e-6, 1.0, 0.0), 100.0))
        with usdex.test.ScopedDiagnosticChecker(self, [(Tf.TF_DIAGNOSTIC_RUNTIME_ERROR_TYPE, below_zero)]):
            self.assertFalse(usdex.rtx.addEmissiveColorToPbrMaterial(material, Gf.Vec3f(-1.0e-5, 1.0, 0.0), 100.0))
        with usdex.test.ScopedDiagnosticChecker(self, [(Tf.TF_DIAGNOSTIC_RUNTIME_ERROR_TYPE, above_one)]):
            self.assertFalse(usdex.rtx.addEmissiveColorToPbrMaterial(material, Gf.Vec3f(1.0 + 2.0e-6, 1.0, 0.0), 100.0))
        with usdex.test.ScopedDiagnosticChecker(self, [(Tf.TF_DIAGNOSTIC_RUNTIME_ERROR_TYPE, above_one)]):
            self.assertFalse(usdex.rtx.addEmissiveColorToPbrMaterial(material, Gf.Vec3f(1.0 + 1.0e-5, 1.0, 0.0), 100.0))

        glass = usdex.rtx.defineGlassMaterial(stage, materials.AppendChild("NearGlass"), near)
        self.assertTrue(glass)
        self.assertEqual(glass.GetInput("color").Get(), snapped)

        # Validation walks prims in path order, so NearGlass is reported before NearPbr.
        expected = self.getExpectedResolveDiagMsgs((1, "OmniGlass.mdl"), (1, "OmniPBR.mdl"))
        with usdex.test.ScopedDiagnosticChecker(self, expected):
            self.assertIsValidUsd(stage, issuePredicates=self.allowedIssuePredicates())

    def testCannotAddPreviewMaterialInterface(self):
        stage = Usd.Stage.CreateInMemory()
        usdex.core.configureStage(stage, self.defaultPrimName, self.defaultUpAxis, self.defaultLinearUnits, self.defaultAuthoringMetadata)
        materials = UsdGeom.Scope.Define(stage, stage.GetDefaultPrim().GetPath().AppendChild(UsdUtils.GetMaterialsScopeName())).GetPrim()
        material = usdex.core.definePreviewMaterial(materials, "Test", color=Gf.Vec3f(0.25, 0.5, 0.25), roughness=0.77, metallic=0.33, opacity=0.8)

        # creating a MDL surface shader will prevent the Preview Material interface from succeeding
        usdex.rtx.createMdlShader(material, "TestMDL", mdlPath=Sdf.AssetPath("OmniPBR.mdl"), module="OmniPBR")

        # the material starts with no inputs
        self.assertEqual(material.GetInputs(), [])

        # multiple render contexts will error gracefully
        with usdex.test.ScopedDiagnosticChecker(self, [(Tf.TF_DIAGNOSTIC_RUNTIME_ERROR_TYPE, ".*has 2 effective surface outputs.")]):
            result = usdex.core.addPreviewMaterialInterface(material)
        self.assertFalse(result)
        self.assertEqual(material.GetInputs(), [])

        # disconnecting the MDL surface will allow the Preview Material Interface to be authored
        material.GetSurfaceOutput("mdl").ClearSources()
        result = usdex.core.addPreviewMaterialInterface(material)
        self.assertTrue(result)
        self.assertEqual(
            sorted([x.GetBaseName() for x in material.GetInterfaceInputs()]),
            ["diffuseColor", "metallic", "opacity", "roughness"],
        )


class definePbrMaterialTestCase(usdex.test.DefineFunctionTestCase):

    # Configure the DefineFunctionTestCaseMixin
    defineFunc = usdex.rtx.definePbrMaterial
    requiredArgs = tuple([Gf.Vec3f(1.0, 1.0, 1.0)])
    typeName = "Material"
    schema = UsdShade.Material
    requiredPropertyNames = set()
    defaultValidationIssuePredicates = MaterialAlgoTest.allowedIssuePredicates()

    def testStagePathSuccess(self):
        expected = MaterialAlgoTest.getExpectedResolveDiagMsgs((1, "OmniPBR.mdl"))
        with usdex.test.ScopedDiagnosticChecker(self, expected):
            super().testStagePathSuccess()

    def testWeakerStronger(self):
        expected = MaterialAlgoTest.getExpectedResolveDiagMsgs((2, "OmniPBR.mdl"))
        with usdex.test.ScopedDiagnosticChecker(self, expected):
            super().testWeakerStronger()

    def testStrongerWeaker(self):
        expected = MaterialAlgoTest.getExpectedResolveDiagMsgs((2, "OmniPBR.mdl"))
        with usdex.test.ScopedDiagnosticChecker(self, expected):
            super().testStrongerWeaker()

    def testParentNameSuccess(self):
        expected = MaterialAlgoTest.getExpectedResolveDiagMsgs((1, "OmniPBR.mdl"))
        with usdex.test.ScopedDiagnosticChecker(self, expected):
            super().testParentNameSuccess()


class defineGlassMaterialTestCase(usdex.test.DefineFunctionTestCase):

    # Configure the DefineFunctionTestCaseMixin
    defineFunc = usdex.rtx.defineGlassMaterial
    requiredArgs = tuple([Gf.Vec3f(1.0, 1.0, 1.0)])
    typeName = "Material"
    schema = UsdShade.Material
    requiredPropertyNames = set()
    defaultValidationIssuePredicates = MaterialAlgoTest.allowedIssuePredicates()

    def testStagePathSuccess(self):
        expected = MaterialAlgoTest.getExpectedResolveDiagMsgs((1, "OmniGlass.mdl"))
        with usdex.test.ScopedDiagnosticChecker(self, expected):
            super().testStagePathSuccess()

    def testWeakerStronger(self):
        expected = MaterialAlgoTest.getExpectedResolveDiagMsgs((2, "OmniGlass.mdl"))
        with usdex.test.ScopedDiagnosticChecker(self, expected):
            super().testWeakerStronger()

    def testStrongerWeaker(self):
        expected = MaterialAlgoTest.getExpectedResolveDiagMsgs((2, "OmniGlass.mdl"))
        with usdex.test.ScopedDiagnosticChecker(self, expected):
            super().testStrongerWeaker()

    def testParentNameSuccess(self):
        expected = MaterialAlgoTest.getExpectedResolveDiagMsgs((1, "OmniGlass.mdl"))
        with usdex.test.ScopedDiagnosticChecker(self, expected):
            super().testParentNameSuccess()
