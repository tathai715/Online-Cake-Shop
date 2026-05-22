from django.db import models
from django.contrib.auth.models import AbstractUser
import re
import uuid


# ══════════════════════════════════════════
# CUSTOM USER
# ══════════════════════════════════════════
class CustomUser(AbstractUser):
    mobile = models.CharField(max_length=12)

    def __str__(self):
        return self.username

    def get_cart_count(self):
        return sum(item.quantity for item in self.cartitem_set.all())

    def get_cart_total(self):
        return sum(item.total_price for item in self.cartitem_set.all())


# ══════════════════════════════════════════
# CATEGORY
# ══════════════════════════════════════════
class Category(models.Model):
    cat_name       = models.CharField(max_length=225, verbose_name="Name of Category")
    about_category = models.CharField(max_length=255, verbose_name='Category Description')

    def __str__(self):
        return self.cat_name

    class Meta:
        verbose_name        = 'Category'
        verbose_name_plural = 'Categories'
        ordering            = ['cat_name']


# ══════════════════════════════════════════
# PRODUCT
# ══════════════════════════════════════════
class Product(models.Model):

    LABEL_CHOICES = [
        ('None',       'None'),
        ('Bestseller', 'Bestseller'),
        ('New',        'New Arrival'),
        ('Hot',        'Hot Sale'),
        ('Fan Fav',    'Fan Favorite'),
    ]

    # Label badge colour used in templates
    LABEL_COLOR_MAP = {
        'Bestseller': 'pink',
        'New':        'green',
        'Hot':        'gold',
        'Fan Fav':    'gold',
        'None':       '',
    }

    title       = models.CharField(max_length=255)
    description = models.TextField()
    price       = models.DecimalField(max_digits=10, decimal_places=2)
    p_img       = models.ImageField(upload_to='cake_img/', verbose_name='Product image')
    category    = models.ForeignKey(
                    Category,
                    on_delete=models.CASCADE,
                    related_name='products',
                    verbose_name='Name of category'
                  )
    label       = models.CharField(
                    max_length=20,
                    choices=LABEL_CHOICES,
                    default='None'
                  )

    # NEW — star rating + review count for shop/dashboard display
    rating       = models.DecimalField(
                     max_digits=3, decimal_places=1,
                     default=4.5,
                     verbose_name='Star Rating (out of 5)'
                   )
    review_count = models.PositiveIntegerField(
                     default=0,
                     verbose_name='Number of Reviews'
                   )

    # NEW — short flavour/weight note shown on cards
    subtitle     = models.CharField(
                     max_length=120,
                     blank=True,
                     verbose_name='Short subtitle (e.g. 500g · Vanilla sponge)'
                   )

    created_at   = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

    # ── helpers ──────────────────────────────────────
    @property
    def clean_price(self):
        """Always returns a plain float, even if price has stray chars."""
        try:
            return float(self.price)
        except (ValueError, TypeError):
            cleaned = re.sub(r'[^\d.]', '', str(self.price)).rstrip('.')
            return float(cleaned) if cleaned else 0.0

    @property
    def label_color(self):
        """Returns the badge colour class for this product's label."""
        return self.LABEL_COLOR_MAP.get(self.label, '')

    @property
    def show_label(self):
        """True only when the label is not 'None'."""
        return self.label != 'None'

    @property
    def star_display(self):
        """Returns filled/empty star string e.g. '★★★★☆'."""
        filled = int(round(float(self.rating)))
        return '★' * filled + '☆' * (5 - filled)

    class Meta:
        verbose_name = 'Product'
        ordering     = ['-created_at']


# ══════════════════════════════════════════
# ITEM  (unchanged — kept as-is)
# ══════════════════════════════════════════
class Item(models.Model):
    name        = models.CharField(max_length=255, verbose_name="Title of the Item")
    description = models.TextField()
    price       = models.CharField(max_length=10, verbose_name="Item Price")
    image       = models.ImageField(upload_to='items/', verbose_name="Item Image")
    category    = models.ForeignKey(Category, on_delete=models.CASCADE)

    def __str__(self):
        return self.name


