from .models import Company


class MultiTenantMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Get company from header or subdomain
        domain = request.META.get('HTTP_X_COMPANY_DOMAIN') or request.META.get('HTTP_HOST', '').split('.')[0]
        if domain:
            try:
                request.company = Company.objects.get(domain=domain, is_active=True)
            except Company.DoesNotExist:
                request.company = None
        else:
            request.company = None
        response = self.get_response(request)
        return response