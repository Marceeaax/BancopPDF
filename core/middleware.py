import time
from .models import Visit

class RequestLoggerMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        start = time.perf_counter()
        response = self.get_response(request)
        duration = (time.perf_counter() - start) * 1000  # ms

        # IP real (considera X-Forwarded-For si usas proxy)
        ip = request.META.get('HTTP_X_FORWARDED_FOR')
        if ip:
            ip = ip.split(',')[0].strip()
        else:
            ip = request.META.get('REMOTE_ADDR', '')

        Visit.objects.create(
            ip_address=ip,
            method=request.method,
            path=request.path,
            status_code=response.status_code,
            user_agent=request.META.get('HTTP_USER_AGENT', ''),
            referrer=request.META.get('HTTP_REFERER', ''),
            is_secure=request.is_secure(),
            processing_time_ms=duration
        )
        return response
