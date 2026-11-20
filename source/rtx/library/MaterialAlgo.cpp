// SPDX-FileCopyrightText: Copyright (c) 2022-2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
// SPDX-License-Identifier: Apache-2.0

#include "usdex/rtx/MaterialAlgo.h"

#include "usdex/core/StageAlgo.h"

#include <pxr/base/tf/stringUtils.h>
#include <pxr/base/vt/dictionary.h>
#include <pxr/usd/sdf/attributeSpec.h>
#include <pxr/usd/usdGeom/primvarsAPI.h>
#include <pxr/usd/usdGeom/tokens.h>
#include <pxr/usd/usdShade/materialBindingAPI.h>
#include <pxr/usd/usdShade/tokens.h>
#include <pxr/usd/usdUtils/pipeline.h>

#if PXR_VERSION >= 2511
#include <pxr/usd/usd/attributeLimits.h>
#endif

#include <optional>

using namespace pxr;

namespace
{
static constexpr const char* g_omniPbrAssetPath("OmniPBR.mdl");

TF_DEFINE_PRIVATE_TOKENS(
    _tokens,
    ((uiMin, "uimin"))
    ((uiMax, "uimax"))
    ((uiSoftMin, "uisoftmin"))
    ((uiSoftMax, "uisoftmax"))
    ((limits, "limits"))
    ((hard, "hard"))
    ((soft, "soft"))
    ((minimum, "minimum"))
    ((maximum, "maximum"))
    ((mdl, "mdl"))
    ((out, "out"))
    ((colorSpaceAuto, "auto"))
    ((colorSpaceRaw, "raw"))
    ((colorSpacesRBG, "sRGB"))
    ((omniPbr, "OmniPBR"))
    ((omniPbrAlbedoColor, "diffuse_color_constant"))
    ((omniPbrRoughness, "reflection_roughness_constant"))
    ((omniPbrRoughnessTexture, "reflectionroughness_texture"))
    ((omniPbrRoughnessTextureInfluence, "reflection_roughness_texture_influence"))
    ((omniPbrMetallic, "metallic_constant"))
    ((omniPbrMetallicTexture, "metallic_texture"))
    ((omniPbrMetallicTextureInfluence, "metallic_texture_influence"))
    ((omniPbrOrmTextureEnabled, "enable_ORM_texture"))
    ((omniPbrOpacity, "opacity_constant"))
    ((omniPbrOpacityEnabled, "enable_opacity"))
    ((omniPbrOpacityTexture, "opacity_texture"))
    ((omniPbrOpacityTextureEnabled, "enable_opacity_texture"))
    ((omniPbrOpacityThreshold, "opacity_threshold"))
    ((omniPbrEmissiveColor, "emissive_color"))
    ((omniPbrEmissiveEnableEmission, "enable_emission"))
    ((omniPbrEmissiveIntensity, "emissive_intensity"))
    ((omniPbrDiffuseTexture, "diffuse_texture"))
    ((omniPbrNormalTexture, "normalmap_texture"))
    ((omniPbrEmissiveTexture, "emissive_color_texture"))
    ((omniPbrOrmTexture, "ORM_texture"))
    ((omniGlass, "OmniGlass"))
    ((omniGlassColor, "glass_color"))
    ((omniGlassIor, "glass_ior"))
    ((omniGlassFrostingRoughness, "frosting_roughness"))
    ((usdPreviewSurface, "UsdPreviewSurface"))
    ((usdPreviewSurfaceColor, "diffuseColor"))
    ((usdPreviewSurfaceFile, "file"))
    ((usdPreviewSurfaceIor, "ior"))
    ((usdPreviewSurfaceMetallic, "metallic"))
    ((usdPreviewSurfaceNormal, "normal"))
    ((usdPreviewSurfaceOcclusion, "occlusion"))
    ((usdPreviewSurfaceOpacity, "opacity"))
    ((usdPreviewSurfaceRoughness, "roughness"))
    ((usdPreviewSurfaceEmissiveColor, "emissiveColor"))
    ((materialColor, "color"))
    ((materialColorInputs, "inputs:color"))
    ((materialOpacity, "opacity"))
    ((materialOpacityInputs, "inputs:opacity"))
    ((materialRoughness, "roughness"))
    ((materialRoughnessInputs, "inputs:roughness"))
    ((materialMetallic, "metallic"))
    ((materialMetallicInputs, "inputs:metallic"))
    ((materialIor, "ior"))
    ((materialEmissiveColor, "emissiveColor"))
    ((materialEmissiveColorInputs, "inputs:emissiveColor"))
    ((materialEmissiveEnable, "emissiveEnable"))
    ((materialEmissiveIntensity, "emissiveIntensity"))
    ((materialDiffuseTexture, "ColorTexture"))
    ((materialNormalTexture, "NormalTexture"))
    ((materialOpacityTexture, "OpacityTexture"))
    ((materialOrmTexture, "ORMTexture"))
    ((materialRoughnessTexture, "RoughnessTexture"))
    ((materialMetallicTexture, "MetallicTexture"))
    ((materialEmissiveTexture, "EmissiveTexture"))
);

//! Snap color components that fall just outside a bound onto that bound.
//!
//! `GfColorSpace` can return about -1e-8 for a channel that is exactly 0, and a similar error above 1.
//! A component is snapped when it is strictly within 1e-6 of a bound. A component exactly 1e-6 outside stays out of range.
//! An empty bound is ignored, so Preview emission can snap the lower bound only.
//!
//! @param color The color to snap, modified in place
//! @param minimum The lower bound. Empty leaves that side unbounded
//! @param maximum The upper bound. Empty leaves that side unbounded
void snapColorToBounds(GfVec3f& color, std::optional<float> minimum, std::optional<float> maximum = std::nullopt)
{
    const float epsilon = 1e-6f;
    for (size_t i = 0; i < 3; ++i)
    {
        float& component = color[i];
        if (minimum && component < *minimum && component > *minimum - epsilon)
        {
            component = *minimum;
        }
        else if (maximum && component > *maximum && component < *maximum + epsilon)
        {
            component = *maximum;
        }
    }
}

void setFractionalOpacity(UsdStagePtr stage, bool isOn = true)
{
    VtDictionary cld = stage->GetRootLayer()->GetCustomLayerData();
    VtDictionary renderSettings;
    if (auto entry = cld.find("renderSettings"); entry != cld.end())
    {
        renderSettings = *&(entry->second.Get<VtDictionary>());
    }
    renderSettings["rtx:raytracing:fractionalCutoutOpacity"] = isOn;
    cld.SetValueAtPath("renderSettings", VtValue(renderSettings));
    stage->GetRootLayer()->SetCustomLayerData(cld);
}

// These sdrMetadata helper functions are a copy of the functions in core/library/MaterialAlgo.cpp
std::string getSdrMetadataValueString(const VtValue& value)
{
    if (value.IsHolding<float>())
    {
        return TfStringPrintf("%g", value.Get<float>());
    }
    if (value.IsHolding<double>())
    {
        return TfStringPrintf("%g", value.Get<double>());
    }
    if (value.IsHolding<int>())
    {
        return TfStringPrintf("%d", value.Get<int>());
    }
    if (value.IsHolding<bool>())
    {
        return value.Get<bool>() ? "true" : "false";
    }
    if (value.IsHolding<GfVec2f>())
    {
        const GfVec2f& vec = value.Get<GfVec2f>();
        return TfStringPrintf("%g, %g", vec[0], vec[1]);
    }
    if (value.IsHolding<GfVec3f>())
    {
        const GfVec3f& vec = value.Get<GfVec3f>();
        return TfStringPrintf("%g, %g, %g", vec[0], vec[1], vec[2]);
    }
    if (value.IsHolding<GfVec4f>())
    {
        const GfVec4f& vec = value.Get<GfVec4f>();
        return TfStringPrintf("%g, %g, %g, %g", vec[0], vec[1], vec[2], vec[3]);
    }
    return TfStringify(value);
}

#if PXR_VERSION < 2511
void setLimitMetadataByField(const UsdAttribute& attr, const TfToken& category, const TfToken& bound, const VtValue& value)
{
    SdfLayerHandle layer = attr.GetStage()->GetEditTarget().GetLayer();
    if (!layer)
    {
        return;
    }

    SdfAttributeSpecHandle attrSpec = layer->GetAttributeAtPath(attr.GetPath());
    if (!attrSpec)
    {
        return;
    }

    VtDictionary limits = attrSpec->GetFieldAs<VtDictionary>(_tokens->limits);
    VtDictionary categoryLimits;
    VtDictionary::const_iterator categoryIt = limits.find(category.GetString());
    if (categoryIt != limits.end() && categoryIt->second.IsHolding<VtDictionary>())
    {
        categoryLimits = categoryIt->second.UncheckedGet<VtDictionary>();
    }

    categoryLimits[bound.GetString()] = value;
    limits[category.GetString()] = VtValue(categoryLimits);
    attrSpec->SetField(_tokens->limits, VtValue(limits));
}
#endif

void setHardMinimum(const UsdAttribute& attr, const VtValue& value)
{
#if PXR_VERSION >= 2511
    attr.GetHardLimits().SetMinimum(value);
#else
    setLimitMetadataByField(attr, _tokens->hard, _tokens->minimum, value);
#endif
}

void setHardMaximum(const UsdAttribute& attr, const VtValue& value)
{
#if PXR_VERSION >= 2511
    attr.GetHardLimits().SetMaximum(value);
#else
    setLimitMetadataByField(attr, _tokens->hard, _tokens->maximum, value);
#endif
}

void setSoftMinimum(const UsdAttribute& attr, const VtValue& value)
{
#if PXR_VERSION >= 2511
    attr.GetSoftLimits().SetMinimum(value);
#else
    setLimitMetadataByField(attr, _tokens->soft, _tokens->minimum, value);
#endif
}

void setSoftMaximum(const UsdAttribute& attr, const VtValue& value)
{
#if PXR_VERSION >= 2511
    attr.GetSoftLimits().SetMaximum(value);
#else
    setLimitMetadataByField(attr, _tokens->soft, _tokens->maximum, value);
#endif
}

void setLimitMetadata(
    const UsdShadeInput& input,
    const VtValue& min,
    const VtValue& max = VtValue(),
    const VtValue& softMin = VtValue(),
    const VtValue& softMax = VtValue()
)
{
    if (!input)
    {
        return;
    }

    const UsdAttribute attr = input.GetAttr();
    if (!min.IsEmpty())
    {
        input.SetSdrMetadataByKey(_tokens->uiMin, getSdrMetadataValueString(min));
        setHardMinimum(attr, min);
    }
    if (!max.IsEmpty())
    {
        input.SetSdrMetadataByKey(_tokens->uiMax, getSdrMetadataValueString(max));
        setHardMaximum(attr, max);
    }
    if (!softMin.IsEmpty())
    {
        input.SetSdrMetadataByKey(_tokens->uiSoftMin, getSdrMetadataValueString(softMin));
        setSoftMinimum(attr, softMin);
    }
    if (!softMax.IsEmpty())
    {
        input.SetSdrMetadataByKey(_tokens->uiSoftMax, getSdrMetadataValueString(softMax));
        setSoftMaximum(attr, softMax);
    }
}

// Remove a property from a prim within the current edit target
// This is used for removing input properties from shaders and materials
bool removeProperty(UsdStageRefPtr stage, const SdfPath& primPath, const TfToken& propName)
{
    SdfLayerHandle layer = stage->GetEditTarget().GetLayer();
    if (layer)
    {
        SdfPrimSpecHandle primSpec = layer->GetPrimAtPath(primPath);
        if (primSpec)
        {
            SdfPropertySpecHandle propSpec = layer->GetPropertyAtPath(primPath.AppendProperty(propName));
            if (propSpec)
            {
                primSpec->RemoveProperty(propSpec);
                return true;
            }
        }

        TF_WARN(
            "Cannot remove property <%s> from prim <%s>, it doesn't exist in the current edit target layer <%s>",
            propName.GetText(),
            primPath.GetAsString().c_str(),
            layer->GetIdentifier().c_str()
        );
        return false;
    }
    else
    {
        TF_WARN(
            "Failed to get the current edit target layer from stage <%s> while removing property <%s>",
            stage->GetRootLayer()->GetRealPath().c_str(),
            propName.GetText()
        );
        return false;
    }
}

// This function will create an MDL prim asset input (materialInputName) and connect it to
// the MDL shader prim asset input (shaderInputName)
//
// precondition: materialPrim and its MDL shader MUST BE VALID
//
// All texture parameters require a sampling mode, or "colorSpace"
UsdShadeInput createMaterialLinkedMdlFileInput(
    UsdShadeMaterial& materialPrim,
    const TfToken& materialInputName,
    const TfToken& shaderInputName,
    const SdfAssetPath& filePath,
    const TfToken& colorSpace
)
{
    UsdShadeShader shaderPrim = usdex::rtx::computeEffectiveMdlSurfaceShader(materialPrim);
    UsdShadeInput matTextureInput = materialPrim.CreateInput(materialInputName, SdfValueTypeNames->Asset);
    matTextureInput.Set(filePath);
    // MDL render context requires that the color space (sampling mode) be an attribute on the file attribute
    UsdAttribute attr = matTextureInput.GetAttr();
    attr.SetColorSpace(colorSpace);
    UsdShadeInput surfaceInput = shaderPrim.CreateInput(shaderInputName, SdfValueTypeNames->Asset);
    surfaceInput.ConnectToSource(matTextureInput);
    return matTextureInput;
}

bool verifyValidOmniPbrMaterial(UsdShadeMaterial& material)
{
    if (!material)
    {
        TF_WARN("UsdShadeMaterial <%s> is not a valid material", material.GetPath().GetAsString().c_str());
        return false;
    }
    UsdShadeShader psShader = usdex::core::computeEffectivePreviewSurfaceShader(material);
    if (!psShader)
    {
        TF_WARN("UsdShadeMaterial <%s> does not have a valid USD Preview Surface Shader", material.GetPath().GetAsString().c_str());
        return false;
    }
    UsdShadeShader mdlShader = usdex::rtx::computeEffectiveMdlSurfaceShader(material);
    if (!mdlShader || (mdlShader.GetPrim() == psShader.GetPrim()))
    {
        TF_WARN("UsdShadeMaterial <%s> does not have a valid MDL Shader", material.GetPath().GetAsString().c_str());
        return false;
    }
    SdfAssetPath sourceAsset;
    bool sourceAssetSet = mdlShader.GetSourceAsset(&sourceAsset, _tokens->mdl);
    if (!sourceAssetSet || (sourceAsset.GetAssetPath() != std::string(g_omniPbrAssetPath)))
    {
        TF_WARN(
            "UsdShadeMaterial <%s> does not have a valid OmniPBR MDL Shader: the UsdShadeShader <%s> does not have the correct source asset <%s>. It is using <%s>",
            material.GetPath().GetAsString().c_str(),
            mdlShader.GetPath().GetAsString().c_str(),
            g_omniPbrAssetPath,
            sourceAssetSet ? sourceAsset.GetAssetPath().c_str() : ""
        );
        return false;
    }
    return true;
}

// Common function to check that a material has an OmniPBR-based MDL & USD Preview Surface shaders
bool verifyValidOmniPbrMaterial(UsdShadeMaterial& material, const SdfAssetPath& texturePath)
{
    if (!material)
    {
        TF_WARN(
            "Cannot add texture <%s>, UsdShadeMaterial <%s> is not a valid material",
            texturePath.GetAssetPath().c_str(),
            material.GetPath().GetAsString().c_str()
        );
        return false;
    }
    UsdShadeShader psShader = usdex::core::computeEffectivePreviewSurfaceShader(material);
    if (!psShader)
    {
        TF_WARN(
            "Cannot add texture <%s>, UsdShadeMaterial <%s> does not have a valid USD Preview Surface Shader",
            texturePath.GetAssetPath().c_str(),
            material.GetPath().GetAsString().c_str()
        );
        return false;
    }
    UsdShadeShader mdlShader = usdex::rtx::computeEffectiveMdlSurfaceShader(material);
    if (!mdlShader || (mdlShader.GetPrim() == psShader.GetPrim()))
    {
        TF_WARN(
            "Cannot add texture <%s>, UsdShadeMaterial <%s> does not have a valid MDL Shader",
            texturePath.GetAssetPath().c_str(),
            material.GetPath().GetAsString().c_str()
        );
        return false;
    }
    SdfAssetPath sourceAsset;
    bool sourceAssetSet = mdlShader.GetSourceAsset(&sourceAsset, _tokens->mdl);
    if (!sourceAssetSet || (sourceAsset.GetAssetPath() != std::string(g_omniPbrAssetPath)))
    {
        TF_WARN(
            "Cannot add texture <%s>, the UsdShadeShader <%s> does not have the correct source asset <%s>. It is using <%s>",
            texturePath.GetAssetPath().c_str(),
            mdlShader.GetPath().GetAsString().c_str(),
            g_omniPbrAssetPath,
            sourceAssetSet ? sourceAsset.GetAssetPath().c_str() : ""
        );
        return false;
    }
    return true;
}

//! A utility struct to pass shader input names and values to a function
struct TfTokenValuePair
{
    TfToken inputName;
    VtValue value;
    // Prefer to get this from the VtValue itself but not sure where to get that
    SdfValueTypeName valueTypeName;
};

//! Add a single channel texture to an OmniPBR material (roughness, metallic, opacity)
//!
//! The color space (sampling mode) will be set to raw.
//!
//! ---------------------------------------------------------------------------------------------------------------
//! | Material prim
//! |-- input <matValueToken> (float, connected to MDL and USD PS shader inputs) - removed
//! |-- input <matTextureInputToken> (asset connected to MDL and USD PS shader texture inputs, set to texturePath)
//!   | MDL Shader prim ("MDLShader")
//!   |-- input <omniPBShaderValueToken> (float, set to old matValueToken value as fallback)
//!   |-- input <omniPbrTextureToken> (asset, connected to mat input)
//!   |-- input[s] <omniPbrInputValues> (MDL "enable", "influence" inputs are inconsistent so allow a list)
//!   | USD Preview Surface Shader prim ("UsdPreviewSurface")
//!   |-- input <usdShaderInputToken> (float, connected to texture shader output)
//!   | USD Preview Surface Shader prim (<usdTextureShaderToken>)
//!   |-- input fallback (float, set to old matValueToken value as fallback)
//!   |-- input file (asset, connected to mat input)
//! ---------------------------------------------------------------------------------------------------------------//!
//! @param material The UsdShadeMaterial prim to add the texture
//! @param texturePath The SdfAssetPath to the texture file
//! @param matValueToken The Material input name to remove, will be read to grab the fallback value
//! @param matValueInputsToken The Material input name to remove (with "inputs:" prepended)
//! @param matTextureInputToken The Material input name for the added texture input
//! @param omniPbrFallbackValueToken The MDL shader input that was formally connected to the matValueToken input
//! @param omniPbrInputValues A list of inputs that will be set on the MDL shader (enable, influence, etc.)
//! @param omniPbrTextureToken The MDL Shader input name for the texture
//! @param usdShaderInputToken The USD Preview Surface input to connect to the texture shader
//!
//! @returns Whether or not the texture was added to the material
bool addSingleChannelTextureToPbrMaterial(
    UsdShadeMaterial& material,
    const SdfAssetPath& texturePath,
    const TfToken& matValueToken,
    const TfToken& matValueInputsToken,
    const TfToken& matTextureInputToken,
    const TfToken& omniPbrFallbackValueToken,
    std::vector<TfTokenValuePair> omniPbrInputValues,
    const TfToken& omniPbrTextureToken,
    const TfToken& usdShaderInputToken
)
{
    // Because we have a texture, remove the material input that USDEX created
    // Copy the value first and set it to the MDL shader inputs
    float channelValue = 1.0f;
    UsdShadeInput input = material.GetInput(matValueToken);
    if (input)
    {
        input.Get<float>(&channelValue);
        usdex::rtx::createMdlShaderInput(material, omniPbrFallbackValueToken, VtValue(channelValue), SdfValueTypeNames->Float);
        ::removeProperty(material.GetPrim().GetStage(), material.GetPrim().GetPath(), matValueInputsToken);
    }

    // These need to be set for MDL to use this type texture file
    for (const TfTokenValuePair& pair : omniPbrInputValues)
    {
        usdex::rtx::createMdlShaderInput(material, pair.inputName, pair.value, pair.valueTypeName);
    }

    UsdShadeInput matTextureInput = ::createMaterialLinkedMdlFileInput(
        material,
        matTextureInputToken,
        omniPbrTextureToken,
        texturePath,
        _tokens->colorSpaceRaw
    );

    // Connect the texture shader to the material interface. Note this makes unchecked assumptions about the behavior of `definePreviewMaterial`
    // and `add*TextureToPreviewMaterial` in the core library. If those implementations change, this code needs to be adjusted to match.
    UsdShadeShader previewSurface = usdex::core::computeEffectivePreviewSurfaceShader(material);
    UsdShadeConnectionSourceInfo info = previewSurface.GetInput(usdShaderInputToken).GetConnectedSources()[0];
    info.source.GetInput(_tokens->usdPreviewSurfaceFile).ConnectToSource(matTextureInput);

    return true;
}

} // namespace

