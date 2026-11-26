/* SPDX-License-Identifier: Apache-2.0 */
#pragma once
#include <stddef.h>
#include <stdint.h>
#include <string.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Strides are in uint16_t pixels. Pass disjoint, naturally aligned buffers
 * covering width x height and (3 * width) x (3 * height), respectively. */
static inline void gbc_rgb565_scale3(uint16_t *dst, size_t dst_stride,
                                     const uint16_t *src, size_t src_stride,
                                     uint32_t width, uint32_t height)
{
    if (width == 0) {
        return;
    }
    const size_t row_bytes = (size_t)width * 3u * sizeof(*dst);
    for (uint32_t y = 0; y < height; ++y) {
        const uint16_t *input = src + (size_t)y * src_stride;
        uint16_t *row = dst + 3u * (size_t)y * dst_stride;
        uint16_t *out = row;
        for (uint32_t x = 0; x < width; ++x) {
            const uint16_t pixel = input[x];
            out[0] = pixel;
            out[1] = pixel;
            out[2] = pixel;
            out += 3;
        }
        memcpy(row + dst_stride, row, row_bytes);
        memcpy(row + 2u * dst_stride, row, row_bytes);
    }
}

#ifdef __cplusplus
}
#endif
