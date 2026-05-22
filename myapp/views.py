from django.shortcuts import render, redirect, get_object_or_404
from django.template.loader import render_to_string
from django.contrib import messages
from django.http import HttpResponse, HttpResponseRedirect, JsonResponse
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.db.models import Sum
from django.conf import settings
import razorpay
import uuid
import json
from .forms import RegistrationForm
from .models import (CustomUser, Product, Category,Item, CartItem, Order, Address)
try:
    from .forms import MyChngFrm, PwdChng
except ImportError:
    MyChngFrm = None
    PwdChng   = None

try:
    from .forms import ProfileUpdateForm, CustomPasswordChangeForm
except ImportError:
    ProfileUpdateForm       = None
    CustomPasswordChangeForm = None

# HOME
def home(request):
    categories        = Category.objects.all()
    featured_products = []

    for cat in categories:
        product = Product.objects.filter(category=cat).first()
        if product:
            featured_products.append(product)

    return render(request, 'home.html', {
        'products':   featured_products,
        'categories': categories,
    })

# ABOUT
def about(request):
    return render(request, 'about.html')

# SHOP
def shop(request):
    from django.utils.text import slugify

    sort_option = request.GET.get('sort', 'default')
    cat_slug    = request.GET.get('category', '')

    products   = Product.objects.select_related('category').all()
    categories = Category.objects.all()

    # Annotate each product with its cart quantity for the current user
    cart_quantities = {}
    if request.user.is_authenticated:
        for ci in CartItem.objects.filter(user=request.user).select_related('product'):
            cart_quantities[ci.product_id] = ci.quantity

    # Attach cart_qty to each product for template access
    for p in products:
        p.cart_qty = cart_quantities.get(p.id, 0)

    return render(request, 'shop.html', {
        'products':        products,
        'categories':      categories,
        'current_sort':    sort_option,
        'selected_cat':    cat_slug,
    })

# CONTACT
def contact(request):
    return render(request, 'contact.html')

# REGISTER
def register(request):
    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Account created successfully. Welcome to Dreamy Bites 🌸')
            return redirect('home')
    else:
        form = RegistrationForm()

    return render(request, 'register.html', {'form': form})

# LOGIN
def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user     = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            messages.success(request, 'Logged in successfully.')
            # Redirect to dashboard if came from login page,
            # otherwise go back to where the user was
            next_url = request.POST.get('next') or request.GET.get('next') or 'home'
            return redirect(next_url)

        messages.error(request, 'Invalid username or password.')
        return HttpResponseRedirect(request.META.get('HTTP_REFERER', '/'))

    return redirect('home')

# LOGOUT
def logout_view(request):
    logout(request)
    messages.success(request, 'Logged out successfully.')
    return redirect('home')

# DASHBOARD 
@login_required
def dashboard(request):
    user          = request.user
    active_tab    = request.GET.get('tab', 'overview')
    status_filter = request.GET.get('status', 'all')
    # ── Orders ──────────────────────────────
    orders_qs = Order.objects.filter(user=user).select_related('product', 'product__category')
    filtered_orders = orders_qs
    if status_filter != 'all':
        filtered_orders = orders_qs.filter(payment_status=status_filter)
    # ── Stats ───────────────────────────────
    delivered_orders = orders_qs.filter(payment_status='delivered')
    total_spent      = sum(o.total_price for o in delivered_orders)
    stats = {
        'total_orders':   orders_qs.count(),
        'delivered':      delivered_orders.count(),
        'processing':     orders_qs.filter(payment_status='processing').count(),
        'cancelled':      orders_qs.filter(payment_status='cancelled').count(),
        'total_spent':    round(total_spent, 2),
    }
    # ── Cart ────────────────────────────────
    cart_items = CartItem.objects.filter(user=user).select_related('product', 'product__category')
    subtotal = round(sum(item.total_price for item in cart_items), 2)
    delivery_charge = 50 if 0 < subtotal < 899 else 0
    cart_total = subtotal + delivery_charge
    stats['cart_count'] = cart_items.count()
    # ── Addresses ───────────────────────────
    addresses = Address.objects.filter(user=user).order_by('-is_default', '-pk')
    # ── Recent orders (overview tab — last 3) ──
    recent_orders = orders_qs.order_by('-date_ordered')[:3]
    # ── Forms ───────────────────────────────
    # Profile update form
    if ProfileUpdateForm:
        profile_form = ProfileUpdateForm(instance=user)
    else:
        profile_form = None
    # Password change form
    if CustomPasswordChangeForm:
        password_form = CustomPasswordChangeForm(user=user)
    elif PwdChng:
        password_form = PwdChng(user=user)
    else:
        password_form = None
    # Address form
    try:
        from .forms import AddressForm
        address_form = AddressForm()
    except ImportError:
        address_form = None
    # ── First-time payer check (for promo code) ──
    has_paid_order  = Order.objects.filter(user=user).exclude(payment_id='').exists()
    is_first_payment = not has_paid_order
    context = {
        'active_tab':       active_tab,
        'status_filter':    status_filter,
        'stats':            stats,
        'recent_orders':    recent_orders,
        'all_orders':       filtered_orders.order_by('-date_ordered'),
        'cart_items':       cart_items,
        'cart_total':       cart_total,
        'delivery_charge':  delivery_charge,
        'addresses':        addresses,
        'profile_form':     profile_form,
        'password_form':    password_form,
        'address_form':     address_form,
        'is_first_payment': is_first_payment,
    }
    return render(request, 'dashboard.html', context)

