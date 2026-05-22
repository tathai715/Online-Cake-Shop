"""
URL configuration for myproject project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from myapp import views 
from django.conf.urls.static import static
from django.conf import settings

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.home, name='home'),         
    path('about/', views.about, name='about'),
    path('shop/',views.shop, name='shop'),
    path('contact/',views.contact, name='contact'), 
    path('', include('myapp.urls')),

    path('',               views.home,             name='home'),
    path('about/',         views.about,             name='about'),
    path('shop/',          views.shop,              name='shop'),
    path('contact/',       views.contact,           name='contact'),

    # Auth
    path('register/',      views.register,          name='reg-page'),
    path('login/',         views.login_view,        name='login'),
    path('logout/',        views.logout_view,       name='logout'),

    # Dashboard (tab-based — all on one URL)
    path('dashboard/',     views.dashboard,         name='dashboard'),

    # Dashboard actions
    path('dashboard/profile/',               views.update_profile,       name='update-profile'),
    path('dashboard/password/',              views.change_password,      name='change-password'),
    path('dashboard/reorder/<int:order_id>/',views.reorder,              name='reorder'),
    path('dashboard/address/add/',           views.add_address,          name='add-address'),
    path('dashboard/address/<int:pk>/delete/',   views.delete_address,   name='delete-address'),
    path('dashboard/address/<int:pk>/default/',  views.set_default_address, name='default-address'),

    # Cart
    path('cart/',                            views.view_cart,            name='cart'),
    path('cart/add/<int:id>/',               views.add_to_cart,          name='add-to-cart'),
    path('cart/decrement/<int:id>/',          views.decrement_from_cart,  name='decrement-from-cart'),
    path('cart/update/<int:item_id>/',       views.update_cart,          name='update-cart'),
    path('cart/delete/<int:item_id>/',       views.delete_cart_item,     name='delete-cart-item'),
    path('cart/remove/<int:item_id>/',       views.remove_from_cart,     name='remove-from-cart'),
    path('cart/count/',                      views.cart_count_ajax,      name='cart-count'),


    # Payment
    path('payment/initiate/',                views.initiate_payment,     name='initiate-payment'),
    path('payment/verify/',                  views.verify_payment,       name='verify_payment'),
    path('payment/success/',                 views.payment_success,      name='payment_success'),

    # Legacy pages (kept working)
    path('my-orders/',                       views.my_orders,            name='my-orders'),
    path('account/',                         views.account,              name='account'),
    path('change-password/',                 views.chngPwd,              name='chng-pwd'),

] 
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)