from django.urls import path
from . import views

urlpatterns = [
    # FILE-BASED PRODUCT ENDPOINTS
    path('products/<int:product_id>/prices/', views.get_product_prices, name='product-prices'),
    path('products/<int:product_id>/details/', views.get_product_details, name='product-details'),
    path('search-compare/', views.search_and_compare, name='search-compare'),

    # --- FILTER DATA ENDPOINTS ---
    path('categories/', views.get_categories, name='get-categories'),
    path('brands/', views.get_brands, name='get-brands'),
    path('sites/', views.get_sites, name='get-sites'),
    path('price-range/', views.get_price_range, name='get-price-range'),

    # --- COMPARISONS ---
    path('comparisons/', views.ComparisonListCreateView.as_view(), name='comparison-list'),
    path('comparisons/<int:pk>/', views.ComparisonDetailView.as_view(), name='comparison-detail'),

    # --- AUTHENTICATION ---
    path('register/', views.register_user, name='register'),
    path('login/', views.login_user, name='login'),
    path('logout/', views.logout_user, name='logout'),

    # --- USER PROFILE ---
    path('profile/', views.user_profile, name='user-profile'),
    path('profile/update/', views.update_profile, name='update-profile'),

    # --- PRICE ALERTS ---
    # path('price-alerts/', views.create_price_alert, name='create-price-alert'),

    # --- UTILITY ---
    path('load-sample-data/', views.load_sample_data, name='load-sample-data'),
]
