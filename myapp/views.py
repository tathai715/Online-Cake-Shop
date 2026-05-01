from django.shortcuts import render
from django.http import HttpResponse
from . forms import RegistrationForm

# Create your views here.
def home(request):
    return render(request, 'home.html')

def about(request):
    return render(request, 'about.html')
    #return HttpResponse('<h1>About Page</h1>')

def shop(request):
    return render(request,'shop.html')

def contact(request):
    return render(request, 'contact.html')

def registration(request):
    return render(request, '')