UsdShadeShader usdex::rtx::createMdlShader(
    UsdShadeMaterial& material,
    const std::string& name,
    const SdfAssetPath& mdlPath,
    const TfToken& module,
    bool connectMaterialOutputs
)
{
    UsdPrim materialPrim = material.GetPrim();

    // Early out if the proposed prim location is invalid
    std::string reason;
    if (!usdex::core::isEditablePrimLocation(materialPrim, name, &reason))
    {
        TF_WARN("Unable to create UsdShadeShader due to an invalid location: %s", reason.c_str());
        return UsdShadeShader();
    }

    SdfPath shaderPath = materialPrim.GetPath().AppendChild(TfToken(name));
    UsdStagePtr stage = materialPrim.GetStage();

    UsdShadeShader shader = UsdShadeShader::Define(stage, shaderPath);
    shader.SetSourceAsset(mdlPath, _tokens->mdl);
    shader.SetSourceAssetSubIdentifier(module, _tokens->mdl);
    if (connectMaterialOutputs)
    {
        UsdShadeOutput shaderOutput = shader.CreateOutput(_tokens->out, SdfValueTypeNames->Token);
        material.CreateSurfaceOutput(_tokens->mdl).ConnectToSource(shaderOutput);
        material.CreateVolumeOutput(_tokens->mdl).ConnectToSource(shaderOutput);
        material.CreateDisplacementOutput(_tokens->mdl).ConnectToSource(shaderOutput);
    }
    return shader;
}

