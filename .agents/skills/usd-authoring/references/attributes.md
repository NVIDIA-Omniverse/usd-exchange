<!-- SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved. -->
<!-- SPDX-License-Identifier: Apache-2.0 -->

# Reference: Schema-defined Attributes

`SKILL.md` (rules) is in context. Header: `usdex/core/AttributeAlgo.h`. Covers authoring values on attributes declared by a typed or applied API schema, once the prim exists via a `define*` helper.

## Functions

| Function | Use |
| --- | --- |
| `setEffectiveAttributeValue(prim, name, value)` | Author `value` on the already-declared attribute `name` only when it differs from the schema fallback. Returns `False` (with a runtime error) if the attribute is not in the prim's composed definition. |

`name` is the attribute's name exactly as its schema declares it, namespaces included (`physics:mass`, `inputs:intensity`), so it is a literal you read off the schema rather than a name you allocate. Pass a plain `str` in Python — there is no `Tf.Token` type — or a `TfToken` in C++. The value must match the attribute's `SdfValueTypeName` or be trivially convertible (`double` → `float`); Python accepts a `list` for array-typed attributes. Reach for the `PrimvarData` helpers for primvars instead.

This is the right call even when the schema is code-generated and offers `CreateIntensityAttr()` / `GetIntensityAttr()`. There is no time argument, so it authors at default time only — keep using the generated accessors (or raw `Usd.Attribute`) for time samples, connections, and metadata.

A connection beats a value, and this function does not check for one: if the target attribute is already connected, the write is accepted and returns `True`, but consumers resolve the value through the connection and never read the local opinion. Author the value at the source the connection points at instead. Shader inputs are where this comes up — see `references/materials.md`.

## Why it matters

Sparse layers compose better and diff smaller. When the supplied value equals the schema fallback, the function does the right thing per case rather than writing a redundant opinion:

| Existing state | Result |
| --- | --- |
| No authored opinion | Nothing authored — the edit target stays sparse. |
| Authored in a weaker layer | Blocked via `Usd.Attribute.Block()`, so the fallback wins. |
| Authored in the current edit target | Cleared via `Usd.Attribute.Clear()`. |

An empty / invalid sentinel value also blocks the attribute. To drop an opinion from the current edit target *without* shadowing weaker layers, call `Usd.Attribute.Clear()` directly instead.

This is most valuable with codeless schemas, which generate no accessors or token constants — there is no `CreateFooAttr()` to call, so the alternative is a raw `prim.GetAttribute(name).Set(value)` that cannot see the fallback.

Binaryless schemas (`usdexGenerateBinarylessAPI = true`) generate accessors & tokens as codeful schemas do; use their `Create<Name>Attr(value, writeSparsely=True)` to leave fallback values unauthored, as with a codeful schema.

## Anti-patterns

| Don't | Do |
| --- | --- |
| `prim.CreateAttribute(name, typeName)` for an attribute a schema already declares | apply the schema (or use the `define*` helper), then `setEffectiveAttributeValue(prim, name, value)` |
| `prim.GetAttribute(name).Set(value)` for every source value, fallbacks included | `setEffectiveAttributeValue(prim, name, value)` so schema-default values stay unauthored |
| `light.CreateIntensityAttr(value)` / `light.GetIntensityAttr().Set(value)` for a static value | `setEffectiveAttributeValue(prim, "inputs:intensity", value)` — a generated accessor cannot see the fallback either |
| `setEffectiveAttributeValue` on an attribute that already has a connection — it returns `True` and the connection still wins | author the value at the source the connection points at |
| Compare against a hard-coded default before writing | let the function compare against the composed schema fallback |