# PROFILE UPDATE  (dashboard → profile tab)
@login_required
def update_profile(request):
    if request.method == 'POST':
        # Use ProfileUpdateForm if available, else MyChngFrm
        FormClass = ProfileUpdateForm if ProfileUpdateForm else MyChngFrm
        if FormClass is None:
            messages.error(request, 'Profile form not available.')
            return redirect('/dashboard/?tab=profile')

        form = FormClass(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile updated successfully! 🌸')
        else:
            for field in form:
                for error in field.errors:
                    messages.error(request, f'{field.label}: {error}')

    return redirect('/dashboard/?tab=profile')

# CHANGE PASSWORD  (dashboard → password tab)
@login_required
def change_password(request):
    if request.method == 'POST':
        FormClass = CustomPasswordChangeForm if CustomPasswordChangeForm else PwdChng
        if FormClass is None:
            messages.error(request, 'Password form not available.')
            return redirect('/dashboard/?tab=password')

        form = FormClass(user=request.user, data=request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, 'Password changed successfully! 🔒')
        else:
            for field in form:
                for error in field.errors:
                    messages.error(request, f'{field.label}: {error}')

    return redirect('/dashboard/?tab=password')

# ADD TO CART
def add_to_cart(request, id):
    if request.user.is_authenticated:
        product   = get_object_or_404(Product, id=id)
        cart_item, created = CartItem.objects.get_or_create(
            product=product,
            user=request.user,
            defaults={'quantity': 0}
        )
        cart_item.quantity += 1
        cart_item.save()

        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            cart_items  = CartItem.objects.filter(user=request.user)
            cart_count  = sum(item.quantity for item in cart_items)
            subtotal    = sum(item.product.clean_price * item.quantity for item in cart_items)
            delivery_charge = 50 if 0 < subtotal < 899 else 0
            total_price = subtotal + delivery_charge
            cart_html   = render_to_string(
                'cart_partial.html',
                {'cart_items': cart_items},
                request=request
            )
            return JsonResponse({
                'success':     True,
                'cart_count':  cart_count,
                'total_price': total_price,
                'delivery_charge': delivery_charge,
                'cart_html':   cart_html,
                'item_quantity': cart_item.quantity,
                'product_id':   product.id,
            })

        return redirect(request.META.get('HTTP_REFERER', 'shop'))

    else:
        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'redirect': '/register/'})
        return redirect('reg-page')

