"""Known stadium coordinates for Open-Meteo weather integration."""

from typing import Optional, Tuple

VENUE_COORDINATES: dict[str, Tuple[float, float, str]] = {
    "MA Chidambaram Stadium, Chepauk, Chennai": (13.0629, 80.2793, "Asia/Kolkata"),
    "MA Chidambaram Stadium": (13.0629, 80.2793, "Asia/Kolkata"),
    "Wankhede Stadium, Mumbai": (18.9389, 72.8258, "Asia/Kolkata"),
    "Wankhede Stadium": (18.9389, 72.8258, "Asia/Kolkata"),
    "M Chinnaswamy Stadium, Bengaluru": (12.9788, 77.5996, "Asia/Kolkata"),
    "M Chinnaswamy Stadium": (12.9788, 77.5996, "Asia/Kolkata"),
    "Eden Gardens, Kolkata": (22.5646, 88.3433, "Asia/Kolkata"),
    "Eden Gardens": (22.5646, 88.3433, "Asia/Kolkata"),
    "Narendra Modi Stadium, Ahmedabad": (23.0917, 72.5975, "Asia/Kolkata"),
    "Arun Jaitley Stadium, Delhi": (28.6379, 77.2432, "Asia/Kolkata"),
    "Rajiv Gandhi International Stadium, Uppal, Hyderabad": (17.4065, 78.5505, "Asia/Kolkata"),
    "Punjab Cricket Association IS Bindra Stadium, Mohali": (30.6909, 76.7375, "Asia/Kolkata"),
    "Sawai Mansingh Stadium, Jaipur": (26.8940, 75.8032, "Asia/Kolkata"),
    "Bharat Ratna Shri Atal Bihari Vajpayee Ekana Cricket Stadium, Lucknow": (26.8115, 81.0156, "Asia/Kolkata"),
    "Melbourne Cricket Ground": (-37.8200, 144.9834, "Australia/Melbourne"),
    "Sydney Cricket Ground": (-33.8917, 151.2248, "Australia/Sydney"),
    "R Premadasa Stadium, Colombo": (6.9396, 79.8722, "Asia/Colombo"),
    "R.Premadasa Stadium, Khettarama, Colombo": (6.9396, 79.8722, "Asia/Colombo"),
    "Pallekele International Cricket Stadium": (7.2804, 80.7222, "Asia/Colombo"),
    "Rangiri Dambulla International Stadium": (7.8617, 80.6317, "Asia/Colombo"),
    "Dubai International Cricket Stadium": (25.0467, 55.2191, "Asia/Dubai"),
    "Lord's": (51.5294, -0.1727, "Europe/London"),
}


def lookup_venue_coords(venue_name: str) -> Optional[Tuple[float, float, str]]:
    """Match venue name exactly or by prefix/substring to known coordinates."""
    if venue_name in VENUE_COORDINATES:
        return VENUE_COORDINATES[venue_name]
    lowered = venue_name.lower()
    for known_name, coords in VENUE_COORDINATES.items():
        if known_name.lower() in lowered or lowered in known_name.lower():
            return coords
    return None
