# PC Parts Price Comparator

A comprehensive web application for comparing PC parts prices across multiple e-commerce websites in real-time. Built with Django backend and modern frontend technologies.

## 🚀 Features

### Real-Time Price Comparison
- **Multi-Website Scraping**: Automatically fetches prices from Amazon, Flipkart, MDComputers, VedantComputers, and more
- **Live Price Updates**: Real-time price comparison across all major PC parts retailers
- **Price History Tracking**: Track price changes over time
- **Price Alerts**: Set alerts for when prices drop below your target

### Frontend Pages
- **Home Page**: Search interface with featured categories and trending products
- **Search Results Page**: Real-time price comparison across all websites
- **Login/Signup Pages**: User authentication with session management
- **Comparison Page**: Side-by-side product comparison with saved comparisons
- **Price Alert Management**: Manage your price alerts and notifications

### Advanced Features
- **Smart Product Matching**: Groups similar products from different websites
- **Price Range Display**: Shows price ranges and lowest prices
- **Website Availability**: Shows stock status and availability
- **Direct Product Links**: Click to view products on original websites
- **User Accounts**: Save searches, comparisons, and price alerts
- **Admin Panel**: Manage scrapers, products, and monitor system

## 🛠 Tech Stack

### Frontend
- **HTML5**: Semantic markup
- **CSS3**: Custom styles with Tailwind CSS
- **JavaScript**: Vanilla JS for dynamic functionality
- **Tailwind CSS**: Utility-first CSS framework

### Backend
- **Django 4.2.7**: Python web framework
- **Django REST Framework**: API development
- **SQLite**: Database for user data and price history
- **Web Scraping**: BeautifulSoup4, Selenium, Requests
- **Task Queue**: Celery for background price updates
- **Redis**: Caching and task queue backend

### Web Scraping
- **BeautifulSoup4**: HTML parsing
- **Selenium**: Dynamic content scraping
- **Requests**: HTTP requests with session management
- **Fake User Agent**: Rotating user agents for scraping
- **Rate Limiting**: Respectful scraping with delays

## Installation & Setup

### Prerequisites
- Python 3.8+
- pip (Python package manager)

### Installation Steps

1. **Clone or download the project**
   ```bash
   cd pc_parts_comparator
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run database migrations**
   ```bash
   python manage.py migrate
   ```

4. **Create a superuser (optional)**
   ```bash
   python manage.py createsuperuser
   ```

5. **Start the development server**
   ```bash
   python manage.py runserver
   ```

6. **Access the application**
   - Open your browser and go to `http://localhost:8000`
   - The application will automatically load data from `products.json`

## 📁 Data Structure

The application uses a `products.json` file to store product data. Here's the structure:

```json
[
  {
    "id": 1,
    "name": "Intel Core i5-12400F",
    "category": "CPU",
    "price": 14999,
    "site": "Amazon",
    "url": "https://www.amazon.in/dp/B09NPJRDGD",
    "image": "https://m.media-amazon.com/images/I/61VfL+3UvEL._AC_SL1500_.jpg",
    "brand": "Intel",
    "availability": "In Stock",
    "rating": 4.5
  }
]
```

### Adding New Products
To add new products, simply edit the `products.json` file and add new entries following the same structure. The application will automatically pick up the changes.

### Supported Websites
- Amazon
- Flipkart
- MDComputers
- VedantComputers

## API Endpoints

### Authentication
- `POST /api/register/` - User registration
- `POST /api/login/` - User login
- `POST /api/logout/` - User logout

### Products
- `GET /api/products/` - List all products (with search/filtering)
- `GET /api/products/{id}/` - Get product details
- `POST /api/products/` - Create product (admin only)

### Comparisons
- `GET /api/comparisons/` - List user's comparisons
- `POST /api/comparisons/` - Create new comparison
- `GET /api/comparisons/{id}/` - Get comparison details
- `PUT /api/comparisons/{id}/` - Update comparison
- `DELETE /api/comparisons/{id}/` - Delete comparison

### Utility
- `GET /api/load-sample-data/` - Load sample PC parts data

## Usage

### For Users
1. **Browse Products**: Use the home page to search for PC parts
2. **Search & Filter**: Use the search page to find specific products
3. **Compare Products**: Add products to comparison and view side-by-side specs
4. **Save Comparisons**: Save your comparisons for later viewing
5. **User Account**: Sign up to save comparisons and manage your account

### For Developers
1. **API Integration**: Use the REST API endpoints for custom integrations
2. **Data Management**: Add products through the admin interface or API
3. **Customization**: Modify templates and styles as needed

## Project Structure

```
pc_parts_comparator/
├── api/                    # Django app for API
│   ├── models.py          # Database models
│   ├── views.py           # API views
│   ├── serializers.py     # Data serializers
│   └── urls.py            # API URL patterns
├── pc_comparator/         # Django project settings
│   ├── settings.py        # Project configuration
│   └── urls.py            # Main URL patterns
├── templates/             # HTML templates
│   ├── base.html          # Base template
│   ├── index.html         # Home page
│   ├── login.html         # Login page
│   ├── signup.html        # Registration page
│   ├── search-results.html # Search results page
│   └── comparison.html    # Comparison page
├── static/                # Static files
│   ├── css/
│   │   └── style.css      # Custom CSS
│   └── js/
│       └── main.js        # Main JavaScript
├── manage.py              # Django management script
└── requirements.txt       # Python dependencies
```

## Features in Detail

### Search & Filtering
- Text search across product names, brands, and descriptions
- Category filtering (CPU, GPU, RAM, etc.)
- Brand filtering
- Price range filtering
- Sorting by name, price, brand

### Product Comparison
- Compare up to 4 products simultaneously
- Side-by-side specification comparison
- Save comparisons for later viewing
- Load saved comparisons
- Remove products from comparison

### User Management
- Secure user registration and login
- Session-based authentication
- User profile management
- Saved comparisons per user

### Responsive Design
- Mobile-first responsive design
- Tailwind CSS for consistent styling
- Modern UI/UX with smooth animations
- Cross-browser compatibility

## Sample Data

The application includes sample data for:
- Intel and AMD processors
- NVIDIA and AMD graphics cards
- Various RAM modules
- And more PC components

## Development

### Adding New Products
1. Use the Django admin interface at `/admin/`
2. Or use the API endpoint `POST /api/products/`
3. Or modify the `load_sample_data` function in `api/views.py`

### Customizing the UI
1. Modify templates in the `templates/` directory
2. Update styles in `static/css/style.css`
3. Add JavaScript functionality in `static/js/main.js`

### Database Management
- SQLite database file: `db.sqlite3`
- Run migrations: `python manage.py makemigrations && python manage.py migrate`
- Create superuser: `python manage.py createsuperuser`

## License

This project is open source and available under the MIT License.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## Support

For support or questions, please open an issue in the repository.