UsdShadeInput usdex::rtx::createMdlShaderInput(
    UsdShadeMaterial& material,
    const TfToken& name,
    const VtValue& value,
    const SdfValueTypeName& typeName,
    std::optional<const usdex::core::ColorSpace> colorSpace
)
{
    if (!material)
    {
        TF_WARN("Invalid UsdShadeMaterial, cannot create MDL shader input <%s>", name.GetText());
        return UsdShadeInput();
    }

    UsdShadeShader shaderPrim = usdex::rtx::computeEffectiveMdlSurfaceShader(material);
    if (!shaderPrim)
    {
        TF_WARN("Cannot create MDL shader input, no MDL shader found in UsdShadeMaterial <%s>", material.GetPath().GetAsString().c_str());
        return UsdShadeInput();
    }

    UsdShadeInput existingInput = shaderPrim.GetInput(name);
    if (existingInput && existingInput.GetTypeName() != typeName)
    {
        if (!::removeProperty(shaderPrim.GetPrim().GetStage(), shaderPrim.GetPrim().GetPath(), existingInput.GetFullName()))
        {
            TF_RUNTIME_ERROR(
                "Unable to create UsdShadeInput <%s> in material <%s> because input already exists as type <%s> in another layer",
                name.GetText(),
                material.GetPath().GetAsString().c_str(),
                existingInput.GetTypeName().GetAsToken().GetText()
            );
            return UsdShadeInput();
        }
    }
    else if (existingInput && existingInput.HasConnectedSource())
    {
        if (!existingInput.DisconnectSource())
        {
            TF_WARN(
                "Failure disconnecting the existing source in UsdShadeInput <%s> in material <%s>",
                name.GetText(),
                material.GetPath().GetAsString().c_str()
            );
        }
    }

    UsdShadeInput surfaceInput = shaderPrim.CreateInput(name, typeName);
    if (!surfaceInput)
    {
        TF_RUNTIME_ERROR("Unable to create UsdShadeInput <%s> in material <%s>", name.GetText(), material.GetPath().GetAsString().c_str());
        return UsdShadeInput();
    }

    surfaceInput.Set(value);
    const UsdAttribute& attr = surfaceInput.GetAttr();
    if (colorSpace.has_value())
    {
        attr.SetColorSpace(usdex::core::getColorSpaceToken(colorSpace.value()));
    }
    return surfaceInput;
}

