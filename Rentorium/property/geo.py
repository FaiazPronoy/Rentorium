import hashlib

from .places import AREA_CENTRES, DISTRICT_CENTRES

SPREAD = 0.006


def place(listing):
    """A pin near the neighbourhood, or near the district town when we do not know it."""
    lat, lng = (AREA_CENTRES.get((listing.City, listing.Area))
                or DISTRICT_CENTRES.get(listing.City, DISTRICT_CENTRES['Dhaka']))
    digest = hashlib.md5(str(listing.pk).encode()).digest()
    dx = (digest[0] / 255 - 0.5) * 2 * SPREAD
    dy = (digest[1] / 255 - 0.5) * 2 * SPREAD
    return round(lat + dy, 5), round(lng + dx, 5)
