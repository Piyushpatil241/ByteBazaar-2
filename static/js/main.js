// Global state
let currentUser = null;
let currentFilters = {};

// Initialize app when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    initializeApp();
    updateComparisonBadge();
});

function initializeApp() {
    // Check if user is logged in
    checkAuthStatus();
    
    // Set up global event listeners
    setupGlobalEventListeners();

    // Set up sort dropdown listener (only on search page where loadProducts exists)
    const sortSelect = document.getElementById('sort-select');
    if (sortSelect && typeof loadProducts === 'function') {
        sortSelect.addEventListener('change', () => {
            currentFilters.sort = sortSelect.value; // update current sort
            loadProducts(); // reload products with new sort
        });
    }
}




function checkAuthStatus() {
    const userData = localStorage.getItem('user');
    if (userData) {
        try {
            currentUser = JSON.parse(userData);
            updateAuthUI();
        } catch (error) {
            console.error('Error parsing user data:', error);
            localStorage.removeItem('user');
        }
    }
}

function updateAuthUI() {
    const authButtons = document.getElementById('auth-buttons');
    const userMenu = document.getElementById('user-menu');
    const username = document.getElementById('username');

    if (currentUser) {
        if (authButtons) authButtons.classList.add('hidden');
        if (userMenu) {
            userMenu.classList.remove('hidden');
            if (username) username.textContent = currentUser.username;
        }
    } else {
        if (authButtons) authButtons.classList.remove('hidden');
        if (userMenu) userMenu.classList.add('hidden');
    }
}

function setupGlobalEventListeners() {
    // Logout functionality
    const logoutBtn = document.getElementById('logout-btn');
    if (logoutBtn) {
        logoutBtn.addEventListener('click', logout);
    }
}

async function logout() {
    try {
        const response = await fetch('/api/logout/', {
            method: 'POST',
            headers: {
                'X-CSRFToken': getCookie('csrftoken')
            },
            credentials: 'include'
        });

        if (response.ok) {
            currentUser = null;
            localStorage.removeItem('user');
            updateAuthUI();
            window.location.href = '/';
        } else {
            console.error('Logout failed');
        }
    } catch (error) {
        console.error('Logout error:', error);
    }
}

// Utility functions
function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

function showNotification(message, type = 'info') {
    // Create notification element
    const notification = document.createElement('div');
    notification.className = `fixed top-4 right-4 z-50 p-4 rounded-lg shadow-lg ${
        type === 'success' ? 'bg-green-500 text-white' :
        type === 'error' ? 'bg-red-500 text-white' :
        type === 'warning' ? 'bg-yellow-500 text-white' :
        'bg-blue-500 text-white'
    }`;
    notification.textContent = message;

    document.body.appendChild(notification);

    // Remove notification after 3 seconds
    setTimeout(() => {
        notification.remove();
    }, 3000);
}

function formatPrice(price) {
    return new Intl.NumberFormat('en-IN', {
        style: 'currency',
        currency: 'INR',
        minimumFractionDigits: 0,
        maximumFractionDigits: 0
    }).format(price);
}

function formatDate(dateString) {
    return new Date(dateString).toLocaleDateString('en-US', {
        year: 'numeric',
        month: 'short',
        day: 'numeric'
    });
}

// API helper functions
async function apiRequest(url, options = {}) {
    const defaultOptions = {
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': getCookie('csrftoken')
        },
        credentials: 'include'
    };

    const mergedOptions = { ...defaultOptions, ...options };
    
    if (mergedOptions.body && typeof mergedOptions.body === 'object') {
        mergedOptions.body = JSON.stringify(mergedOptions.body);
    }

    try {
        const response = await fetch(url, mergedOptions);
        const data = await response.json();
        
        if (!response.ok) {
            throw new Error(data.error || 'API request failed');
        }
        
        return data;
    } catch (error) {
        console.error('API request error:', error);
        throw error;
    }
}

// Product comparison functions
function addToComparison(productId) {
    // Get current comparison from localStorage
    let comparison = JSON.parse(localStorage.getItem('comparison') || '[]');
    
    if (comparison.includes(productId)) {
        showNotification('Product already in comparison', 'warning');
        return;
    }
    
    if (comparison.length >= 4) {
        showNotification('You can compare up to 4 products at once', 'warning');
        return;
    }
    
    comparison.push(productId);
    localStorage.setItem('comparison', JSON.stringify(comparison));
    showNotification('Product added to comparison', 'success');
    updateComparisonBadge();
}

function removeFromComparison(productId) {
    let comparison = JSON.parse(localStorage.getItem('comparison') || '[]');
    comparison = comparison.filter(id => id !== productId);
    localStorage.setItem('comparison', JSON.stringify(comparison));
    updateComparisonBadge();
}

function updateComparisonBadge() {
    const comparison = JSON.parse(localStorage.getItem('comparison') || '[]');
    const badge = document.getElementById('comparison-badge');
    
    if (badge) {
        if (comparison.length > 0) {
            badge.textContent = comparison.length;
            badge.classList.remove('hidden');
        } else {
            badge.classList.add('hidden');
        }
    }
}

// Search functionality
function performSearch(query, filters = {}) {
    const params = new URLSearchParams();

    const trimmedQuery = query?.trim();
    if (trimmedQuery) params.append('q', trimmedQuery);

    const filterMap = {
        category: 'category',
        brand: 'brand',
        minPrice: 'min_price',
        maxPrice: 'max_price',
        site: 'site'
    };

    for (const key in filters) {
        if (filters[key] && filterMap[key]) {
            let value = String(filters[key]).trim();
            // Remove any invalid characters
            value = value.replace(/[^a-zA-Z0-9-_ ]/g, '');
            if (value) params.append(filterMap[key], value);
        }
    }

    const url = params.toString() ? `/search/?${params.toString()}` : '/search/';
    window.location.href = url;
}



// Comparison badge is now initialized in the main DOMContentLoaded listener above
