/*
**	Command & Conquer Generals Zero Hour(tm) - Flux Build (GeneralsX Android port)
**
**	This program is free software: you can redistribute it and/or modify it under the terms of the
**	GNU General Public License as published by the Free Software Foundation, either version 3 of the
**	License, or (at your option) any later version.
*/

// GeneralsX @performance Flux Build 24/11/2026 v1.4.5 Lobby lag. PopulateLobbyPlayerListbox runs every 6 s and,
// for every member of the room, read GeneralsOnline\MiscPref<id>.ini from the game folder -- shared storage
// (FUSE) on Android, where each open costs far more than on a PC, and the file almost never exists (a device log
// had 805 opens for 305 players, nearly all ENOENT). The values only change when this client writes the file
// (PersistentStorageThread), so they are read once per player and kept here until that write.
// Client UI statistics only: nothing here reaches game logic, the CRC or the network.

#pragma once

#include "Common/UserPreferences.h"

#include <cstdlib>
#include <mutex>
#include <unordered_map>

namespace GXMiscPrefCache
{
	enum { KEY_COUNT = 6 }; // "0".."2" added desyncs, "3".."5" added disconnects (per house)

	struct Values
	{
		Bool has[KEY_COUNT];
		Int value[KEY_COUNT];
	};

	struct State
	{
		std::mutex lock;
		std::unordered_map<Int, Values> values;
		unsigned generation = 0; // bumped by every invalidate: a load that raced a write is not kept
	};

	inline State &state()
	{
		static State s;
		return s;
	}

	/** The MiscPref<playerID>.ini values, read from disk the first time only. */
	inline Values get(Int playerID)
	{
		State &s = state();
		unsigned generation;
		{
			std::lock_guard<std::mutex> guard(s.lock);
			std::unordered_map<Int, Values>::const_iterator it = s.values.find(playerID);
			if (it != s.values.end())
				return it->second;
			generation = s.generation;
		}

		Values out = {};
		UserPreferences pref;
		AsciiString fileName;
		fileName.format("GeneralsOnline\\MiscPref%d.ini", playerID);
		pref.load(fileName);
		static const char *const s_keys[KEY_COUNT] = { "0", "1", "2", "3", "4", "5" };
		for (Int i = 0; i < KEY_COUNT; ++i)
		{
			UserPreferences::const_iterator it = pref.find(s_keys[i]);
			if (it != pref.end())
			{
				out.has[i] = TRUE;
				out.value[i] = atoi(it->second.str());
			}
		}

		std::lock_guard<std::mutex> guard(s.lock);
		if (s.generation == generation)
			s.values[playerID] = out;
		return out;
	}

	/** Call after MiscPref<playerID>.ini was written or cleared. Any thread. */
	inline void invalidate(Int playerID)
	{
		State &s = state();
		std::lock_guard<std::mutex> guard(s.lock);
		s.values.erase(playerID);
		++s.generation;
	}
}