# DECREMENT FROM CART  (shop page − button)
def decrement_from_cart(request, id):
    if request.user.is_authenticated:
        product = get_object_or_404(Product, id=id)
        try:
            cart_item = CartItem.objects.get(product=product, user=request.user)
        except CartItem.DoesNotExist:
            if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                return JsonResponse({'success': False})
            return redirect(request.META.get('HTTP_REFERER', 'shop'))

        cart_item.quantity -= 1
        if cart_item.quantity < 1:
            cart_item.delete()
            item_qty = 0
        else:
            cart_item.save()
            item_qty = cart_item.quantity

        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            cart_items  = CartItem.objects.filter(user=request.user)
            cart_count  = sum(item.quantity for item in cart_items)
            subtotal    = sum(item.product.clean_price * item.quantity for item in cart_items)
            delivery_charge = 50 if 0 < subtotal < 899 else 0
            total_price = subtotal + delivery_charge
            cart_html   = render_to_string(
                'cart_partial.html',
                {'cart_items': cart_items},
                request=request
            )
            return JsonResponse({
                'success':     True,
                'cart_count':  cart_count,
                'total_price': total_price,
                'delivery_charge': delivery_charge,
                'cart_html':   cart_html,
                'item_quantity': item_qty,
                'product_id':   product.id,
            })

        return redirect(request.META.get('HTTP_REFERER', 'shop'))
    else:
        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'redirect': '/register/'})
        return redirect('reg-page')

# VIEW CART
def view_cart(request):
    if request.user.is_authenticated:
        cart_items  = CartItem.objects.filter(user=request.user).select_related('product')
        subtotal    = sum(item.product.clean_price * item.quantity for item in cart_items)
        delivery_charge = 50 if 0 < subtotal < 899 else 0
        total_price = subtotal + delivery_charge
        
        return render(request, 'cart.html', {
            'cart_items':  cart_items,
            'subtotal':    subtotal,
            'total_price': total_price,
            'delivery_charge': delivery_charge,
        })
    return redirect('login')

# UPDATE CART ITEM QUANTITY
@login_required
def update_cart(request, item_id):
    if request.method == 'POST':
        quantity  = int(request.POST.get('quantity', 1))
        cart_item = get_object_or_404(CartItem, id=item_id, user=request.user)

        if quantity < 1:
            cart_item.delete()
        else:
            cart_item.quantity = quantity
            cart_item.save()

        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            cart_items  = CartItem.objects.filter(user=request.user)
            cart_count  = sum(item.quantity for item in cart_items)
            subtotal    = sum(item.product.clean_price * item.quantity for item in cart_items)
            delivery_charge = 50 if 0 < subtotal < 899 else 0
            total_price = subtotal + delivery_charge
            return JsonResponse({
                'success':     True,
                'cart_count':  cart_count,
                'subtotal':    subtotal,
                'delivery_charge': delivery_charge,
                'total_price': total_price,
            })

        messages.success(request, 'Cart updated.')
    return redirect(request.META.get('HTTP_REFERER', 'cart'))

# DELETE CART ITEM
@login_required
def delete_cart_item(request, item_id):
    if request.method == 'POST':
        cart_item = get_object_or_404(CartItem, id=item_id, user=request.user)
        cart_item.delete()

        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            cart_items  = CartItem.objects.filter(user=request.user)
            cart_count  = sum(item.quantity for item in cart_items)
            subtotal    = sum(item.product.clean_price * item.quantity for item in cart_items)
            delivery_charge = 50 if 0 < subtotal < 899 else 0
            total_price = subtotal + delivery_charge
            cart_html   = render_to_string(
                'cart_partial.html',
                {'cart_items': cart_items},
                request=request
            )
            return JsonResponse({
                'success':     True,
                'cart_count':  cart_count,
                'subtotal':    subtotal,
                'delivery_charge': delivery_charge,
                'total_price': total_price,
                'cart_html':   cart_html,
            })

    return redirect(request.META.get('HTTP_REFERER', 'cart'))

# REMOVE FROM CART  (dashboard cart tab)
@login_required
def remove_from_cart(request, item_id):
    """Same as delete_cart_item but redirects back to dashboard cart tab."""
    cart_item = get_object_or_404(CartItem, pk=item_id, user=request.user)
    cart_item.delete()
    return redirect('/dashboard/?tab=cart')

# REORDER  (dashboard orders tab)
@login_required
def reorder(request, order_id):
    original = get_object_or_404(Order, pk=order_id, user=request.user)
    new_order = Order.objects.create(
        user           = request.user,
        product        = original.product,
        quantity       = original.quantity,
        payment_status = 'processing',
        payment_id     = 'REORDER-' + str(uuid.uuid4()).replace('-', '').upper()[:8],
        address        = original.address,
    )
    messages.success(
        request,
        f'Reorder placed for {original.product.title}! '
        f'Order #{new_order.order_no} 🎂'
    )
    return redirect('/dashboard/?tab=orders')

