from django.urls import path

from . import views

app_name = 'fraud'
urlpatterns = [
    path('api/login/', views.login_view),
    path('api/logout/', views.logout_view),
    path('api/user/', views.user_view),
    path('api/results/', views.results),
    path('api/transactions/', views.transactions),
    path('api/transaction/<int:transaction_id>', views.transaction_detail),
    path('api/reviews/', views.reviews),
    path('api/review/<int:review_id>', views.review_detail),
    path('api/summary/<int:false_block_cost>', views.summary),
]
