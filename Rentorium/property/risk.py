"""Signals that help an agent look twice at a listing. They never decide anything.

Each signal says what it compared, so the agent can judge it.
"""
import re
from statistics import median

from authentication.models import UserProfile

from .models import AllProperty

MIN_SAMPLE = 3      # fewer comparable listings than this is not a fair median
LOW, HIGH = 0.5, 2.0


def _per_sqft(listing):
    if listing.Total_area_in_sqft and listing.Total_area_in_sqft > 0:
        return float(listing.Price) / float(listing.Total_area_in_sqft)
    return None


def _title(text):
    return re.sub(r'\s+', ' ', (text or '').strip().lower())


def signals_for(listings):
    """{listing pk: [{'kind': ..., 'text': ...}]} for the listings given."""
    listings = list(listings)
    live = list(AllProperty.objects.live().only(
        'pk', 'user_id', 'Area', 'Property_on', 'Property_type', 'Price', 'Total_area_in_sqft', 'Property_Name'))

    out = {}
    for listing in listings:
        found = []

        mine = _per_sqft(listing)
        peers = [v for v in (_per_sqft(o) for o in live
                             if o.pk != listing.pk and o.Area == listing.Area
                             and o.Property_on == listing.Property_on
                             and o.Property_type == listing.Property_type) if v]
        if mine and len(peers) >= MIN_SAMPLE:
            middle = median(peers)
            ratio = mine / middle
            if ratio < LOW or ratio > HIGH:
                way = 'below' if ratio < LOW else 'above'
                found.append({'kind': 'price', 'text':
                              f'{abs(round((ratio - 1) * 100))}% {way} the area median, '
                              f'from {len(peers)} live listings'})

        owner = listing.user
        number = (owner.contact_no or '').strip() if owner else ''
        if number and UserProfile.objects.filter(contact_no=number).exclude(pk=owner.pk).exists():
            found.append({'kind': 'phone', 'text': 'The phone number is on another account too'})

        title = _title(listing.Property_Name)
        if title and any(_title(o.Property_Name) == title and o.user_id != listing.user_id for o in live):
            found.append({'kind': 'duplicate', 'text': 'Another owner has a live listing with this title'})

        out[listing.pk] = found
    return out
