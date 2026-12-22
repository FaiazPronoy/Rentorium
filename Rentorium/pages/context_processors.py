from django.conf import settings

from authentication.models import DEMO_DOMAIN
from property.models import PropertyReport
from property.places import AREA_NAMES


def site_context(request):
    compare = []
    if hasattr(request, 'session'):
        try:
            compare = request.session.get('compare', []) or []
        except Exception:
            compare = []

    profile = None
    user = getattr(request, 'user', None)
    if user is not None and user.is_authenticated:
        profile = getattr(user, 'UserProfile', None)

    open_reports = 0
    if profile is not None and profile.is_agent:
        waiting = PropertyReport.objects.filter(status=PropertyReport.Status.OPEN)
        if profile.is_demo:
            waiting = waiting.filter(property__user__user__username__iendswith=DEMO_DOMAIN)
        open_reports = waiting.count()

    return {
        'open_reports': open_reports,
        'SITE_NAME': settings.SITE_NAME,
        'SITE_LEGAL_NAME': settings.SITE_LEGAL_NAME,
        'SITE_TAGLINE': settings.SITE_TAGLINE,
        'SITE_ADDRESS': settings.SITE_ADDRESS,
        'SITE_PHONE': settings.SITE_PHONE,
        'SITE_EMAIL': settings.SITE_EMAIL,
        'SITE_HOURS': settings.SITE_HOURS,
        'CURRENCY_SIGN': settings.CURRENCY_SIGN,
        'ASSET_VERSION': settings.ASSET_VERSION,
        'profile': profile,
        'name': profile.name if profile else '',
        'is_logged_in': profile is not None,
        'is_agent': bool(profile and profile.is_agent),
        'is_demo': bool(profile and profile.is_demo),
        'unread_notifications': profile.unread_notifications() if profile else 0,
        'unread_messages': profile.unread_messages() if profile else 0,
        'compare_ids': compare,
        'compare_count': len(compare),
        'AREA_NAMES': AREA_NAMES,
    }