UsdShadeShader usdex::rtx::computeEffectiveMdlSurfaceShader(const UsdShadeMaterial& material)
{
    if (!material)
    {
        return UsdShadeShader();
    }

    return material.ComputeSurfaceSource({ _tokens->mdl });
}

UsdShadeMaterial usdex::rtx::definePbrMaterial(
    UsdStagePtr stage,
    const SdfPath& path,
    const GfVec3f& color,
    const float opacity,
    const float roughness,
    const float metallic
)
{
    // Snap float error onto [0, 1] before the shader and the material interface are authored.
    GfVec3f colorToAuthor = color;
    snapColorToBounds(colorToAuthor, 0.0f, 1.0f);

    // Define the Preview Material first, as it validates the same set of criteria
    UsdShadeMaterial material = usdex::core::definePreviewMaterial(stage, path, colorToAuthor, opacity, roughness, metallic);
    if (!material)
    {
        // Do not report the reason as the function we called will have already logged the diagnostic for us.
        return UsdShadeMaterial();
    }

    // Define the surface shader to be used in the "mdl" rendering context
    static constexpr const char* s_mdlShaderName = "MDLShader";
    static const SdfAssetPath s_mdlAssetPath = SdfAssetPath(g_omniPbrAssetPath);
    UsdShadeShader mdlShader = usdex::rtx::createMdlShader(material, s_mdlShaderName, s_mdlAssetPath, _tokens->omniPbr);
    if (!mdlShader)
    {
        TF_RUNTIME_ERROR("Unable to define UsdShadeShader named \"%s\" as a child of \"%s\"", s_mdlShaderName, path.GetAsString().c_str());
        return UsdShadeMaterial();
    }

    // Expose inputs on the material that will be connected to the corresponding inputs on the surface shaders
    // This acts as a Material interface from which value changes will be reflected across multiple renderers
    UsdShadeInput materialColorInput = material.CreateInput(_tokens->materialColor, SdfValueTypeNames->Color3f);
    UsdShadeInput materialOpacityInput = material.CreateInput(_tokens->materialOpacity, SdfValueTypeNames->Float);
    UsdShadeInput materialRoughnessInput = material.CreateInput(_tokens->materialRoughness, SdfValueTypeNames->Float);
    UsdShadeInput materialMetallicInput = material.CreateInput(_tokens->materialMetallic, SdfValueTypeNames->Float);

    // Set limit metadata on the material interface.
    // The MDL Sdr registry may not be available, so these values mirror the bounds enforced by this function.
    // Color accepts values outside [0, 1], matching OmniPBR, so this input carries soft limits only.
    setLimitMetadata(
        materialColorInput, /* input */
        VtValue(), /* min */
        VtValue(), /* max */
        VtValue(GfVec3f(0.0f, 0.0f, 0.0f)), /* softMin */
        VtValue(GfVec3f(1.0f, 1.0f, 1.0f)) /* softMax */
    );
    setLimitMetadata(
        materialOpacityInput, /* input */
        VtValue(0.0f), /* min */
        VtValue(1.0f) /* max */
    );
    setLimitMetadata(
        materialRoughnessInput, /* input */
        VtValue(0.0f), /* min */
        VtValue(1.0f) /* max */
    );
    setLimitMetadata(
        materialMetallicInput, /* input */
        VtValue(0.0f), /* min */
        VtValue(1.0f) /* max */
    );

    // Set the supplied values on the material interface
    materialColorInput.Set(colorToAuthor);
    materialOpacityInput.Set(opacity);
    materialRoughnessInput.Set(roughness);
    materialMetallicInput.Set(metallic);

    // Create MDL shader inputs to produce a physically based rendering result with the supplied values
    // Inputs are either set or connected to the material interface
    mdlShader.CreateInput(_tokens->omniPbrAlbedoColor, SdfValueTypeNames->Color3f).ConnectToSource(materialColorInput);
    mdlShader.CreateInput(_tokens->omniPbrOpacity, SdfValueTypeNames->Float).ConnectToSource(materialOpacityInput);
    mdlShader.CreateInput(_tokens->omniPbrRoughness, SdfValueTypeNames->Float).ConnectToSource(materialRoughnessInput);
    mdlShader.CreateInput(_tokens->omniPbrMetallic, SdfValueTypeNames->Float).ConnectToSource(materialMetallicInput);

    // Enable opacity and set the required render settings if the material is not fully opaque
    if (opacity < 1.0f)
    {
        mdlShader.CreateInput(_tokens->omniPbrOpacityEnabled, SdfValueTypeNames->Bool).Set(true);
        setFractionalOpacity(stage);
    }

    // Create default shader inputs to produce a physically based rendering result with the supplied values. Note these will have already been
    // created when we called `definePreviewMaterial`. Since `CreateInput` will Get if it already exists, it is safe to call here, and protects
    // us incase the underlying implementation stops creating these directly.
    UsdShadeShader previewShader = usdex::core::computeEffectivePreviewSurfaceShader(material);
    previewShader.CreateInput(_tokens->usdPreviewSurfaceColor, SdfValueTypeNames->Color3f).ConnectToSource(materialColorInput);
    previewShader.CreateInput(_tokens->usdPreviewSurfaceOpacity, SdfValueTypeNames->Float).ConnectToSource(materialOpacityInput);
    previewShader.CreateInput(_tokens->usdPreviewSurfaceRoughness, SdfValueTypeNames->Float).ConnectToSource(materialRoughnessInput);
    previewShader.CreateInput(_tokens->usdPreviewSurfaceMetallic, SdfValueTypeNames->Float).ConnectToSource(materialMetallicInput);

    return material;
}

