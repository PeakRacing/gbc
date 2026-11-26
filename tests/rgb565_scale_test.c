/* SPDX-License-Identifier: Apache-2.0 */
#include "gbc_rgb565_scale.h"
#include <stdio.h>

int main(void)
{
    enum { Width = 3, Height = 2, SrcPitch = 5, DstPitch = 14, DstRows = 8 };
    const uint16_t src[Height * SrcPitch] = {
        0xffff, 0x1234, 0xa00e, 0x8410, 0xffff,
        0xffff, 0xf800, 0x07e0, 0x001f, 0xffff,
    };
    uint16_t dst[DstRows * DstPitch];
    const uint16_t sentinel = 0x5a5a;
    for (unsigned i = 0; i < DstRows * DstPitch; ++i) {
        dst[i] = sentinel;
    }
    gbc_rgb565_scale3(dst + DstPitch + 1u, DstPitch, src + 1, SrcPitch, Width, Height);
    gbc_rgb565_scale3(dst, DstPitch, src, SrcPitch, 0, Height);
    gbc_rgb565_scale3(dst, DstPitch, src, SrcPitch, Width, 0);
    for (unsigned y = 0; y < DstRows; ++y) {
        for (unsigned x = 0; x < DstPitch; ++x) {
            uint16_t expected = sentinel;
            if (y >= 1u && y < 1u + 3u * Height && x >= 1u && x < 1u + 3u * Width) {
                expected = src[(y - 1u) / 3u * SrcPitch + 1u + (x - 1u) / 3u];
            }
            if (dst[y * DstPitch + x] != expected) {
                fprintf(stderr, "RGB565 scale mismatch at %u,%u\n", x, y);
                return 1;
            }
        }
    }
    puts("RGB565 3x scaling passed");
    return 0;
}
