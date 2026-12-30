from django.contrib import admin

from .models import Profile, Result, Review, Transaction

admin.site.register(Profile)
admin.site.register(Transaction)
admin.site.register(Review)
admin.site.register(Result)