UsdShadeMaterial usdex::rtx::definePbrMaterial(
    UsdPrim parent,
    const std::string& name,
    const GfVec3f& color,
    const float opacity,
    const float roughness,
    const float metallic
)
{
    // Early out if the proposed prim location is invalid
    std::string reason;
    if (!usdex::core::isEditablePrimLocation(parent, name, &reason))
    {
        TF_RUNTIME_ERROR("Unable to define UsdShadeMaterial due to an invalid location: %s", reason.c_str());
        return UsdShadeMaterial();
    }

    // Call overloaded function
    UsdStageWeakPtr stage = parent.GetStage();
    const SdfPath path = parent.GetPath().AppendChild(TfToken(name));
    return usdex::rtx::definePbrMaterial(stage, path, color, opacity, roughness, metallic);
}

UsdShadeMaterial usdex::rtx::definePbrMaterial(UsdPrim prim, const GfVec3f& color, const float opacity, const float roughness, const float metallic)
{
    // Early out if the prim is not valid
    if (!prim)
    {
        TF_RUNTIME_ERROR("Unable to define UsdShadeMaterial on invalid prim");
        return UsdShadeMaterial();
    }

    TfToken originalType = prim.GetTypeName();
    // Material is NOT Xformable, so check if converting from Xform to non-Xformable
    if (originalType == pxr::UsdGeomTokens->Xform)
    {
        TF_RUNTIME_ERROR(
            "Cannot redefine at \"%s\" from \"Xform\" to \"Material\" because Material is not Xformable",
            prim.GetPath().GetAsString().c_str()
        );
        return UsdShadeMaterial();
    }

    // Warn if converting from non-Scope prims
    if (originalType != pxr::UsdGeomTokens->Scope && !originalType.IsEmpty())
    {
        TF_WARN(
            "Redefining prim at \"%s\" from type \"%s\" to \"Material\". Expected original type to be \"\" or \"Scope\".",
            prim.GetPath().GetAsString().c_str(),
            originalType.GetText()
        );
    }

    // Call the stage/path version
    UsdStageWeakPtr stage = prim.GetStage();
    const SdfPath& path = prim.GetPath();
    return usdex::rtx::definePbrMaterial(stage, path, color, opacity, roughness, metallic);
}

bool usdex::rtx::addEmissiveColorToPbrMaterial(UsdShadeMaterial& material, const GfVec3f& color, const float intensity)
{
    if (!verifyValidOmniPbrMaterial(material))
    {
        return false;
    }

    // RTX emission is limited to [0, 1]. Snap float error onto that range before the range checks.
    GfVec3f colorToAuthor = color;
    snapColorToBounds(colorToAuthor, 0.0f, 1.0f);
    if (colorToAuthor[0] < 0.0f || colorToAuthor[1] < 0.0f || colorToAuthor[2] < 0.0f)
    {
        const std::string
            r = TfStringPrintf("Color value (%f, %f, %f) is invalid: each component must be at least 0.0.", color[0], color[1], color[2]);
        TF_RUNTIME_ERROR(
            "Unable to add emissive color to PBR material at \"%s\" due to an invalid shader parameter value: %s",
            material.GetPath().GetAsString().c_str(),
            r.c_str()
        );
        return false;
    }
    if (colorToAuthor[0] > 1.0f || colorToAuthor[1] > 1.0f || colorToAuthor[2] > 1.0f)
    {
        const std::string r = TfStringPrintf("Color value (%f, %f, %f) is invalid: each component must be at most 1.0.", color[0], color[1], color[2]);
        TF_RUNTIME_ERROR(
            "Unable to add emissive color to PBR material at \"%s\" due to an invalid shader parameter value: %s",
            material.GetPath().GetAsString().c_str(),
            r.c_str()
        );
        return false;
    }
    if (intensity < 0.0)
    {
        const std::string reason = TfStringPrintf("Intensity value %g is invalid: must be at least 0.0 (no upper bound).", intensity);
        TF_RUNTIME_ERROR(
            "Unable to add emissive color to PBR material at \"%s\" due to an invalid shader parameter value: %s",
            material.GetPath().GetAsString().c_str(),
            reason.c_str()
        );
        return false;
    }

    if (!usdex::core::addEmissiveColorToPreviewMaterial(material, colorToAuthor))
    {
        // Do not report the reason as the function we called will have already logged the diagnostic for us.
        return false;
    }

    UsdShadeShader mdlShader = usdex::rtx::computeEffectiveMdlSurfaceShader(material);

    // Expose inputs on the material that will be connected to the corresponding inputs on the surface shaders
    // This acts as a Material interface from which value changes will be reflected across multiple renderers
    UsdShadeInput materialEmissiveColorInput = material.CreateInput(_tokens->materialEmissiveColor, SdfValueTypeNames->Color3f);
    UsdShadeInput materialEmissiveEnableInput = material.CreateInput(_tokens->materialEmissiveEnable, SdfValueTypeNames->Bool);
    UsdShadeInput materialEmissiveIntensityInput = material.CreateInput(_tokens->materialEmissiveIntensity, SdfValueTypeNames->Float);

    // Set limit metadata on the material interface
    setLimitMetadata(
        materialEmissiveColorInput, /* input */
        VtValue(GfVec3f(0.0f, 0.0f, 0.0f)), /* min */
        VtValue(GfVec3f(1.0f, 1.0f, 1.0f)) /* max */
    );
    setLimitMetadata(
        materialEmissiveIntensityInput, /* input */
        VtValue(0.0f), /* min */
        VtValue(), /* max */
        VtValue(), /* softMin */
        VtValue(1000.0f) /* softMax */
    );

    // Set the supplied values on the material interface
    materialEmissiveColorInput.Set(colorToAuthor);
    materialEmissiveEnableInput.Set(true);
    materialEmissiveIntensityInput.Set(intensity);

    // Create MDL shader inputs to produce a physically based rendering result with the supplied values
    // Inputs are either set or connected to the material interface
    mdlShader.CreateInput(_tokens->omniPbrEmissiveColor, SdfValueTypeNames->Color3f).ConnectToSource(materialEmissiveColorInput);
    mdlShader.CreateInput(_tokens->omniPbrEmissiveEnableEmission, SdfValueTypeNames->Bool).ConnectToSource(materialEmissiveEnableInput);
    mdlShader.CreateInput(_tokens->omniPbrEmissiveIntensity, SdfValueTypeNames->Float).ConnectToSource(materialEmissiveIntensityInput);

    // Create preview shader inputs to produce a physically based rendering result with the supplied values
    UsdShadeShader previewShader = usdex::core::computeEffectivePreviewSurfaceShader(material);
    previewShader.CreateInput(_tokens->usdPreviewSurfaceEmissiveColor, SdfValueTypeNames->Color3f).ConnectToSource(materialEmissiveColorInput);

    return true;
}

