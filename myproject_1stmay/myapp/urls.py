from django.urls import path
from  . import views

urlpatterns = [
    path(' ',views.home, name='home-page'),
    path('about',views.about,name='abt-page'),
    path('contact',views.contact,name='contact-page'),
]