# CANCEL ORDER  (dashboard orders tab)
@login_required
def cancel_order(request, order_id):
    """Mark a processing order as cancelled. Only POST requests are accepted."""
    if request.method == 'POST':
        order = get_object_or_404(Order, pk=order_id, user=request.user)
        if order.payment_status == 'processing':
            order.payment_status = 'cancelled'
            order.save()
            messages.success(
                request,
                f'Order #{order.order_no} for "{order.product.title}" has been cancelled. 🚫'
            )
        else:
            messages.error(
                request,
                f'Order #{order.order_no} cannot be cancelled '
                f'(current status: {order.payment_status}).'
            )
    return redirect('/dashboard/?tab=orders&status=cancelled')

# ADD ADDRESS  (dashboard addresses tab)
@login_required
def add_address(request):
    if request.method == 'POST':
        try:
            from .forms import AddressForm
            form = AddressForm(request.POST)
            if form.is_valid():
                addr      = form.save(commit=False)
                addr.user = request.user
                addr.save()
                messages.success(request, 'Address added successfully!')
            else:
                for field in form:
                    for error in field.errors:
                        messages.error(request, f'{field.label}: {error}')
        except ImportError:
            # Fallback: build Address directly from POST data
            Address.objects.create(
                user       = request.user,
                label      = request.POST.get('label', 'home'),
                full_name  = request.POST.get('full_name', ''),
                line1      = request.POST.get('line1', ''),
                line2      = request.POST.get('line2', ''),
                city       = request.POST.get('city', ''),
                pincode    = request.POST.get('pincode', ''),
                state      = request.POST.get('state', ''),
                mobile     = request.POST.get('mobile', ''),
                is_default = request.POST.get('is_default') == 'on',
            )
            messages.success(request, 'Address added!')

    return redirect('/dashboard/?tab=addresses')

# DELETE ADDRESS  (dashboard addresses tab)
@login_required
def delete_address(request, pk):
    addr = get_object_or_404(Address, pk=pk, user=request.user)
    addr.delete()
    messages.success(request, 'Address removed.')
    return redirect('/dashboard/?tab=addresses')

# SET DEFAULT ADDRESS  (dashboard addresses tab)
@login_required
def set_default_address(request, pk):
    addr            = get_object_or_404(Address, pk=pk, user=request.user)
    addr.is_default = True
    addr.save()          # Address.save() clears other defaults automatically
    messages.success(request, 'Default address updated.')
    return redirect('/dashboard/?tab=addresses')

# ACCOUNT  (legacy — kept for compatibility)
def account(request):
    if request.user.is_authenticated:
        if MyChngFrm is None:
            messages.error(request, 'Account form not configured.')
            return redirect('home')

        if request.method == 'POST':
            form = MyChngFrm(request.POST, instance=request.user)
            if form.is_valid():
                try:
                    form.save()
                    messages.success(request, 'Profile updated successfully.')
                except Exception:
                    messages.error(request, 'Profile could not be updated.')
        else:
            form = MyChngFrm(instance=request.user)

        return render(request, 'account.html', {'form': form})

    return redirect('login')

# CHANGE PASSWORD  (legacy page — kept)
def chngPwd(request):
    if request.user.is_authenticated:
        if PwdChng is None:
            messages.error(request, 'Password change form not configured.')
            return redirect('home')

        if request.method == 'POST':
            form = PwdChng(user=request.user, data=request.POST)
            if form.is_valid():
                user = form.save()
                update_session_auth_hash(request, user)
                messages.success(request, 'Password changed successfully.')
            else:
                messages.error(request, 'Please correct the errors below.')
        else:
            form = PwdChng(user=request.user)

        return render(request, 'chngPwd.html', {'form': form})

    return redirect('login')

