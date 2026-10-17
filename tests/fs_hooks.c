/*
 * Copyright PeakRacing
 *
 * Licensed under the Apache License, Version 2.0 (the "License");
 */
#include "gbc.h"
/* Tests provide their port explicitly. Strong definitions also avoid MinGW's
 * unsupported weak-reference linkage for these test executables. */
#undef GBC_WEAK
#define GBC_WEAK
#include "../port/gbc_fs_impl.h"

#if (GBC_ENABLE_SAVE_STATE == 1) && (GBC_USE_FS == 1)
GBC_WEAK void gbc_state_loaded(gbc_t *gbc)
{
    (void)gbc;
}
#endif