bool usdex::rtx::addColorTextureToPbrMaterial(UsdShadeMaterial& material, const SdfAssetPath& texturePath)
{
    if (!verifyValidOmniPbrMaterial(material, texturePath))
    {
        return false;
    }

    if (!usdex::core::addColorTextureToPreviewMaterial(material, texturePath))
    {
        // Do not report the reason as the function we called will have already logged the diagnostic for us.
        return false;
    }

    // Because we have a texture, remove this "Color" material input that USDEX created
    // Copy the value and set it to the MDL color input
    GfVec3f color(1.0f);
    UsdShadeInput matColorInput = material.GetInput(_tokens->materialColor);
    if (matColorInput)
    {
        matColorInput.Get<GfVec3f>(&color);
        createMdlShaderInput(material, _tokens->omniPbrAlbedoColor, VtValue(color), SdfValueTypeNames->Color3f);
        ::removeProperty(material.GetPrim().GetStage(), material.GetPrim().GetPath(), _tokens->materialColorInputs);
    }
    UsdShadeInput matTextureInput = ::createMaterialLinkedMdlFileInput(
        material,
        _tokens->materialDiffuseTexture,
        _tokens->omniPbrDiffuseTexture,
        texturePath,
        _tokens->colorSpaceAuto
    );

    // Connect the texture shader to the material interface. Note this makes unchecked assumptions about the behavior of `definePreviewMaterial`
    // and `addColorTextureToPreviewMaterial` in the core library. If those implementations change, this code needs to be adjusted to match.
    UsdShadeShader previewSurface = usdex::core::computeEffectivePreviewSurfaceShader(material);
    UsdShadeConnectionSourceInfo info = previewSurface.GetInput(_tokens->usdPreviewSurfaceColor).GetConnectedSources()[0];
    info.source.GetInput(_tokens->usdPreviewSurfaceFile).ConnectToSource(matTextureInput);

    return true;
}

bool usdex::rtx::addDiffuseTextureToPbrMaterial(UsdShadeMaterial& material, const SdfAssetPath& texturePath)
{
    return usdex::rtx::addColorTextureToPbrMaterial(material, texturePath);
}

bool usdex::rtx::addNormalTextureToPbrMaterial(UsdShadeMaterial& material, const SdfAssetPath& texturePath)
{
    if (!verifyValidOmniPbrMaterial(material, texturePath))
    {
        return false;
    }

    if (!usdex::core::addNormalTextureToPreviewMaterial(material, texturePath))
    {
        // Do not report the reason as the function we called will have already logged the diagnostic for us.
        return false;
    }

    UsdShadeInput matTextureInput = ::createMaterialLinkedMdlFileInput(
        material,
        _tokens->materialNormalTexture,
        _tokens->omniPbrNormalTexture,
        texturePath,
        _tokens->colorSpaceRaw
    );

    // Connect the texture shader to the material interface. Note this makes unchecked assumptions about the behavior of `definePreviewMaterial`
    // and `addNormalTextureToPreviewMaterial` in the core library. If those implementations change, this code needs to be adjusted to match.
    UsdShadeShader previewSurface = usdex::core::computeEffectivePreviewSurfaceShader(material);
    UsdShadeConnectionSourceInfo info = previewSurface.GetInput(_tokens->usdPreviewSurfaceNormal).GetConnectedSources()[0];
    info.source.GetInput(_tokens->usdPreviewSurfaceFile).ConnectToSource(matTextureInput);

    return true;
}

bool usdex::rtx::addOpacityTextureToPbrMaterial(UsdShadeMaterial& material, const SdfAssetPath& texturePath)
{
    if (!verifyValidOmniPbrMaterial(material, texturePath))
    {
        return false;
    }

    if (!usdex::core::addOpacityTextureToPreviewMaterial(material, texturePath))
    {
        // Do not report the reason as the function we called will have already logged the diagnostic for us.
        return false;
    }

    std::vector<TfTokenValuePair> tokenValuePairs = {
        { _tokens->omniPbrOpacityEnabled, VtValue(true), SdfValueTypeNames->Bool },
        { _tokens->omniPbrOpacityTextureEnabled, VtValue(true), SdfValueTypeNames->Bool },
        { _tokens->omniPbrOpacityThreshold, VtValue(std::numeric_limits<float>::epsilon()), SdfValueTypeNames->Float }
    };

    return addSingleChannelTextureToPbrMaterial(
        material,
        texturePath,
        _tokens->materialOpacity,
        _tokens->materialOpacityInputs,
        _tokens->materialOpacityTexture,
        _tokens->omniPbrOpacity,
        tokenValuePairs,
        _tokens->omniPbrOpacityTexture,
        _tokens->usdPreviewSurfaceOpacity
    );
}