# PAYMENT — INITIATE  (Razorpay)
@login_required
@require_POST
def initiate_payment(request):
    try:
        data = json.loads(request.body)
        
        # Calculate amount from DB securely
        cart_items = CartItem.objects.filter(user=request.user)
        if not cart_items.exists():
            return JsonResponse({'error': 'Cart is empty'}, status=400)
            
        subtotal = sum(item.product.clean_price * item.quantity for item in cart_items)
        delivery_charge = 50 if 0 < subtotal < 899 else 0
        total_price = subtotal + delivery_charge

        # ── Promo code handling ──
        promo_code = data.get('promo_code', '').strip().upper()
        discount = 0
        has_paid_order = Order.objects.filter(user=request.user).exclude(payment_id='').exists()
        is_first_payment = not has_paid_order

        if promo_code:
            if not is_first_payment:
                return JsonResponse({'error': 'Promo code is only valid for first-time orders.'}, status=400)
            if promo_code == 'DREAMY15':
                discount = round(total_price * 0.15, 2)
                total_price = round(total_price - discount, 2)
            else:
                return JsonResponse({'error': 'Code not applicable'}, status=400)

        amount = int(total_price * 100) # in paise

        client = razorpay.Client(
            auth=(settings.RAZORPAY_API_KEY, settings.RAZORPAY_API_SECRET)
        )

        payment_data = {
            'amount':   amount,
            'currency': 'INR',
            'receipt':  f'receipt_{request.user.id}_{int(total_price)}',
            'notes':    {'email': request.user.email},
        }

        order = client.order.create(data=payment_data)

        # Secure the cart state by storing it in session to prevent race conditions
        request.session['pending_razorpay_order'] = order['id']
        request.session['pending_cart_item_ids'] = list(cart_items.values_list('id', flat=True))

        response_data = {
            'id':          order['id'],
            'amount':      order['amount'],
            'currency':    order['currency'],
            'key':         settings.RAZORPAY_API_KEY,
            'name':        'Dreamy Bites',
            'description': 'Payment for Your Order',
        }
        return JsonResponse(response_data)
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

# PAYMENT — VERIFY (Razorpay Callback)
@login_required
@require_POST
def verify_payment(request):
    try:
        data = json.loads(request.body)
        razorpay_payment_id = data.get('razorpay_payment_id')
        razorpay_order_id = data.get('razorpay_order_id')
        razorpay_signature = data.get('razorpay_signature')
        address = data.get('address', '')

        client = razorpay.Client(
            auth=(settings.RAZORPAY_API_KEY, settings.RAZORPAY_API_SECRET)
        )

        params_dict = {
            'razorpay_order_id': razorpay_order_id,
            'razorpay_payment_id': razorpay_payment_id,
            'razorpay_signature': razorpay_signature
        }

        # Verify the payment signature
        client.utility.verify_payment_signature(params_dict)
        
        # Verify order matches session
        if request.session.get('pending_razorpay_order') != razorpay_order_id:
             return JsonResponse({'error': 'Order session mismatch'}, status=400)

        # If successful, create Orders ONLY for the items that were in the cart at checkout
        pending_item_ids = request.session.get('pending_cart_item_ids', [])
        cart_items = CartItem.objects.filter(id__in=pending_item_ids, user=request.user)
        
        if not cart_items.exists():
             return JsonResponse({'error': 'No pending items found'}, status=400)

        for cart in cart_items:
            Order.objects.create(
                user           = request.user,
                product        = cart.product,
                quantity       = cart.quantity,
                payment_status = 'processing',  # Mark as processing after successful payment
                address        = address,
                payment_id     = razorpay_payment_id
            )
        cart_items.delete()
        
        # Clear session data
        if 'pending_razorpay_order' in request.session:
            del request.session['pending_razorpay_order']
        if 'pending_cart_item_ids' in request.session:
            del request.session['pending_cart_item_ids']

        return JsonResponse({'success': True})
    except razorpay.errors.SignatureVerificationError:
        return JsonResponse({'error': 'Invalid Signature'}, status=400)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

# PAYMENT SUCCESS
def payment_success(request):
    return render(request, 'payment_success.html')

# MY ORDERS 
def my_orders(request):
    orders = Order.objects.filter(
        user=request.user
    ).select_related('product').order_by('-date_ordered')
    return render(request, 'my_orders.html', {'orders': orders})

# CART COUNT  (AJAX helper for navbar badge)
@login_required
def cart_count_ajax(request):
    count = CartItem.objects.filter(user=request.user)\
                            .aggregate(total=Sum('quantity'))['total'] or 0
    return JsonResponse({'count': count})