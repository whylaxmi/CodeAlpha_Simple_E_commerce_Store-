/*
   Luxury E-Commerce Core Interactivity
*/

document.addEventListener('DOMContentLoaded', function () {
    // 1. Initialize AOS Animations if present
    if (typeof AOS !== 'undefined') {
        AOS.init({
            duration: 800,
            easing: 'ease-out-quad',
            once: true
        });
    }

    // 2. Sticky Navbar on Scroll
    const navbar = document.querySelector('.main-navbar');
    if (navbar) {
        window.addEventListener('scroll', function () {
            if (window.scrollY > 40) {
                navbar.classList.add('sticky-nav');
            } else {
                navbar.classList.remove('sticky-nav');
            }
        });
    }

    // 3. Dark/Light Mode Theme Toggle
    const themeToggleBtn = document.getElementById('theme-toggle');
    if (themeToggleBtn) {
        // Check for saved theme preference, otherwise use system preference
        const currentTheme = localStorage.getItem('theme') || (window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
        document.documentElement.setAttribute('data-bs-theme', currentTheme);
        updateThemeToggleUI(currentTheme);

        themeToggleBtn.addEventListener('click', function () {
            let activeTheme = document.documentElement.getAttribute('data-bs-theme');
            let newTheme = activeTheme === 'dark' ? 'light' : 'dark';
            document.documentElement.setAttribute('data-bs-theme', newTheme);
            localStorage.setItem('theme', newTheme);
            updateThemeToggleUI(newTheme);
            showToast(`Switched to ${newTheme.toUpperCase()} mode`, 'info');
        });
    }

    function updateThemeToggleUI(theme) {
        const icon = themeToggleBtn.querySelector('i');
        if (icon) {
            if (theme === 'dark') {
                icon.className = 'fas fa-sun';
            } else {
                icon.className = 'fas fa-moon';
            }
        }
    }

    // 4. Live Search Suggestions
    const searchInput = document.getElementById('navbar-search-input');
    const suggestionsDropdown = document.getElementById('search-suggestions-dropdown');
    
    if (searchInput && suggestionsDropdown) {
        searchInput.addEventListener('input', function () {
            const query = this.value.trim();
            if (query.length < 2) {
                suggestionsDropdown.style.display = 'none';
                return;
            }

            // Fetch suggestions from Django backend endpoint
            fetch(`/shop/search-suggestions/?q=${encodeURIComponent(query)}`)
                .then(response => response.json())
                .then(data => {
                    suggestionsDropdown.innerHTML = '';
                    if (data.results && data.results.length > 0) {
                        data.results.forEach(item => {
                            const suggestionLink = document.createElement('a');
                            suggestionLink.href = `/shop/product/${item.slug}/`;
                            suggestionLink.className = 'suggestion-item';
                            suggestionLink.innerHTML = `
                                <img src="${item.image}" alt="${item.name}" class="suggestion-img">
                                <div class="suggestion-info">
                                    <span class="suggestion-name">${item.name}</span>
                                    <span class="suggestion-price">$${parseFloat(item.price).toFixed(2)}</span>
                                </div>
                            `;
                            suggestionsDropdown.appendChild(suggestionLink);
                        });
                        suggestionsDropdown.style.display = 'block';
                    } else {
                        suggestionsDropdown.innerHTML = '<div class="p-3 text-muted text-center" style="font-size:0.8rem;">No products found</div>';
                        suggestionsDropdown.style.display = 'block';
                    }
                })
                .catch(error => {
                    console.error('Suggestions error:', error);
                });
        });

        // Close dropdown when clicking outside
        document.addEventListener('click', function (e) {
            if (!searchInput.contains(e.target) && !suggestionsDropdown.contains(e.target)) {
                suggestionsDropdown.style.display = 'none';
            }
        });
    }

    // 5. Flash Sale Countdown Timer
    const countdownElement = document.getElementById('flash-sale-countdown');
    if (countdownElement) {
        // Hardcode a target date e.g. 3 days from now for constant active sale look
        const targetDate = new Date();
        targetDate.setDate(targetDate.getDate() + 3);

        function updateCountdown() {
            const now = new Date().getTime();
            const difference = targetDate - now;

            const days = Math.floor(difference / (1000 * 60 * 60 * 24));
            const hours = Math.floor((difference % (1000 * 60 * 60 * 24)) / (1000 * 60 * 60));
            const minutes = Math.floor((difference % (1000 * 60 * 60)) / (1000 * 60));
            const seconds = Math.floor((difference % (1000 * 60)) / 1000);

            document.getElementById('cd-days').innerText = String(days).padStart(2, '0');
            document.getElementById('cd-hours').innerText = String(hours).padStart(2, '0');
            document.getElementById('cd-minutes').innerText = String(minutes).padStart(2, '0');
            document.getElementById('cd-seconds').innerText = String(seconds).padStart(2, '0');

            if (difference < 0) {
                clearInterval(countdownInterval);
                countdownElement.innerHTML = '<span class="text-uppercase tracking-wider">Sale Ended</span>';
            }
        }

        updateCountdown();
        const countdownInterval = setInterval(updateCountdown, 1000);
    }

    // 6. Back To Top Button
    const backToTopBtn = document.getElementById('back-to-top');
    if (backToTopBtn) {
        window.addEventListener('scroll', function () {
            if (window.scrollY > 400) {
                backToTopBtn.style.display = 'flex';
            } else {
                backToTopBtn.style.display = 'none';
            }
        });

        backToTopBtn.addEventListener('click', function () {
            window.scrollTo({
                top: 0,
                behavior: 'smooth'
            });
        });
    }

    // 7. Recently Purchased Popup Simulator (Nike/Zara inspired micro-notification)
    const cities = ['New York', 'Paris', 'London', 'Tokyo', 'Milan', 'Los Angeles', 'Berlin', 'Sydney'];
    const names = ['Sophia', 'Olivia', 'Ethan', 'Liam', 'Isabella', 'Alexander', 'Emma', 'Charlotte'];
    const products = [
        { name: 'Peach Silk Slip Dress', img: 'https://images.unsplash.com/photo-1490481651871-ab68de25d43d?auto=format&fit=crop&w=100&q=80' },
        { name: 'Minimalist Cotton Trench Coat', img: 'https://images.unsplash.com/photo-1591047139829-d91aecb6caea?auto=format&fit=crop&w=100&q=80' },
        { name: 'Nike Air Max Elite Runner', img: 'https://images.unsplash.com/photo-1542291026-7eec264c27ff?auto=format&fit=crop&w=100&q=80' },
        { name: 'Luxury Leather Crossbody Bag', img: 'https://images.unsplash.com/photo-1548036328-c9fa89d128fa?auto=format&fit=crop&w=100&q=80' }
    ];

    const purchasePopup = document.getElementById('purchase-popup');
    if (purchasePopup) {
        function triggerPurchasePopup() {
            const randomCity = cities[Math.floor(Math.random() * cities.length)];
            const randomName = names[Math.floor(Math.random() * names.length)];
            const randomProduct = products[Math.floor(Math.random() * products.length)];
            
            // Set content
            purchasePopup.querySelector('.purchase-img').src = randomProduct.img;
            purchasePopup.querySelector('.purchase-details').innerHTML = `
                <strong>${randomName}</strong> in ${randomCity} just purchased the <br>
                <span style="color: var(--lux-coral); font-weight:600;">${randomProduct.name}</span> <span class="text-muted">(2 mins ago)</span>
            `;

            // Slide in
            purchasePopup.classList.add('show');

            // Slide out after 5 seconds
            setTimeout(function () {
                purchasePopup.classList.remove('show');
            }, 5000);
        }

        // Wait 10 seconds initially, then repeat every 35 seconds
        setTimeout(function () {
            triggerPurchasePopup();
            setInterval(triggerPurchasePopup, 35000);
        }, 10000);
    }

    // 8. Product Detail Thumbnail Swapping
    const thumbItems = document.querySelectorAll('.product-thumb-item');
    const mainDetailImg = document.querySelector('.product-detail-main-img');
    if (thumbItems.length > 0 && mainDetailImg) {
        thumbItems.forEach(item => {
            item.addEventListener('click', function () {
                thumbItems.forEach(t => t.classList.remove('active'));
                this.classList.add('active');
                const newSrc = this.dataset.src;
                mainDetailImg.src = newSrc;
            });
        });
    }

    // 9. Quick View Modal AJAX Handler
    const quickViewModal = document.getElementById('quickViewModal');
    if (quickViewModal) {
        quickViewModal.addEventListener('show.bs.modal', function (event) {
            const button = event.relatedTarget;
            const productSlug = button.getAttribute('data-slug');
            
            // Fetch product details
            fetch(`/shop/quick-view/${productSlug}/`)
                .then(response => response.json())
                .then(data => {
                    if (data.status === 'success') {
                        // Set details in modal
                        quickViewModal.querySelector('#qv-product-name').innerText = data.name;
                        quickViewModal.querySelector('#qv-product-brand').innerText = data.brand;
                        quickViewModal.querySelector('#qv-product-category').innerText = data.category;
                        quickViewModal.querySelector('#qv-product-description').innerText = data.short_description || data.description.substring(0, 150) + '...';
                        
                        let priceHTML = '';
                        if (data.discount_price) {
                            priceHTML = `<span class="price-discount">$${data.discount_price}</span> <span class="price-original">$${data.price}</span>`;
                        } else {
                            priceHTML = `<span>$${data.price}</span>`;
                        }
                        quickViewModal.querySelector('#qv-product-price').innerHTML = priceHTML;
                        quickViewModal.querySelector('#qv-product-img').src = data.image_url;
                        quickViewModal.querySelector('#qv-product-view-btn').href = `/shop/product/${productSlug}/`;
                        
                        // Set form fields for adding to cart
                        quickViewModal.querySelector('#qv-cart-form input[name="product_id"]').value = data.id;
                        
                        // Add variants if available
                        const colorsContainer = quickViewModal.querySelector('#qv-colors-container');
                        colorsContainer.innerHTML = '';
                        if (data.colors && data.colors.length > 0) {
                            quickViewModal.querySelector('#qv-colors-section').style.display = 'block';
                            data.colors.forEach((color, i) => {
                                colorsContainer.innerHTML += `
                                    <label class="color-dot-label me-2">
                                        <input type="radio" name="color" value="${color}" ${i === 0 ? 'checked' : ''}>
                                        <span class="color-dot" style="background-color: ${getColorHex(color)};"></span>
                                    </label>
                                `;
                            });
                        } else {
                            quickViewModal.querySelector('#qv-colors-section').style.display = 'none';
                        }
                        
                        const sizesContainer = quickViewModal.querySelector('#qv-sizes-container');
                        sizesContainer.innerHTML = '';
                        if (data.sizes && data.sizes.length > 0) {
                            quickViewModal.querySelector('#qv-sizes-section').style.display = 'block';
                            data.sizes.forEach((size, i) => {
                                sizesContainer.innerHTML += `
                                    <label class="size-label me-2">
                                        <input type="radio" name="size" value="${size}" ${i === 0 ? 'checked' : ''}>
                                        <span class="size-box">${size}</span>
                                    </label>
                                `;
                            });
                        } else {
                            quickViewModal.querySelector('#qv-sizes-section').style.display = 'none';
                        }
                    }
                });
        });
    }

    function getColorHex(colorName) {
        const colors = {
            'Soft Peach': '#FFEDE3',
            'Midnight Black': '#111111',
            'Ivory White': '#FFFFFF',
            'Camel Beige': '#D4B895',
            'Charcoal Grey': '#5A5A5A',
            'Deep Black': '#000000',
            'Vibrant Red': '#E63946',
            'Phantom White': '#F8F9FA',
            'Stealth Black': '#1A1A1A',
            'Chestnut Brown': '#704214',
            'Space Grey': '#8E8E93',
            'Silver White': '#E5E5EA',
            'Soft Pink': '#FFC0CB',
            'Clear Gold': '#FFD700',
            'Coral Pink': '#F08080',
            'Ghost White': '#F8F8FF'
        };
        return colors[colorName] || '#CCCCCC';
    }
});

// 10. Global Toast Notification Function
function showToast(message, type = 'success') {
    let toastContainer = document.querySelector('.toast-container');
    if (!toastContainer) {
        toastContainer = document.createElement('div');
        toastContainer.className = 'toast-container';
        document.body.appendChild(toastContainer);
    }

    const toast = document.createElement('div');
    toast.className = 'lux-toast';
    
    // Choose icon and border-color based on toast type
    let iconClass = 'fa-check-circle text-success';
    if (type === 'error') {
        iconClass = 'fa-exclamation-circle text-danger';
        toast.style.borderLeftColor = 'var(--bs-danger)';
    } else if (type === 'info') {
        iconClass = 'fa-info-circle text-info';
        toast.style.borderLeftColor = 'var(--bs-info)';
    }

    toast.innerHTML = `
        <i class="fas ${iconClass}"></i>
        <div style="font-size:0.8rem; font-weight:500;">${message}</div>
    `;

    toastContainer.appendChild(toast);
    
    // Animate Show
    setTimeout(() => {
        toast.classList.add('show');
    }, 50);

    // Animate Hide and remove
    setTimeout(() => {
        toast.classList.remove('show');
        setTimeout(() => {
            toast.remove();
        }, 300);
    }, 4000);
}
