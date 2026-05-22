from django.urls import path
from  . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('about',views.about,name='about'),
    path('shop',views.shop,name='shop'),
    path('contact',views.contact,name='contact'),
    path('register', views.register, name='reg-page'),
    path('login', views.login_view, name='login'),
    path('logout', views.logout_view, name='logout'),
    path("dashboard/", views.dashboard, name="dashboard"),
    path('addtocart/<int:id>', views.add_to_cart, name='addtocart'),
    path('cart', views.view_cart, name='cart'),
    path('cart/update/<int:item_id>/', views.update_cart, name='update_cart'),
    path('cart/delete/<int:item_id>/', views.delete_cart_item, name='delete_cart_item'),
    path('cart/account', views.account, name='account'),
    path('initiate-payment/', views.initiate_payment, name='initiate_payment'),
    path('verify-payment/', views.verify_payment, name='verify_payment'),
    path('payment-success/', views.payment_success, name='payment_success'),
    path("my-orders/", views.my_orders, name="my_orders"),
    path('chngpass', views.chngPwd, name="chngpass"),
    path('orders/<int:order_id>/cancel/', views.cancel_order, name='cancel_order'),
    path('orders/<int:order_id>/reorder/', views.reorder, name='reorder'),
    path('cart/remove/<int:item_id>/', views.remove_from_cart, name='remove-from-cart'),
]