bool usdex::rtx::addRoughnessTextureToPbrMaterial(UsdShadeMaterial& material, const SdfAssetPath& texturePath)
{
    if (!verifyValidOmniPbrMaterial(material, texturePath))
    {
        return false;
    }

    if (!usdex::core::addRoughnessTextureToPreviewMaterial(material, texturePath))
    {
        // Do not report the reason as the function we called will have already logged the diagnostic for us.
        return false;
    }

    std::vector<TfTokenValuePair> tokenValuePairs = { { _tokens->omniPbrRoughnessTextureInfluence, VtValue(1.0f), SdfValueTypeNames->Float } };

    return addSingleChannelTextureToPbrMaterial(
        material,
        texturePath,
        _tokens->materialRoughness,
        _tokens->materialRoughnessInputs,
        _tokens->materialRoughnessTexture,
        _tokens->omniPbrRoughness,
        tokenValuePairs,
        _tokens->omniPbrRoughnessTexture,
        _tokens->usdPreviewSurfaceRoughness
    );
}

bool usdex::rtx::addMetallicTextureToPbrMaterial(UsdShadeMaterial& material, const SdfAssetPath& texturePath)
{
    if (!verifyValidOmniPbrMaterial(material, texturePath))
    {
        return false;
    }

    if (!usdex::core::addMetallicTextureToPreviewMaterial(material, texturePath))
    {
        // Do not report the reason as the function we called will have already logged the diagnostic for us.
        return false;
    }

    std::vector<TfTokenValuePair> tokenValuePairs = { { _tokens->omniPbrMetallicTextureInfluence, VtValue(1.0f), SdfValueTypeNames->Float } };

    return addSingleChannelTextureToPbrMaterial(
        material,
        texturePath,
        _tokens->materialMetallic,
        _tokens->materialMetallicInputs,
        _tokens->materialMetallicTexture,
        _tokens->omniPbrMetallic,
        tokenValuePairs,
        _tokens->omniPbrMetallicTexture,
        _tokens->usdPreviewSurfaceMetallic
    );
}

bool usdex::rtx::addOrmTextureToPbrMaterial(UsdShadeMaterial& material, const SdfAssetPath& texturePath)
{
    if (!verifyValidOmniPbrMaterial(material, texturePath))
    {
        return false;
    }

    if (!usdex::core::addOrmTextureToPreviewMaterial(material, texturePath))
    {
        // Do not report the reason as the function we called will have already logged the diagnostic for us.
        return false;
    }

    // Because we have a texture, remove the "Metallic" & "Roughness" material inputs that USDEX created
    // Copy the values first and set it to the MDL shader inputs
    float metallic = 0.0f;
    UsdShadeInput input = material.GetInput(_tokens->materialMetallic);
    if (input)
    {
        input.Get<float>(&metallic);
        createMdlShaderInput(material, _tokens->omniPbrMetallic, VtValue(metallic), SdfValueTypeNames->Float);
        ::removeProperty(material.GetPrim().GetStage(), material.GetPrim().GetPath(), _tokens->materialMetallicInputs);
    }

    float roughness = 0.5f;
    input = material.GetInput(_tokens->materialRoughness);
    if (input)
    {
        input.Get<float>(&roughness);
        createMdlShaderInput(material, _tokens->omniPbrRoughness, VtValue(roughness), SdfValueTypeNames->Float);
        ::removeProperty(material.GetPrim().GetStage(), material.GetPrim().GetPath(), _tokens->materialRoughnessInputs);
    }

    // These need to be set for MDL to use an ORM map
    createMdlShaderInput(material, _tokens->omniPbrRoughnessTextureInfluence, VtValue(1.0f), SdfValueTypeNames->Float);
    createMdlShaderInput(material, _tokens->omniPbrMetallicTextureInfluence, VtValue(1.0f), SdfValueTypeNames->Float);
    createMdlShaderInput(material, _tokens->omniPbrOrmTextureEnabled, VtValue(true), SdfValueTypeNames->Bool);
    UsdShadeInput matTextureInput = ::createMaterialLinkedMdlFileInput(
        material,
        _tokens->materialOrmTexture,
        _tokens->omniPbrOrmTexture,
        texturePath,
        _tokens->colorSpaceRaw
    );

    // Connect the texture shader to the material interface. Note this makes unchecked assumptions about the behavior of `definePreviewMaterial`
    // and `addOrmTextureToPreviewMaterial` in the core library. If those implementations change, this code needs to be adjusted to match.
    UsdShadeShader previewSurface = usdex::core::computeEffectivePreviewSurfaceShader(material);
    UsdShadeConnectionSourceInfo info = previewSurface.GetInput(_tokens->usdPreviewSurfaceOcclusion).GetConnectedSources()[0];
    info.source.GetInput(_tokens->usdPreviewSurfaceFile).ConnectToSource(matTextureInput);

    return true;
}

bool usdex::rtx::addEmissiveTextureToPbrMaterial(UsdShadeMaterial& material, const SdfAssetPath& texturePath, const float intensity)
{
    if (!verifyValidOmniPbrMaterial(material, texturePath))
    {
        return false;
    }

    if (!usdex::core::addEmissiveTextureToPreviewMaterial(material, texturePath))
    {
        // Do not report the reason as the function we called will have already logged the diagnostic for us.
        return false;
    }

    // Because we have a texture, remove this "Color" material input that USDEX created
    // Copy the value and set it to the MDL color input
    GfVec3f color(1.0f);
    UsdShadeInput matEmissiveColorInput = material.GetInput(_tokens->materialEmissiveColor);
    if (matEmissiveColorInput)
    {
        matEmissiveColorInput.Get<GfVec3f>(&color);
        createMdlShaderInput(material, _tokens->omniPbrEmissiveColor, VtValue(color), SdfValueTypeNames->Color3f);
        ::removeProperty(material.GetPrim().GetStage(), material.GetPrim().GetPath(), _tokens->materialEmissiveColorInputs);
    }

    UsdShadeInput matTextureInput = ::createMaterialLinkedMdlFileInput(
        material,
        _tokens->materialEmissiveTexture,
        _tokens->omniPbrEmissiveTexture,
        texturePath,
        _tokens->colorSpaceAuto
    );

    // Connect the texture shader to the material interface. Note this makes unchecked assumptions about the behavior of `definePreviewMaterial`
    // and `addEmissiveTextureToPreviewMaterial` in the core library. If those implementations change, this code needs to be adjusted to match.
    UsdShadeShader previewSurface = usdex::core::computeEffectivePreviewSurfaceShader(material);
    UsdShadeConnectionSourceInfo info = previewSurface.GetInput(_tokens->usdPreviewSurfaceEmissiveColor).GetConnectedSources()[0];
    info.source.GetInput(_tokens->usdPreviewSurfaceFile).ConnectToSource(matTextureInput);

    // Create or reuse the material interface input that drives OmniPBR's emission_intensity, then set the supplied intensity.
    // This overwrites any value previously authored by addEmissiveColorToPbrMaterial().
    UsdShadeShader mdlShader = usdex::rtx::computeEffectiveMdlSurfaceShader(material);

    UsdShadeInput materialEmissiveEnableInput = material.CreateInput(_tokens->materialEmissiveEnable, SdfValueTypeNames->Bool);
    UsdShadeInput materialEmissiveIntensityInput = material.CreateInput(_tokens->materialEmissiveIntensity, SdfValueTypeNames->Float);

    // Set the supplied values on the material interface
    materialEmissiveEnableInput.Set(true);
    materialEmissiveIntensityInput.Set(intensity);

    mdlShader.CreateInput(_tokens->omniPbrEmissiveEnableEmission, SdfValueTypeNames->Bool).ConnectToSource(materialEmissiveEnableInput);
    mdlShader.CreateInput(_tokens->omniPbrEmissiveIntensity, SdfValueTypeNames->Float).ConnectToSource(materialEmissiveIntensityInput);

    return true;
}

