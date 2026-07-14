"""
Canonical community names and area-tier classification.

Two jobs:

1. `canonicalise()` — normalise the raw `Location` string (trim/space) and map
   the handful of known alias spellings to one canonical name. The Kaggle export
   is already remarkably clean (aliases like "(JVC)" are baked in and
   "Arabian Ranches 1/2/3" are genuinely distinct sub-communities we keep
   separate), so this map is deliberately small and EXPLICIT — not a regex that
   might silently merge distinct places. See DECISIONS.md § community_names.

2. `area_tier()` — classify each community as prime / mid / outer. This is a
   SUBJECTIVE, hand-built classification based on market positioning (established
   prestige, waterfront/central premium, typical price level). It is used only
   for dashboard slicing and reader orientation. It is deliberately NOT a model
   feature: putting a location-derived tier into the fair-rent model would leak
   the very location signal the residual is meant to reveal.
   See DECISIONS.md § area_tier.
"""
from __future__ import annotations

import warnings

# Known alias -> canonical. Left side is the (already trimmed) raw spelling.
# Kept tiny on purpose; extend only when a real duplicate spelling is found in
# the data, never to fold together two genuinely different communities.
_ALIASES: dict[str, str] = {
    # (none needed for the 2024-04 export beyond whitespace normalisation;
    #  placeholder examples of the *shape* of an entry, commented out:)
    # "JVC": "Jumeirah Village Circle (JVC)",
    # "Palm": "Palm Jumeirah",
}

# Tier assignment. Grouped for readability; flattened into _TIER below.
_PRIME = {
    "Downtown Dubai", "Dubai Marina", "Palm Jumeirah",
    "Jumeirah Beach Residence (JBR)", "DIFC", "Business Bay",
    "Bluewaters Island", "Dubai Hills Estate", "Emirates Hills", "Jumeirah",
    "Jumeirah Islands", "Za'abeel", "Dubai Creek Harbour", "Sobha Hartland",
    "Dubai Harbour", "Jumeirah Golf Estates", "Al Barari", "Umm Suqeim",
    "Al Wasl", "Al Safa", "The Meadows", "Jumeirah Park", "Sheikh Zayed Road",
    "Al Sufouh", "Umm Al Sheif", "Pearl Jumeirah",
}

_MID = {
    "Jumeirah Village Circle (JVC)", "Jumeirah Lake Towers (JLT)",
    "Meydan City", "Mohammed Bin Rashid City", "Dubailand", "Town Square",
    "Arjan", "DAMAC Hills", "Al Furjan", "Dubai Sports City",
    "Barsha Heights (Tecom)", "The Views", "The Greens", "Motor City",
    "Mudon", "Arabian Ranches", "Arabian Ranches 2", "Arabian Ranches 3",
    "Al Barsha", "Mirdif", "Nad Al Sheba", "Jumeirah Village Triangle (JVT)",
    "Dubai Silicon Oasis (DSO)", "Al Jaddaf", "Tilal Al Ghaf",
    "Dubai Studio City", "Dubai Media City", "The Springs", "The Lakes",
    "The Hills", "Dubai Festival City", "The Villa", "Dubai Science Park",
    "Serena", "Reem", "Al Khawaneej", "Majan", "Living Legends",
    "Dubai Internet City", "Jumeirah Heights", "Green Community",
    "The Sustainable City", "Al Manara", "Nad Al Hamar", "Culture Village",
    "Expo City", "Al Mamzar", "City of Arabia", "Bukadra",
    "Dubai Maritime City", "Al Badaa", "Al Jafiliya", "Al Hudaiba",
    "Wadi Al Safa 2", "Hadaeq Sheikh Mohammed Bin Rashid", "Al Hebiah 2",
}

_OUTER = {
    "International City", "Dubai South", "Discovery Gardens",
    "Dubai Production City (IMPZ)", "Liwan", "Liwan 2", "Remraam",
    "Dubai Investment Park (DIP)", "Deira", "Al Nahda (Dubai)", "Al Qusais",
    "Al Quoz", "Al Warqaa", "Muhaisnah", "Jebel Ali", "Al Awir",
    "Dubai Residence Complex", "Al Satwa", "Al Karama", "Al Mizhar",
    "Wasl Gate", "Dubai Industrial City", "Al Garhoud", "Dubai Waterfront",
    "Falcon City of Wonders", "World Trade Centre", "The Gardens",
    "DAMAC Hills 2 (Akoya by DAMAC)", "The Valley", "Bur Dubai", "Ras Al Khor",
    "Al Warsan", "Wadi Al Shabak", "Al Twar", "Umm Ramool", "Al Lisaili",
    "Oud Al Muteena",
}

_TIER: dict[str, str] = {}
for _name in _PRIME:
    _TIER[_name] = "prime"
for _name in _MID:
    _TIER[_name] = "mid"
for _name in _OUTER:
    _TIER[_name] = "outer"

_DEFAULT_TIER = "mid"  # conservative fallback for an unmapped community
_warned_unmapped: set[str] = set()


def canonicalise(location: str) -> str:
    """Return the canonical community name for a raw Location string."""
    if location is None:
        return "Unknown"
    name = " ".join(str(location).split())  # collapse whitespace, trim
    return _ALIASES.get(name, name)


def area_tier(community: str) -> str:
    """Return 'prime' | 'mid' | 'outer' for a canonical community name.

    Unmapped communities fall back to 'mid' and are warned once, so a new
    community appearing upstream is visible rather than silently miscategorised.
    """
    tier = _TIER.get(community)
    if tier is None:
        if community not in _warned_unmapped:
            warnings.warn(
                f"community_names: no tier mapped for {community!r}; "
                f"defaulting to {_DEFAULT_TIER!r}. Add it to community_names.py.",
                stacklevel=2,
            )
            _warned_unmapped.add(community)
        return _DEFAULT_TIER
    return tier
