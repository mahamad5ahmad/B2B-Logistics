from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User
from .models import Company, Profile, Product, Order, Export
from .tasks import process_order, export_orders


class ProfileInline(admin.StackedInline):
    model = Profile
    can_delete = False
    verbose_name_plural = 'Profile'


class CustomUserAdmin(UserAdmin):
    inlines = (ProfileInline,)


admin.site.unregister(User)
admin.site.register(User, CustomUserAdmin)


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ('name', 'domain', 'is_active')
    list_filter = ('is_active',)


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'company', 'role', 'is_blocked')
    list_filter = ('company', 'role', 'is_blocked')

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.company:
            return qs.filter(company=request.company)
        return qs


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('sku', 'name', 'stock_quantity', 'company', 'is_active')
    list_filter = ('company', 'is_active')

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.company:
            return qs.filter(company=request.company)
        return qs


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('reference_code', 'product', 'quantity', 'status', 'created_by', 'created_at')
    list_filter = ('status', 'created_at', 'product__company')
    actions = ['export_selected_orders', 'approve_selected_orders', 'retry_failed_orders', 'deactivate_profiles']

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        profile = Profile.objects.filter(user=request.user).first()
        if profile and profile.role != 'admin':
            return qs.filter(created_by=profile)
        if request.company:
            return qs.filter(product__company=request.company)
        return qs

    @admin.action(description='Export selected orders')
    def export_selected_orders(self, request, queryset):
        # Create export
        profile = Profile.objects.get(user=request.user)
        export = Export.objects.create(requested_by=profile)
        export_orders.delay(export.id)
        self.message_user(request, f'Export initiated for {queryset.count()} orders.')

    @admin.action(description='Approve selected orders')
    def approve_selected_orders(self, request, queryset):
        for order in queryset.filter(status='pending'):
            order.status = 'approved'
            order.save()
        self.message_user(request, f'{queryset.count()} orders approved.')

    @admin.action(description='Retry failed orders')
    def retry_failed_orders(self, request, queryset):
        for order in queryset.filter(status='failed', has_been_processed=True):
            order.has_been_processed = False
            order.status = 'pending'
            order.save()
            process_order.delay(order.id)
        self.message_user(request, f'Retry initiated for {queryset.count()} failed orders.')

    @admin.action(description='Deactivate profiles with 3+ failed orders')
    def deactivate_profiles(self, request, queryset):
        # Find profiles with 3+ failed orders
        failed_orders = Order.objects.filter(status='failed', has_been_processed=True)
        profile_counts = {}
        for order in failed_orders:
            profile_id = order.created_by.id
            profile_counts[profile_id] = profile_counts.get(profile_id, 0) + 1

        deactivated = 0
        for profile_id, count in profile_counts.items():
            if count >= 3:
                profile = Profile.objects.get(id=profile_id)
                profile.is_blocked = True
                profile.save()
                deactivated += 1
        self.message_user(request, f'{deactivated} profiles deactivated.')


@admin.register(Export)
class ExportAdmin(admin.ModelAdmin):
    list_display = ('id', 'requested_by', 'status', 'created_at')
    list_filter = ('status', 'created_at')

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.company:
            return qs.filter(requested_by__company=request.company)
        return qs

