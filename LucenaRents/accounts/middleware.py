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
        content_type = response.get('Content-Type', '')
        if 'text/html' in content_type:
            response['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0, private'
            response['Pragma'] = 'no-cache'
            response['Expires'] = '0'
        
        response.setdefault(
            'Content-Security-Policy',
            "default-src 'self'; "
            "img-src 'self' data: blob: https://*.basemaps.cartocdn.com https://tile.openstreetmap.org https://*.tile.openstreetmap.org; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com https://unpkg.com; "
            "font-src 'self' https://fonts.gstatic.com data:; "
            "script-src 'self' 'unsafe-inline' https://unpkg.com; "
            "connect-src 'self' https://*.basemaps.cartocdn.com https://tile.openstreetmap.org https://*.tile.openstreetmap.org; "
            "frame-src 'self' https://www.openstreetmap.org; "
            "frame-ancestors 'none'; "
            "base-uri 'self'; "
            "form-action 'self';"
        )
        response.setdefault('Permissions-Policy', 'geolocation=(self), camera=(), microphone=(), payment=()')
        return response
