from rest_framework import generics, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from .models import Website, Comparison, UserProfile, SearchQuery, PriceAlert, PriceHistory
from .serializers import (
    ComparisonSerializer,
    UserSerializer,
    UserProfileSerializer,
)
from .json_manager import JSONDataManager
import logging

logger = logging.getLogger(__name__)



class ProductPagination(PageNumberPagination):
    page_size = 50
    page_size_query_param = 'page_size'
    max_page_size = 200



class ComparisonListCreateView(generics.ListCreateAPIView):
    serializer_class = ComparisonSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Comparison.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class ComparisonDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ComparisonSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Comparison.objects.filter(user=self.request.user)



@api_view(['POST'])
@permission_classes([AllowAny])
def register_user(request):
    username = request.data.get('username')
    email = request.data.get('email')
    password = request.data.get('password')
    first_name = request.data.get('first_name', '')
    last_name = request.data.get('last_name', '')

    if not username or not email or not password:
        return Response({'error': 'Username, email, and password are required'}, status=400)

    if User.objects.filter(username=username).exists():
        return Response({'error': 'Username already exists'}, status=400)

    if User.objects.filter(email=email).exists():
        return Response({'error': 'Email already exists'}, status=400)

    user = User.objects.create_user(
        username=username,
        email=email,
        password=password,
        first_name=first_name,
        last_name=last_name,
    )
    UserProfile.objects.create(user=user)
    return Response({'message': 'User created successfully', 'user_id': user.id}, status=201)  



@api_view(['POST'])
@permission_classes([AllowAny])
def login_user(request):
    username = request.data.get('username')
    password = request.data.get('password')

    if not username or not password:
        return Response({'error': 'Username and password are required'}, status=400)

    user = authenticate(username=username, password=password)
    if user is None:
        return Response({'error': 'Invalid credentials'}, status=401)

    login(request, user)
    return Response({'message': 'Login successful', 'user': UserSerializer(user).data})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def logout_user(request):
    logout(request)
    return Response({'message': 'Logout successful'})


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def user_profile(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    serializer = UserProfileSerializer(profile)
    return Response(serializer.data)


@api_view(['PUT'])
@permission_classes([IsAuthenticated])
def update_profile(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    serializer = UserProfileSerializer(profile, data=request.data, partial=True)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data)
    return Response(serializer.errors, status=400)



@api_view(['GET'])
@permission_classes([AllowAny])
def search_and_compare(request):
    """Full-text product search across JSON listings."""
    query = request.GET.get('q') or request.GET.get('search', '')
    category = request.GET.get('category', '').strip()
    brand = request.GET.get('brand', '').strip()
    min_price = request.GET.get('min_price')
    max_price = request.GET.get('max_price')
    site = request.GET.get('site', '').strip()

    json_manager = JSONDataManager()

    # Validate filters
    category = category.lower() if category.lower() in json_manager.get_categories() else ''
    brand = brand.lower() if brand.lower() in json_manager.get_brands() else ''
    site = site.lower() if site.lower() in json_manager.get_sites() else ''

    try:
        min_price = float(min_price) if min_price else None
        max_price = float(max_price) if max_price else None
    except ValueError:
        return Response({'error': 'Invalid price filter'}, status=400)

    filtered = json_manager.search_products(
        query=query,
        category=category,
        brand=brand,
        min_price=min_price,
        max_price=max_price,
        site=site,
    )

    paginator = ProductPagination()
    page = paginator.paginate_queryset(filtered, request)
    return Response({
        'products': page,
        'total_products': len(filtered),
        'next': paginator.get_next_link(),
        'previous': paginator.get_previous_link(),
    })


@api_view(['GET'])
@permission_classes([AllowAny])
def get_product_prices(request, product_id):
    """Return all site listings for a product (based on name)."""
    json_manager = JSONDataManager()
    listing = json_manager.get_product_by_id(int(product_id))
    if not listing:
        return Response({'error': 'Product not found'}, status=404)

    variants = json_manager.get_products_by_name(listing.get('name', ''))
    prices = [
        {
            'id': v.get('id'),
            'website': v.get('website'),
            'price': float(v.get('price')) if v.get('price') else None,
            'product_url': v.get('product_url'),
            'image_url': v.get('image_url'),
            'availability': v.get('availability'),
        }
        for v in variants
    ]
    lowest = min([p['price'] for p in prices if p['price'] is not None], default=None)
    return Response({'product': listing, 'prices': prices, 'lowest_price': lowest})


@api_view(['GET'])
@permission_classes([AllowAny])
def get_product_details(request, product_id):
    """Return a listing and its variants (file-based)."""
    json_manager = JSONDataManager()
    product = json_manager.get_product_by_id(product_id)
    if not product:
        return Response({'error': 'Product not found'}, status=404)

    variants = json_manager.get_products_by_name(product.get('name', ''))
    return Response({
        'product': product,
        'variants': variants,
        'total_variants': len(variants),
    })


@api_view(['GET'])
@permission_classes([AllowAny])
def get_categories(request):
    return Response({'categories': JSONDataManager().get_categories()})


@api_view(['GET'])
@permission_classes([AllowAny])
def get_brands(request):
    return Response({'brands': JSONDataManager().get_brands()})


@api_view(['GET'])
@permission_classes([AllowAny])
def get_sites(request):
    return Response({'sites': JSONDataManager().get_sites()})


@api_view(['GET'])
@permission_classes([AllowAny])
def get_price_range(request):
    return Response({'price_range': JSONDataManager().get_price_range()})


@api_view(['GET'])
@permission_classes([AllowAny])
def load_sample_data(request):
    jm = JSONDataManager()
    return Response({
        'message': f'Sample data loaded successfully. {len(jm.products)} products available.',
        'products_count': len(jm.products),
    })

