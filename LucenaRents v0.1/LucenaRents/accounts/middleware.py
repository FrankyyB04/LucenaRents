from django.core.cache import cache
from django.http import HttpResponse


class SecurityHeadersAndRateLimitMiddleware:
    RATE_LIMITED_PATHS = (
        '/accounts/login/',
        '/accounts/register/',
        '/contact/',
    )

    def __init__(self, get_response):
        self.get_response = get_response

    def _get_client_ip(self, request):
        xff = request.META.get('HTTP_X_FORWARDED_FOR')
        if xff:
            return xff.split(',')[0].strip()
        return request.META.get('REMOTE_ADDR', '0.0.0.0')

    def __call__(self, request):
        if request.method == 'POST' and request.path in self.RATE_LIMITED_PATHS:
            ip = self._get_client_ip(request)
            cache_key = f"rl_post_{request.path}_{ip}"
            attempts = cache.get(cache_key, 0)
            if attempts >= 20:
                return HttpResponse(
                    "Too many requests from your network. Please wait 5 minutes and try again.",
                    status=429,
                    content_type="text/plain",
                )
            cache.set(cache_key, attempts + 1, timeout=300)

        response = self.get_response(request)
        response.setdefault(
            'Content-Security-Policy',
            "default-src 'self'; "
            "img-src 'self' data: blob:; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "font-src 'self' https://fonts.gstatic.com data:; "
            "script-src 'self' 'unsafe-inline'; "
            "frame-ancestors 'none'; "
            "base-uri 'self'; "
            "form-action 'self';"
        )
        response.setdefault('Permissions-Policy', 'geolocation=(self), camera=(), microphone=(), payment=()')
        return response