UsdShadeMaterial usdex::rtx::defineGlassMaterial(
    UsdStagePtr stage,
    const SdfPath& path,
    const GfVec3f& color,
    const float indexOfRefraction,
    const float roughness
)
{
    // Snap float error onto [0, 1] before defineGlassPreviewMaterial validates and before the interface is authored.
    GfVec3f colorToAuthor = color;
    snapColorToBounds(colorToAuthor, 0.0f, 1.0f);

    // Define the Preview Material first -- it validates location, parameter ranges, and creates the UPS shader network
    UsdShadeMaterial material = usdex::core::defineGlassPreviewMaterial(stage, path, colorToAuthor, indexOfRefraction, roughness);
    if (!material)
    {
        return UsdShadeMaterial();
    }

    // Define the surface shader to be used in the "mdl" rendering context
    static const std::string mdlShaderName = "MDLShader";
    const SdfAssetPath mdlAssetPath = SdfAssetPath("OmniGlass.mdl");
    UsdShadeShader mdlShader = usdex::rtx::createMdlShader(material, mdlShaderName, mdlAssetPath, _tokens->omniGlass);
    if (!mdlShader)
    {
        TF_RUNTIME_ERROR("Unable to define UsdShadeShader named \"%s\" as a child of \"%s\"", mdlShaderName.c_str(), path.GetAsString().c_str());
        return UsdShadeMaterial();
    }

    // Expose inputs on the material that will be connected to the corresponding inputs on the surface shaders
    // This acts as a Material interface from which value changes will be reflected across multiple renderers
    UsdShadeInput materialColorInput = material.CreateInput(_tokens->materialColor, SdfValueTypeNames->Color3f);
    UsdShadeInput materialIorInput = material.CreateInput(_tokens->materialIor, SdfValueTypeNames->Float);
    UsdShadeInput materialRoughnessInput = material.CreateInput(_tokens->materialRoughness, SdfValueTypeNames->Float);
    UsdShadeInput materialOpacityInput = material.CreateInput(_tokens->usdPreviewSurfaceOpacity, SdfValueTypeNames->Float);

    // Set limit metadata on the material interface.
    // The MDL Sdr registry may not be available, so these values mirror the enforced bounds and OmniGlass UI guidance.
    setLimitMetadata(
        materialColorInput, /* input */
        VtValue(GfVec3f(0.0f, 0.0f, 0.0f)), /* min */
        VtValue(GfVec3f(1.0f, 1.0f, 1.0f)) /* max */
    );
    setLimitMetadata(
        materialIorInput, /* input */
        VtValue(1.0f), /* min */
        VtValue(), /* max */
        VtValue(), /* softMin */
        VtValue(4.0f) /* softMax */
    );
    setLimitMetadata(
        materialRoughnessInput, /* input */
        VtValue(0.0f), /* min */
        VtValue(1.0f) /* max */
    );
    setLimitMetadata(
        materialOpacityInput, /* input */
        VtValue(0.0f), /* min */
        VtValue(1.0f) /* max */
    );

    // Set the supplied values on the material interface
    materialColorInput.Set(colorToAuthor);
    materialIorInput.Set(indexOfRefraction);
    materialRoughnessInput.Set(roughness);
    materialOpacityInput.Set(0.2f);

    // Create MDL shader inputs and connect them to the material interface
    mdlShader.CreateInput(_tokens->omniGlassColor, SdfValueTypeNames->Color3f).ConnectToSource(materialColorInput);
    mdlShader.CreateInput(_tokens->omniGlassIor, SdfValueTypeNames->Float).ConnectToSource(materialIorInput);
    mdlShader.CreateInput(_tokens->omniGlassFrostingRoughness, SdfValueTypeNames->Float).ConnectToSource(materialRoughnessInput);

    // Create default shader inputs and connect them to the material interface
    // The Preview Surface "opacity" input is connected to the material interface so that the color is incorporated
    UsdShadeShader previewShader = usdex::core::computeEffectivePreviewSurfaceShader(material);
    previewShader.CreateInput(_tokens->usdPreviewSurfaceColor, SdfValueTypeNames->Color3f).ConnectToSource(materialColorInput);
    previewShader.CreateInput(_tokens->usdPreviewSurfaceIor, SdfValueTypeNames->Float).ConnectToSource(materialIorInput);
    previewShader.CreateInput(_tokens->usdPreviewSurfaceRoughness, SdfValueTypeNames->Float).ConnectToSource(materialRoughnessInput);
    previewShader.CreateInput(_tokens->usdPreviewSurfaceOpacity, SdfValueTypeNames->Float).ConnectToSource(materialOpacityInput);

    return material;
}

UsdShadeMaterial usdex::rtx::defineGlassMaterial(
    UsdPrim parent,
    const std::string& name,
    const GfVec3f& color,
    const float indexOfRefraction,
    const float roughness
)
{
    // Early out if the proposed prim location is invalid
    std::string reason;
    if (!usdex::core::isEditablePrimLocation(parent, name, &reason))
    {
        TF_RUNTIME_ERROR("Unable to define UsdShadeMaterial due to an invalid location: %s", reason.c_str());
        return UsdShadeMaterial();
    }

    // Call overloaded function
    UsdStageWeakPtr stage = parent.GetStage();
    const SdfPath path = parent.GetPath().AppendChild(TfToken(name));
    return usdex::rtx::defineGlassMaterial(stage, path, color, indexOfRefraction, roughness);
}

UsdShadeMaterial usdex::rtx::defineGlassMaterial(UsdPrim prim, const GfVec3f& color, const float indexOfRefraction, const float roughness)
{

    // Early out if the prim is not valid
    if (!prim)
    {
        TF_RUNTIME_ERROR("Unable to define UsdShadeMaterial on invalid prim");
        return UsdShadeMaterial();
    }

    TfToken originalType = prim.GetTypeName();
    // Material is NOT Xformable, so check if converting from Xform to non-Xformable
    if (originalType == pxr::UsdGeomTokens->Xform)
    {
        TF_RUNTIME_ERROR(
            "Cannot redefine at \"%s\" from \"Xform\" to \"Material\" because Material is not Xformable",
            prim.GetPath().GetAsString().c_str()
        );
        return UsdShadeMaterial();
    }

    // Warn if converting from non-Scope prims
    if (originalType != pxr::UsdGeomTokens->Scope && !originalType.IsEmpty())
    {
        TF_WARN(
            "Redefining prim at \"%s\" from type \"%s\" to \"Material\". Expected original type to be \"\" or \"Scope\".",
            prim.GetPath().GetAsString().c_str(),
            originalType.GetText()
        );
    }

    // Call the stage/path version
    UsdStageWeakPtr stage = prim.GetStage();
    const SdfPath& path = prim.GetPath();
    return usdex::rtx::defineGlassMaterial(stage, path, color, indexOfRefraction, roughness);
}
