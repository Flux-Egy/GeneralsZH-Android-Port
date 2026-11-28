/*
**	Command & Conquer Generals Zero Hour(tm) - Flux Build (GeneralsX Android port)
**
**	This program is free software: you can redistribute it and/or modify it under the terms of the
**	GNU General Public License as published by the Free Software Foundation, either version 3 of the
**	License, or (at your option) any later version.
*/

// GeneralsX @feature Flux Build 28/11/2026 v2-network-overhaul The switch between the current match transport
// (NetworkMesh) and GeneralsOnline's GNS peer transport (GameNetwork/PeerTransport). On when the game folder holds
// gx_netv2.txt (or GX_NETV2 is set), read once. Phase 1 only reports it ([GX-NETV2]); nothing takes the new path yet.
// Both sides of a match must use the same path once it does.

#pragma once

#include <cstdio>
#include <cstdlib>

namespace GXNetV2
{
	inline bool computeEnabled()
	{
		const char *env = getenv("GX_NETV2");
		if (env != nullptr && env[0] != '\0' && env[0] != '0')
			return true;

		FILE *marker = fopen("gx_netv2.txt", "r");
		if (marker != nullptr)
		{
			fclose(marker);
			return true;
		}
		return false;
	}

	inline bool enabled()
	{
		static const bool s_enabled = computeEnabled();
		return s_enabled;
	}

	/** One line in the engine log, the first time a match transport is set up. */
	inline void reportOnce()
	{
		static bool s_reported = false;
		if (s_reported)
			return;
		s_reported = true;
		fprintf(stderr, "[GX-NETV2] gx_netv2.txt %s: the match uses the %s transport\n",
			enabled() ? "found" : "absent", enabled() ? "GNS peer (phase 1: not wired yet, current)" : "current");
		fflush(stderr);
	}
}
