//
// Copyright 2017 Pixar
//
// Licensed under the terms set forth in the LICENSE.txt file available at
// https://openusd.org/license.
//
#ifndef USDEXPARITY_API_H
#define USDEXPARITY_API_H

#include "pxr/base/arch/export.h"

#if defined(PXR_STATIC)
#   define USDEXPARITY_API
#   define USDEXPARITY_API_TEMPLATE_CLASS(...)
#   define USDEXPARITY_API_TEMPLATE_STRUCT(...)
#   define USDEXPARITY_LOCAL
#else
#   if defined(USDEXPARITY_EXPORTS)
#       define USDEXPARITY_API ARCH_EXPORT
#       define USDEXPARITY_API_TEMPLATE_CLASS(...) ARCH_EXPORT_TEMPLATE(class, __VA_ARGS__)
#       define USDEXPARITY_API_TEMPLATE_STRUCT(...) ARCH_EXPORT_TEMPLATE(struct, __VA_ARGS__)
#   else
#       define USDEXPARITY_API ARCH_IMPORT
#       define USDEXPARITY_API_TEMPLATE_CLASS(...) ARCH_IMPORT_TEMPLATE(class, __VA_ARGS__)
#       define USDEXPARITY_API_TEMPLATE_STRUCT(...) ARCH_IMPORT_TEMPLATE(struct, __VA_ARGS__)
#   endif
#   define USDEXPARITY_LOCAL ARCH_HIDDEN
#endif

#endif