# ══════════════════════════════════════════
# CART ITEM
# ══════════════════════════════════════════
class CartItem(models.Model):
    product    = models.ForeignKey(
                   Product,
                   on_delete=models.CASCADE,
                   related_name='cart_items'
                 )
    quantity   = models.PositiveIntegerField(default=1)        # changed default 0→1
    user       = models.ForeignKey(
                   CustomUser,
                   on_delete=models.CASCADE,
                   related_name='cartitem_set'
                 )
    date_added = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.quantity} x {self.product.title}'

    @property
    def total_price(self):
        return round(self.quantity * self.product.clean_price, 2)

    class Meta:
        verbose_name = 'Cart Item'
        # one CartItem row per user+product combination
        unique_together = ('user', 'product')
        ordering        = ['-date_added']


# ══════════════════════════════════════════
# ORDER
# ══════════════════════════════════════════
class Order(models.Model):

    STATUS_CHOICES = [
        ('processing', 'Processing'),
        ('delivered',  'Delivered'),
        ('cancelled',  'Cancelled'),
    ]

    product        = models.ForeignKey(
                       Product,
                       on_delete=models.CASCADE,
                       related_name='orders'
                     )
    quantity       = models.PositiveIntegerField(default=1)    # changed default 0→1
    user           = models.ForeignKey(
                       CustomUser,
                       on_delete=models.CASCADE,
                       related_name='orders'
                     )
    date_ordered   = models.DateTimeField(auto_now_add=True)

    # NEW — restrict payment_status to known values via choices
    payment_status = models.CharField(
                       max_length=20,
                       choices=STATUS_CHOICES,
                       default='processing'
                     )
    payment_id     = models.CharField(max_length=255, blank=True)
    address        = models.TextField(blank=True)

    # NEW — human-readable order number (auto-generated on save)
    order_no       = models.CharField(
                       max_length=30,
                       unique=True,
                       blank=True,        # blank so save() can fill it
                       verbose_name='Order Number'
                     )

    def save(self, *args, **kwargs):
        # Auto-generate order_no like DB-A1B2C3 if not set
        if not self.order_no:
            self.order_no = 'DB-' + str(uuid.uuid4()).replace('-', '').upper()[:6]
        super().save(*args, **kwargs)

    @property
    def total_price(self):
        return round(self.quantity * self.product.clean_price, 2)

    @property
    def status_css(self):
        """Returns the CSS class name used in dashboard badges."""
        return {
            'delivered':  'delivered',
            'cancelled':  'cancelled',
            'processing': 'processing',
        }.get(self.payment_status, 'processing')

    def __str__(self):
        return f'{self.order_no} – {self.user.username} – {self.product.title}'

    class Meta:
        verbose_name = 'Order'
        ordering     = ['-date_ordered']





# ══════════════════════════════════════════
# ADDRESS  (NEW)
# ══════════════════════════════════════════
class Address(models.Model):

    LABEL_CHOICES = [
        ('home',   'Home'),
        ('office', 'Office'),
        ('other',  'Other'),
    ]

    user       = models.ForeignKey(
                   CustomUser,
                   on_delete=models.CASCADE,
                   related_name='addresses'
                 )
    label      = models.CharField(max_length=10, choices=LABEL_CHOICES, default='home')
    full_name  = models.CharField(max_length=100)
    line1      = models.CharField(max_length=200, verbose_name='Address Line 1')
    line2      = models.CharField(max_length=200, blank=True, verbose_name='Address Line 2')
    city       = models.CharField(max_length=100)
    pincode    = models.CharField(max_length=10)
    state      = models.CharField(max_length=100)
    mobile     = models.CharField(max_length=15)
    is_default = models.BooleanField(default=False)

    def save(self, *args, **kwargs):
        # If this address is being set as default,
        # clear is_default on all other addresses of the same user
        if self.is_default:
            Address.objects.filter(
                user=self.user,
                is_default=True
            ).exclude(pk=self.pk).update(is_default=False)
        super().save(*args, **kwargs)

    @property
    def full_address(self):
        parts = [self.line1]
        if self.line2:
            parts.append(self.line2)
        parts += [self.city, self.pincode, self.state]
        return ', '.join(parts)

    def __str__(self):
        return f'{self.user.username} – {self.get_label_display()} – {self.city}'

    class Meta:
        verbose_name = 'Address'
        ordering     = ['-is_default', '-pk']