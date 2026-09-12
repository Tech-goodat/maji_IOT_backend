from django.contrib import admin
from .models import CustomUser, Household


# Register your models here.
admin.site.register(CustomUser)
admin.site.register(Household)