# SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The logic shared by the classes of a binaryless schema's Python package.

The compiled Python bindings of a codeful schema call into its C++ library, which in turn relies on protected
``UsdSchemaBase`` helpers that OpenUSD's Python bindings do not expose. This module reproduces that behavior with
OpenUSD's public Python API, so that the generated classes behave as the compiled ones do.
"""

import functools
import sys
import warnings
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple, TypeVar, Union

from pxr import Sdf, Tf, Usd

_scratchStage: Optional[Usd.Stage] = None
_scratchAttributes: Dict[str, Usd.Attribute] = {}


def castToType(value: Any, typeName: Sdf.ValueTypeName) -> Tuple[bool, Any]:
    """Convert a Python value to the value type of ``typeName``, as the compiled bindings do before authoring it

    The compiled bindings convert with ``UsdPythonToSdfType``, which OpenUSD does not expose to Python. ``Usd.Attribute.Set()``
    converts values the same way, so this sets the value on a scratch attribute of the same type and reads it back.

    Returns:
        Whether the value converted, and the converted value.
    """
    global _scratchStage
    if _scratchStage is None:
        _scratchStage = Usd.Stage.CreateInMemory()
        # an attribute of each value type, created at once, as creating each on its first use costs a change notice
        valueTypes = [getattr(Sdf.ValueTypeNames, name) for name in dir(Sdf.ValueTypeNames) if not name.startswith("_")]
        valueTypes = [valueType for valueType in valueTypes if isinstance(valueType, Sdf.ValueTypeName)]
        with Sdf.ChangeBlock():
            primSpec = Sdf.CreatePrimInLayer(_scratchStage.GetRootLayer(), "/Scratch")
            for index, valueType in enumerate(valueTypes):
                Sdf.AttributeSpec(primSpec, f"value{index}", valueType, Sdf.VariabilityVarying, declaresCustom=True)
        prim = _scratchStage.GetPrimAtPath("/Scratch")
        _scratchAttributes.update((str(valueType), prim.GetAttribute(f"value{index}")) for index, valueType in enumerate(valueTypes))
    key = str(typeName)
    attr = _scratchAttributes.get(key)
    if attr is None:
        # a value type that a plugin registers
        attr = _scratchStage.GetPrimAtPath("/Scratch").CreateAttribute(f"value{len(_scratchAttributes)}", typeName, custom=True)
        _scratchAttributes[key] = attr
    try:
        if not attr.Set(value):
            return False, None
    except Tf.ErrorException:
        return False, None
    return True, attr.Get()


def _isEqual(left: Any, right: Any) -> bool:
    result = left == right
    if isinstance(result, bool):
        return result
    # some value types, e.g. numpy arrays, compare element-wise
    try:
        return bool(all(result))
    except TypeError:
        return bool(result)


def createAttr(
    schema: Usd.SchemaBase,
    name: str,
    typeName: Sdf.ValueTypeName,
    custom: bool,
    variability: Sdf.Variability,
    defaultValue: Any,
    writeSparsely: bool,
) -> Usd.Attribute:
    """Create a schema attribute & author its default value, as ``UsdSchemaBase::_CreateAttr()`` does for codeful schemas

    When ``writeSparsely`` is true, a value equal to the schema's fallback is not authored.
    """
    prim = schema.GetPrim()
    if writeSparsely and not custom:
        # only create a property spec if it will hold a value other than the fallback
        attr = prim.GetAttribute(name)
        if defaultValue is None:
            return attr
        if attr and not attr.HasAuthoredValue():
            fallback = attr.Get()
            if fallback is not None:
                converted, value = castToType(defaultValue, typeName)
                if converted and type(fallback) is type(value) and _isEqual(fallback, value):
                    return attr

    attr = prim.CreateAttribute(name, typeName, custom, variability)
    if attr and defaultValue is not None:
        attr.Set(defaultValue)
    return attr


def isTypedCompatible(schema: Usd.SchemaBase, tfType: Tf.Type) -> bool:
    """Whether a typed schema object holds a prim of its type, as ``UsdTyped`` determines for codeful schemas"""
    prim = schema.GetPrim()
    return bool(prim) and not tfType.isUnknown and prim.IsA(tfType)


def isAPICompatible(schema: Usd.SchemaBase, tfType: Tf.Type, kind: Usd.SchemaKind, instanceName: str = "") -> bool:
    """Whether an API schema object holds a prim it applies to, as ``UsdAPISchemaBase`` determines for codeful schemas"""
    prim = schema.GetPrim()
    if not prim:
        return False
    if kind == Usd.SchemaKind.MultipleApplyAPI:
        return bool(instanceName) and not tfType.isUnknown and prim.HasAPI(tfType, instanceName)
    if kind == Usd.SchemaKind.SingleApplyAPI:
        return not tfType.isUnknown and prim.HasAPI(tfType)
    return True


def getSchemaClassPrimDefinition(schemaName: str, kind: Usd.SchemaKind) -> Union[Usd.PrimDefinition, None]:
    """The prim definition of a schema, as ``UsdSchemaBase::GetSchemaClassPrimDefinition()`` returns for codeful schemas"""
    registry = Usd.SchemaRegistry()
    if kind in (Usd.SchemaKind.SingleApplyAPI, Usd.SchemaKind.MultipleApplyAPI):
        return registry.FindAppliedAPIPrimDefinition(schemaName)
    return registry.FindConcretePrimDefinition(schemaName)


def schemaRepr(qualifiedName: str, schema: Usd.SchemaBase, instanceName: Union[str, None] = None) -> str:
    """The repr of a schema object, as the compiled bindings format it"""
    if instanceName is None:
        return f"{qualifiedName}({schema.GetPrim()!r})"
    return f"{qualifiedName}({schema.GetPrim()!r}, '{instanceName!r}')"


def getSchemaAttributeNames(localNames: Sequence[str], inheritedNames: Sequence[str], includeInherited: bool) -> List[str]:
    """The attribute names of a schema, as ``GetSchemaAttributeNames()`` returns them for codeful schemas"""
    return [*inheritedNames, *localNames] if includeInherited else list(localNames)


# The helpers of multiple-apply schemas, which usdexGenSchema omits from the packages of libraries without any


def getInstanceName(schema: Usd.SchemaBase) -> str:
    """The instance name of a multiple-apply schema object, as ``GetName()`` returns it for codeful schemas"""
    # Usd.SchemaBase raises when an attribute is read from a schema object on an invalid prim, except for dunder names
    return object.__getattribute__(schema, "_instanceName")


def makeInstanceNames(names: Sequence[str], instanceName: str) -> List[str]:
    """Substitute the instance name into a multiple-apply schema's property name templates"""
    if not instanceName:
        return list(names)
    return [Usd.SchemaRegistry.MakeMultipleApplyNameInstance(name, instanceName) for name in names]


