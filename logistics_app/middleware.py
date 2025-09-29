from .models import Company, Feature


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


class FeatureToggleMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Add feature checking method to request
        request.is_feature_enabled = lambda feature_name: self._is_feature_enabled(feature_name, request)
        response = self.get_response(request)
        return response

    def _is_feature_enabled(self, feature_name, request):
        """Check if a feature is enabled for a company"""
        company = getattr(request, 'company', None)
        if not company:
            return True  # Default to enabled if no company context

        try:
            feature = Feature.objects.get(company=company, feature_name=feature_name)
            return feature.is_enabled
        except Feature.DoesNotExist:
            return True  # Default to enabled if feature not configured