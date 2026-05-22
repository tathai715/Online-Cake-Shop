from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.html import format_html
from .models import CustomUser, Category, Product, Order, Address


# ══════════════════════════════════════════
# CUSTOM USER
# ══════════════════════════════════════════
class CustomUserAdmin(UserAdmin):
    model = CustomUser
    list_display = ['username', 'email', 'first_name', 'last_name', 'mobile', 'is_staff']
    fieldsets = UserAdmin.fieldsets + (
        ('Extra Info', {'fields': ('mobile',)}),
    )

admin.site.register(CustomUser, CustomUserAdmin)


# ══════════════════════════════════════════
# CATEGORY
# ══════════════════════════════════════════
@admin.register(Category)
class AdminCategory(admin.ModelAdmin):
    list_display = ('cat_name', 'about_category')


# ══════════════════════════════════════════
# PRODUCT
# ══════════════════════════════════════════
@admin.register(Product)
class AdminProduct(admin.ModelAdmin):
    def product_img(self, obj):
        if obj.p_img:
            return format_html('<img src="{}" width="50" height="50" style="border-radius:6px;object-fit:cover;">', obj.p_img.url)
        return '—'
    product_img.short_description = 'Image'

    list_display  = ('title', 'category', 'price', 'label', 'product_img')
    list_filter   = ('category', 'label')
    search_fields = ('title',)


# ══════════════════════════════════════════
# ORDER  ← New — fully featured
# ══════════════════════════════════════════

# ── Bulk actions ─────────────────────────
@admin.action(description='✅  Mark selected orders as Delivered')
def mark_delivered(modeladmin, request, queryset):
    queryset.update(payment_status='delivered')

@admin.action(description='⏳  Mark selected orders as Processing')
def mark_processing(modeladmin, request, queryset):
    queryset.update(payment_status='processing')

@admin.action(description='🚫  Mark selected orders as Cancelled')
def mark_cancelled(modeladmin, request, queryset):
    queryset.update(payment_status='cancelled')


@admin.register(Order)
class AdminOrder(admin.ModelAdmin):
    # ── Columns shown in the list view ───
    def product_thumb(self, obj):
        if obj.product.p_img:
            return format_html(
                '<img src="{}" width="46" height="46" style="border-radius:8px;object-fit:cover;">',
                obj.product.p_img.url
            )
        return '🎂'
    product_thumb.short_description = 'Image'

    def status_badge(self, obj):
        colors = {
            'delivered':  ('#d4edda', '#155724'),
            'processing': ('#fff3cd', '#856404'),
            'cancelled':  ('#fde8e8', '#c03030'),
        }
        bg, fg = colors.get(obj.payment_status, ('#eee', '#333'))
        return format_html(
            '<span style="background:{};color:{};padding:3px 12px;'
            'border-radius:20px;font-size:.78rem;font-weight:700;">{}</span>',
            bg, fg, obj.get_payment_status_display()
        )
    status_badge.short_description = 'Status'

    list_display   = ('order_no', 'product_thumb', 'product_link', 'user',
                      'quantity', 'total_price_display', 'status_badge', 'date_ordered')
    list_filter    = ('payment_status', 'date_ordered')
    search_fields  = ('order_no', 'user__username', 'user__email',
                      'product__title', 'payment_id')
    date_hierarchy = 'date_ordered'
    ordering       = ('-date_ordered',)
    readonly_fields = ('order_no', 'payment_id', 'date_ordered', 'total_price_display')
    actions        = [mark_delivered, mark_processing, mark_cancelled]

    # Editable status directly from list
    list_editable  = ('payment_status_edit',) if False else ()   # kept off; use inline or detail instead

    fieldsets = (
        ('Order Info', {
            'fields': ('order_no', 'user', 'product', 'quantity', 'address', 'date_ordered')
        }),
        ('Payment', {
            'fields': ('payment_id', 'payment_status')
        }),
    )

    def product_link(self, obj):
        return obj.product.title
    product_link.short_description = 'Product'

    def total_price_display(self, obj):
        return f'₹ {obj.total_price}'
    total_price_display.short_description = 'Total'


# ══════════════════════════════════════════
# ADDRESS
# ══════════════════════════════════════════
@admin.register(Address)
class AdminAddress(admin.ModelAdmin):
    list_display  = ('user', 'label', 'full_name', 'city', 'pincode', 'is_default')
    list_filter   = ('label', 'is_default')
    search_fields = ('user__username', 'city', 'pincode')