def getMultipleApplyInstanceNames(prim: Usd.Prim, schemaName: str) -> List[str]:
    """The instance names of a multiple-apply schema applied to a prim, as codeful schemas find them for ``GetAll()``"""
    instanceNames = []
    for appliedSchema in prim.GetAppliedSchemas():
        typeName, instanceName = Usd.SchemaRegistry.GetTypeNameAndInstance(appliedSchema)
        if typeName == schemaName:
            instanceNames.append(instanceName)
    return instanceNames


def isMultipleApplyPath(path: Union[Sdf.Path, str], namespacePrefix: str, propertyNames: Sequence[str]) -> Tuple[bool, str]:
    """Whether a path is the property path of a multiple-apply schema instance, as codeful schemas determine for ``Is<Name>Path()``

    Returns:
        Whether it is, and the instance name if so.
    """
    path = Sdf.Path(path)
    if not path.IsPropertyPath():
        return False, ""
    propertyName = path.name
    tokens = Sdf.Path.TokenizeIdentifier(propertyName)
    # The base name of the path can't be one of the schema properties
    baseNames = [Usd.SchemaRegistry.GetMultipleApplyNameTemplateBaseName(name) for name in propertyNames]
    if tokens[-1] in baseNames:
        return False, ""
    if len(tokens) >= 2 and tokens[0] == namespacePrefix:
        return True, propertyName[len(namespacePrefix) + 1 :]
    return False, ""


def getArguments(args: Sequence[Any], kwargs: Dict[str, Any], names: Sequence[str]) -> Tuple[Any, ...]:
    """Match the arguments of an overloaded method to one of its signatures, as the compiled bindings do"""
    values = list(args)
    for name in names[len(values) :]:
        if name in kwargs:
            values.append(kwargs.pop(name))
    if kwargs or len(values) != len(names):
        raise TypeError(f"Expected the arguments ({', '.join(names)})")
    return tuple(values)


def checkMultipleApplyArguments(prim: Any, name: Any) -> None:
    """Raise the error the compiled bindings raise when a multiple-apply schema is constructed with only one of its arguments"""
    if (prim is None) != (name is None):
        raise TypeError("A multiple-apply schema is constructed with both a prim (or schema object) and an instance name, or with neither")


# The helpers of deprecated schemas & properties, which usdexGenSchema omits from the packages of libraries without any


_Deprecated = TypeVar("_Deprecated")


def _warnDeprecated(message: str) -> None:
    # attributed to the first caller outside of this package, e.g. to the caller of Apply() rather than to Apply()
    frame = sys._getframe()
    stacklevel = 1
    while frame.f_back is not None and frame.f_globals.get("__package__") == __package__:
        frame = frame.f_back
        stacklevel += 1
    warnings.warn(message, DeprecationWarning, stacklevel=stacklevel)


def _deprecatedFunction(function: Callable[..., Any], message: str) -> Callable[..., Any]:
    @functools.wraps(function)
    def deprecatedFunction(*args: Any, **kwargs: Any) -> Any:
        _warnDeprecated(message)
        return function(*args, **kwargs)

    setattr(deprecatedFunction, "__deprecated__", message)
    return deprecatedFunction


def deprecated(message: str) -> Callable[[_Deprecated], _Deprecated]:
    """Mark a schema class or an accessor as deprecated, which issues a ``DeprecationWarning`` with ``message`` where it is used

    As with ``warnings.deprecated`` in Python 3.13, the warning is attributed to the code that uses it, and ``__deprecated__`` holds the message.
    A schema class warns when it is constructed, including by its ``Get()``, ``Apply()`` & ``Define()`` methods, and when its ``CanApply()`` is
    called. Unlike ``warnings.deprecated``, the classes that inherit from it do not warn.
    """

    def decorate(target: Any) -> Any:
        if not isinstance(target, type):
            return _deprecatedFunction(target, message)
        init = target.__init__

        @functools.wraps(init)
        def __init__(self: Any, *args: Any, **kwargs: Any) -> None:
            if type(self) is target:
                _warnDeprecated(message)
            init(self, *args, **kwargs)

        target.__init__ = __init__
        canApply = target.__dict__.get("CanApply")
        if isinstance(canApply, staticmethod):
            target.CanApply = staticmethod(_deprecatedFunction(canApply.__func__, message))
        target.__deprecated__ = message
        return target

    return decorate
