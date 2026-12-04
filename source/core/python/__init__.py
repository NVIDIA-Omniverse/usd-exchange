# SPDX-FileCopyrightText: Copyright (c) 2022-2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""
`usdex.core <https://docs.omniverse.nvidia.com/usd/code-docs/usd-exchange-sdk/latest/docs/python-usdex-core.html>`_ provides higher-level convenience
functions top of lower-level `OpenUSD <https://openusd.org/release/index.html>`_ concepts, so developers can quickly adopt OpenUSD best practices
when mapping their native data sources to OpenUSD-legible data models.
"""

__all__ = [
    # core
    "version",
    "buildVersion",
    "deprecated",
    # settings
    "enableTranscodingSetting",
    # diagnostics
    "DiagnosticsLevel",
    "DiagnosticsOutputStream",
    "isDiagnosticsDelegateActive",
    "activateDiagnosticsDelegate",
    "deactivateDiagnosticsDelegate",
    "setDiagnosticsLevel",
    "getDiagnosticsLevel",
    "getDiagnosticLevel",
    "setDiagnosticsOutputStream",
    "getDiagnosticsOutputStream",
    # layers
    "hasLayerAuthoringMetadata",
    "setLayerAuthoringMetadata",
    "getLayerAuthoringMetadata",
    "saveLayer",
    "exportLayer",
    "getUsdLayerEncoding",
    # stage
    "createStage",
    "configureStage",
    "saveStage",
    "isEditablePrimLocation",
    # asset structure
    "getAssetToken",
    "getContentsToken",
    "getGeometryToken",
    "getLibraryToken",
    "getMaterialsToken",
    "getPayloadToken",
    "getPhysicsToken",
    "getTexturesToken",
    "definePayload",
    "defineReference",
    "defineScope",
    "createAssetPayload",
    "addAssetContent",
    "addAssetLibrary",
    "addAssetInterface",
    "configureAssemblyHierarchy",
    "configureComponentHierarchy",
    # names
    "getValidPrimName",
    "getValidPrimNames",
    "getValidChildName",
    "getValidChildNames",
    "NameCache",
    "getValidPropertyName",
    "getValidPropertyNames",
    "getDisplayName",
    "setDisplayName",
    "clearDisplayName",
    "blockDisplayName",
    "setEffectiveDisplayName",
    "computeEffectiveDisplayName",
    # xform
    "defineXform",
    "RotationOrder",
    "getLocalTransform",
    "getLocalTransformMatrix",
    "getLocalTransformComponents",
    "getLocalTransformComponentsQuat",
    "setLocalTransform",
    # geometry
    "definePointCloud",
    "definePolyMesh",
    "defineLinearBasisCurves",
    "defineCubicBasisCurves",
    "definePlane",
    "defineSphere",
    "defineCube",
    "defineCone",
    "defineCylinder",
    "defineCapsule",
    "computeMeshNormals",
    "defineNonOverlappingSubsets",
    "definePartitionedSubsets",
    "defineUnrestrictedSubsets",
    # camera
    "defineCamera",
    # primvars
    "FloatPrimvarData",
    "IntPrimvarData",
    "Int64PrimvarData",
    "Vec3fPrimvarData",
    "Vec2fPrimvarData",
    "StringPrimvarData",
    "TokenPrimvarData",
    "createConstantPrimvar",
    "setConstantPrimvar",
    # lights
    "isLight",
    "getLightAttr",
    "defineDomeLight",
    "defineRectLight",
    # materials
    "createMaterial",
    "bindMaterial",
    "bindMaterialSubsets",
    "computeEffectivePreviewSurfaceShader",
    "computeEffectiveMtlxSurfaceShader",
    "definePreviewMaterial",
    "defineGlassPreviewMaterial",
    "addEmissiveColorToPreviewMaterial",
    "addColorTextureToPreviewMaterial",
    "addDiffuseTextureToPreviewMaterial",
    "addNormalTextureToPreviewMaterial",
    "addOrmTextureToPreviewMaterial",
    "addRoughnessTextureToPreviewMaterial",
    "addMetallicTextureToPreviewMaterial",
    "addOpacityTextureToPreviewMaterial",
    "addEmissiveTextureToPreviewMaterial",
    "definePbrMaterial",
    "defineGlassPbrMaterial",
    "addEmissiveColorToPbrMaterial",
    "addColorTextureToPbrMaterial",
    "addNormalTextureToPbrMaterial",
    "addOrmTextureToPbrMaterial",
    "addRoughnessTextureToPbrMaterial",
    "addMetallicTextureToPbrMaterial",
    "addOpacityTextureToPbrMaterial",
    "addEmissiveTextureToPbrMaterial",
    "addPrimvarShaderToPbrMaterial",
    "addPrimvarShaderToPreviewMaterial",
    "connectPrimvarShader",
    "addPreviewMaterialInterface",
    "removeMaterialInterface",
    "ColorSpace",
    "TextureChannel",
    "getColorSpaceToken",
    "sRgbToLinear",
    "linearToSrgb",
    # physicsJoint
    "JointFrame",
    "definePhysicsFixedJoint",
    "definePhysicsRevoluteJoint",
    "definePhysicsPrismaticJoint",
    "definePhysicsSphericalJoint",
    "alignPhysicsJoint",
    "connectPhysicsJoint",
    # physicsMaterial
    "definePhysicsMaterial",
    "addPhysicsToMaterial",
    "bindPhysicsMaterial",
    # attribute
    "setEffectiveAttributeValue",
]

import os


def __warnOnConflictingUsdDistribution():
    """Warn when a second OpenUSD is installed alongside ``usd-exchange``.

    The ``usd-core`` and ``usd-exchange`` wheels both install the top-level ``pxr`` modules to the same paths. Python packaging has no
    way to declare this conflict, so package managers report success & the failure is silent until the process loads two OpenUSD runtimes.

    A package manager other than pip may supply ``pxr`` itself & register ``usd-core`` metadata that installs no files, reserving the name
    so a later ``pip install`` cannot overwrite those modules, & ship a ``usd-exchange`` that links them rather than bundling its own. The
    presence of ``usd-core`` therefore proves nothing on its own: a second runtime exists only when one of the two distributions installed
    ``pxr``, & which one did determines what has to be removed to repair it.
    """
    import importlib.metadata
    import warnings

    def installedUsdModules(distributionName):
        try:
            # the RECORD manifest is read directly rather than via `Distribution.files`, which filters to paths that exist on disk;
            # what matters is which modules the distribution installed, & a name reservation installs none
            record = importlib.metadata.distribution(distributionName).read_text("RECORD") or ""
        except Exception:
            # PackageNotFoundError is expected when running from a build tree, but no metadata failure should prevent importing usdex.core
            return False
        return any(x.startswith("pxr/") for x in record.splitlines())

    try:
        conflictingVersion = importlib.metadata.version("usd-core")
    except Exception:
        # PackageNotFoundError is the expected result, but no metadata failure should prevent importing usdex.core
        return

    if installedUsdModules("usd-core"):
        # pinned, as an unpinned install would replace a prerelease or a locally versioned build with the latest release
        try:
            reinstall = f"usd-exchange=={importlib.metadata.version('usd-exchange')}"
        except Exception:
            reinstall = "usd-exchange"
        message = (
            f"usd-core {conflictingVersion} is installed alongside usd-exchange, but provides incompatible OpenUSD modules."
            f" Repair with `pip uninstall usd-core` then `pip install --force-reinstall {reinstall}`."
        )
    elif installedUsdModules("usd-exchange"):
        # usd-core installed no modules, so another package manager supplies the OpenUSD this wheel has overwritten
        message = (
            "The usd-exchange wheel installed OpenUSD modules over the ones this environment already provides as usd-core"
            f" {conflictingVersion}. Repair with `pip uninstall usd-exchange` then install usd-exchange from the package manager"
            " that provides OpenUSD in this environment."
        )
    else:
        return

    warnings.warn(message, RuntimeWarning, stacklevel=2)


# this must precede the `pxr` import below, as a mixed installation may not be importable at all
__warnOnConflictingUsdDistribution()

# we must force import any USD module which defines types used as default values in usdex.core bindings
# in order for the expected pxr_python symbols to be registered before the usdex function loads
__import__("pxr.Gf")

if hasattr(os, "add_dll_directory"):
    from ._DllDirectory import DLL_DIRECTORY as __DLL_DIRECTORY

    __scriptdir = os.path.dirname(os.path.realpath(__file__))
    __dlldir = os.path.abspath(os.path.join(__scriptdir, __DLL_DIRECTORY))
    __whl_libdir = os.path.abspath(os.path.join(__scriptdir, "../../usd_exchange.libs"))
    if os.path.exists(__dlldir):
        # OpenUSD may be installed apart from us, so its DLLs are located the way its own modules locate them
        # (PXR_USD_WINDOWS_DLL_PATH, else PATH). Ours are added afterwards, as in practice the most recently added
        # directory takes precedence
        with __import__("pxr.Tf").Tf.WindowsImportWrapper(), os.add_dll_directory(__dlldir):
            from ._usdex_core import *  # noqa
    elif os.path.exists(__whl_libdir):
        with os.add_dll_directory(__whl_libdir):
            from ._usdex_core import *  # noqa
    else:
        # fallback to requiring the client to setup the dll directory
        from ._usdex_core import *  # noqa
else:
    from ._usdex_core import *  # noqa

# Import hand rolled python bindings
from ._AssetStructureBindings import *  # noqa
from ._StageAlgoBindings import *  # noqa


def deprecated(version: str, message: str):
    """
    Decorator used to deprecate public functions

    Example:

    .. code-block:: python

        @deprecated("0.5", "Use `baz` instead")
        def foo(bar: str) -> str:
            return baz(bar)

    Args:
        version: The major.minor version in which the function was first deprecated
        message: A user facing message about the deprecation, ideally with a suggested alternative function.
            Do not include the version in this message, it will be prefixed automatically.
    """

    def _wrap(func):

        # For init functions report the name of the class
        func_name = func.__name__
        if func_name == "__init__":
            func_name, _, _ = func.__qualname__.partition(".")

        warning = f"``{func_name}`` was deprecated in v{version} and will be removed in the future. {message}"

        def deprecation(*args, **kwargs):
            from pxr import Tf

            Tf.Warn(warning)
            return func(*args, **kwargs)

        deprecation.__name__ = func.__name__
        deprecation.__doc__ = warning
        return deprecation

    return _wrap


@deprecated("3.0", "Use `addColorTextureToPreviewMaterial` instead")
def addDiffuseTextureToPreviewMaterial(material, texturePath):
    return _usdex_core.addColorTextureToPreviewMaterial(material, texturePath)
