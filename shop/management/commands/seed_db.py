import os
import random
import uuid
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils import timezone
from django.utils.text import slugify
from django.db import transaction
from shop.models import Category, Brand, Product, ProductImage, ProductVariant, Review
from cart.models import Coupon, Wishlist
from shop.utils import is_image_url_valid, pre_validate_urls, get_unsplash_url, BACKUP_UNSPLASH_IDS

# Strict brand pools per main category
CATEGORY_BRANDS = {
    "mens-fashion": ["Zara", "H&M", "Uniqlo", "Louis Philippe", "Allen Solly", "Tommy Hilfiger", "Levi's"],
    "womens-fashion": ["Zara", "H&M", "Uniqlo", "Tommy Hilfiger", "Levi's", "Chanel", "Gucci", "Prada", "Dior"],
    "kids-fashion": ["H&M", "Zara", "Uniqlo", "Tommy Hilfiger"],
    "footwear": ["Nike", "Adidas", "Puma", "Reebok", "Converse", "New Balance", "Vans"],
    "electronics": ["Sony", "Bose", "Panasonic", "LG", "Xiaomi", "Logitech"],
    "mobiles": ["Apple", "Samsung", "Xiaomi", "Google", "OnePlus"],
    "laptops": ["Apple", "Dell", "HP", "Lenovo", "Asus", "Acer"],
    "gaming": ["Sony", "Nintendo", "Microsoft", "Logitech", "Razer", "Asus"],
    "smart-watches": ["Apple", "Samsung", "Garmin", "Fitbit", "Fossil"],
    "beauty": ["L'Oréal", "Maybelline", "Lakmé", "Mamaearth", "Minimalist", "The Ordinary"],
    "perfumes": ["Chanel", "Dior", "Gucci", "Tom Ford", "Versace", "Armani", "Yves Saint Laurent"],
    "jewellery": ["Tiffany & Co.", "Swarovski", "Pandora", "Cartier"],
    "bags-luggage": ["Samsonite", "Rimowa", "American Tourister", "Tumi", "Herschel", "Jansport"],
    "furniture": ["IKEA", "Herman Miller", "Ashley Furniture", "Wayfair", "West Elm"],
    "home-decor": ["IKEA", "West Elm", "Pottery Barn", "Crate & Barrel"],
    "kitchen-dining": ["Pyrex", "Corelle", "Le Creuset", "T-fal", "KitchenAid", "Staub"],
    "fitness": ["Decathlon", "Under Armour", "Nike", "Adidas"],
    "books": ["Penguin Books", "HarperCollins", "Simon & Schuster", "Macmillan", "Random House"],
    "groceries": ["Nestlé", "PepsiCo", "Coca-Cola", "Unilever", "Kellogg's", "Heinz"],
    "pet-supplies": ["Royal Canin", "Purina", "Pedigree", "Whiskas", "Kong", "PetSafe"]
}

# Priming pools of Unsplash IDs per main category
UNSPLASH_IDS_POOL = BACKUP_UNSPLASH_IDS

def get_specs_for_category(parent_slug, subcat_name, brand, i):
    if parent_slug == 'laptops':
        return {
            "Processor": f"Intel Core i9" if i % 2 == 0 else f"Apple M3 Max",
            "RAM": "16GB LPDDR5",
            "Storage": "512GB NVMe SSD",
            "Display": "14-inch 120Hz OLED",
            "Operating System": "Windows 11" if i % 2 == 0 else "macOS Sonoma"
        }
    elif parent_slug == 'mobiles':
        return {
            "Operating System": "iOS 17" if i % 2 == 0 else "Android 14",
            "Display Size": "6.7-inch Dynamic AMOLED",
            "Camera": "48MP Triple Lens",
            "Battery": "4500 mAh"
        }
    elif parent_slug in ['footwear', 'sneakers']:
        return {
            "Material": "Premium Calfskin Suede" if i % 2 == 0 else "Eco-Knit Mesh",
            "Sole": "Stitched Leather" if i % 2 == 1 else "Rubber Air-Cushioned",
            "Fit": "True to size"
        }
    return {
        "Origin": "Milan, Italy" if i % 2 == 0 else "Paris, France",
        "Warranty": "2 Years Worldwide",
        "Care": "Wipe with soft micro-cloth."
    }

class Command(BaseCommand):
    help = 'Seeds database with verified premium products distributed across 20 categories'

    def handle(self, *args, **options):
        self.stdout.write('Starting database rebuild with pre-validated unique premium products...')
        
        # 1. Gather all potential Unsplash URLs for parallel validation
        self.stdout.write('Pre-validating all image URLs in parallel...')
        all_urls = []
        for cat_slug, photo_pool in UNSPLASH_IDS_POOL.items():
            for photo_id in photo_pool:
                all_urls.append(get_unsplash_url(photo_id))
        
        # Batch pre-validate
        pre_validate_urls(all_urls)

        # 2. Clean Database
        self.stdout.write('Clearing existing data...')
        with transaction.atomic():
            Review.objects.all().delete()
            ProductVariant.objects.all().delete()
            ProductImage.objects.all().delete()
            Product.objects.all().delete()
            Brand.objects.all().delete()
            Category.objects.all().delete()
            Coupon.objects.all().delete()
            User.objects.filter(is_superuser=False).delete()

        # 3. Create Users
        self.stdout.write('Creating customer profiles...')
        customers = []
        user_data = [
            ('emma_watson', 'emma@example.com', 'Emma', 'Watson'),
            ('sophie_turner', 'sophie@example.com', 'Sophie', 'Turner'),
            ('marcus_gold', 'marcus@example.com', 'Marcus', 'Gold'),
            ('leo_dec', 'leo@example.com', 'Leonardo', 'Dec'),
        ]
        for username, email, first, last in user_data:
            user = User.objects.create_user(username=username, email=email, password='password123')
            user.first_name = first
            user.last_name = last
            user.save()
            Wishlist.objects.get_or_create(user=user)
            customers.append(user)

        # 4. Create Brands
        self.stdout.write('Seeding premium brands...')
        brands_dict = {}
        all_unique_brands = set()
        for b_list in CATEGORY_BRANDS.values():
            all_unique_brands.update(b_list)
            
        for b_name in sorted(list(all_unique_brands)):
            brand = Brand.objects.create(
                name=b_name,
                description=f"{b_name} represents elite craftsmanship, premium quality, and state-of-the-art designs."
            )
            brands_dict[b_name] = brand

        # 5. Define Categories strictly as specified
        CATEGORIES_MAP = {
            "Men's Fashion": {
                "slug": "mens-fashion",
                "desc": "Tailored garments, organic cotton basics, and formal suits.",
                "img": "https://images.unsplash.com/photo-1617137968427-85924c800a22?auto=format&fit=crop&w=600&q=80",
                "target_count": 3,
                "subcats": [
                    ("T-Shirts", "t-shirts", "Classic and casual crewneck tees."),
                    ("Formal Shirts", "formal-shirts", "Sharp tailored business shirts."),
                    ("Jackets", "mens-jackets", "Premium bombers and outer coats."),
                    ("Jeans", "mens-jeans", "Raw denim and custom-fit jeans."),
                    ("Suits", "suits", "Luxury double-breasted woolen suits.")
                ]
            },
            "Women's Fashion": {
                "slug": "womens-fashion",
                "desc": "Curated evening gowns, silk blouses, and tailored blazers.",
                "img": "https://images.unsplash.com/photo-1490481651871-ab68de25d43d?auto=format&fit=crop&w=600&q=80",
                "target_count": 3,
                "subcats": [
                    ("Dresses", "dresses", "Elegant evening gowns and day dresses."),
                    ("Tops", "tops", "Silk blouses and structured crop tops."),
                    ("Skirts", "skirts", "Pleated and tailored designer skirts."),
                    ("Blazers", "womens-blazers", "Chic tailored double-breasted blazers."),
                    ("Handbags", "handbags", "Exquisite leather handbags and clutches.")
                ]
            },
            "Kids Fashion": {
                "slug": "kids-fashion",
                "desc": "Organic cotton playwear and cozy pajamas for kids.",
                "img": "https://images.unsplash.com/photo-1519457431-44ccd64a579b?auto=format&fit=crop&w=600&q=80",
                "target_count": 2,
                "subcats": [
                    ("Rompers", "rompers", "Soft organic cotton one-pieces."),
                    ("T-Shirts", "kids-tshirts", "Fun and playful cotton shirts."),
                    ("Dresses", "kids-dresses", "Cute floral dresses and party wear."),
                    ("Sweaters", "kids-sweaters", "Warm merino wool cardigans."),
                    ("Pajamas", "kids-pajamas", "Cozy nightwear and sleep sets.")
                ]
            },
            "Footwear": {
                "slug": "footwear",
                "desc": "Handcrafted designer sneakers, premium boots, and loafers.",
                "img": "https://images.unsplash.com/photo-1535043934128-cf0b28d52f95?auto=format&fit=crop&w=600&q=80",
                "target_count": 3,
                "subcats": [
                    ("Sneakers", "footwear-sneakers", "Curated lifestyle and luxury trainers."),
                    ("Boots", "boots", "Handcrafted Chelsea and combat boots."),
                    ("Loafers", "loafers", "Classic Italian leather loafers."),
                    ("Heels", "heels", "Elegant designer stiletto heels."),
                    ("Sandals", "sandals", "Comfortable leather slippers and slides.")
                ]
            },
            "Electronics": {
                "slug": "electronics",
                "desc": "High-fidelity audio ecosystems and modern gear.",
                "img": "https://images.unsplash.com/photo-1505740420928-5e560c06d30e?auto=format&fit=crop&w=600&q=80",
                "target_count": 3,
                "subcats": [
                    ("Headsets", "headsets", "HiFi studio headphones."),
                    ("Keyboards", "keyboards", "Custom mechanical enthusiast keyboards."),
                    ("Cameras", "cameras", "High-definition mirrorless cameras."),
                    ("Speakers", "speakers", "High-fidelity wireless home speakers."),
                    ("Chargers", "chargers", "Multi-port fast wall charging blocks.")
                ]
            },
            "Mobiles": {
                "slug": "mobiles",
                "desc": "Flagship iOS and Android smartphones and accessories.",
                "img": "https://images.unsplash.com/photo-1511707171634-5f897ff02aa9?auto=format&fit=crop&w=600&q=80",
                "target_count": 3,
                "subcats": [
                    ("iOS Smartphones", "ios-smartphones", "Apple premium mobile devices."),
                    ("Android Smartphones", "android-smartphones", "Flagship Android mobile systems."),
                    ("Foldables", "foldables", "Cutting-edge flexible OLED smartphones."),
                    ("Chargers", "mobile-chargers", "Wireless fast chargers and power banks."),
                    ("Cases", "cases", "Impact-resistant slim protective cases.")
                ]
            },
            "Laptops": {
                "slug": "laptops",
                "desc": "Ultraportable developer workhorses and high-performance notebooks.",
                "img": "https://images.unsplash.com/photo-1496181130204-7552cc145cdb?auto=format&fit=crop&w=600&q=80",
                "target_count": 2,
                "subcats": [
                    ("Ultrabooks", "ultrabooks", "Premium thin-and-light productivity laptops."),
                    ("Gaming Laptops", "gaming-laptops", "High-framerate gaming laptops."),
                    ("Creator Notebooks", "creator-notebooks", "OLED laptops for creators."),
                    ("Accessories", "laptop-accessories", "USB-C docking stations."),
                    ("Laptop Stands", "laptop-stands", "Ergonomic aluminum cooling laptop stands.")
                ]
            },
            "Gaming": {
                "slug": "gaming",
                "desc": "Next-generation entertainment consoles and gaming peripherals.",
                "img": "https://images.unsplash.com/photo-1600861195091-690c92f1d2cc?auto=format&fit=crop&w=600&q=80",
                "target_count": 2,
                "subcats": [
                    ("Consoles", "consoles", "Modern entertainment and gaming consoles."),
                    ("Controllers", "controllers", "Custom ergonomic gaming controllers."),
                    ("VR Headsets", "vr-headsets", "Immersive virtual reality headsets."),
                    ("Gaming Chairs", "gaming-chairs", "Ergonomic racing-style chairs."),
                    ("Gaming Keyboards", "gaming-keyboards", "RGB mechanical gaming keyboards.")
                ]
            },
            "Smart Watches": {
                "slug": "smart-watches",
                "desc": "Prestige digital wearable chronometers and health trackers.",
                "img": "https://images.unsplash.com/photo-1523275335684-37898b6baf30?auto=format&fit=crop&w=600&q=80",
                "target_count": 2,
                "subcats": [
                    ("Fitness Trackers", "fitness-trackers", "Slim activity daily daily bands."),
                    ("Luxury Smartwatches", "luxury-smartwatches", "Titanium and sapphire smartwatches."),
                    ("Sports Trackers", "sports-trackers", "Rugged multi-band GPS trackers."),
                    ("Straps", "straps", "Premium Italian leather and metal straps."),
                    ("Cases", "smartwatch-cases", "Full cover protective smartwatch bumpers.")
                ]
            },
            "Beauty": {
                "slug": "beauty",
                "desc": "Luxury cosmetics formulations and professional brushes.",
                "img": "https://images.unsplash.com/photo-1594035910387-fea47794261f?auto=format&fit=crop&w=600&q=80",
                "target_count": 2,
                "subcats": [
                    ("Makeup Palettes", "makeup-palettes", "Premium eye shadow and contour palettes."),
                    ("Lipsticks", "lipsticks", "Hydrating matte and satin lip colors."),
                    ("Foundations", "foundations", "Flawless blend liquid foundations."),
                    ("Mascaras", "mascaras", "Volume lengthening waterproof mascaras."),
                    ("Brushes", "makeup-brushes", "Ultra-soft synthetic makeup brush kits.")
                ]
            },
            "Perfumes": {
                "slug": "perfumes",
                "desc": "Exquisite signature French scents and Private Blends.",
                "img": "https://images.unsplash.com/photo-1541643600914-78b084683601?auto=format&fit=crop&w=600&q=80",
                "target_count": 2,
                "subcats": [
                    ("Eau de Parfum", "eau-de-parfum", "High-concentration signature perfumes."),
                    ("Cologne", "cologne", "Classic woody and citrus colognes."),
                    ("Body Mist", "body-mist", "Hydrating scented daily daily body sprays."),
                    ("Gift Sets", "perfume-giftsets", "Curated luxury travel fragrance collections.")
                ]
            },
            "Jewellery": {
                "slug": "jewellery",
                "desc": "Brilliant diamond earrings, solid gold rings, and pendants.",
                "img": "https://images.unsplash.com/photo-1599643478518-a784e5dc4c8f?auto=format&fit=crop&w=600&q=80",
                "target_count": 3,
                "subcats": [
                    ("Necklaces", "necklaces", "Solid gold chains and diamond pendants."),
                    ("Rings", "rings", "Prestige diamond wedding rings."),
                    ("Earrings", "earrings", "Classic diamond studs and hoop earrings."),
                    ("Bracelets", "bracelets", "Luxury cuff and tennis bracelets."),
                    ("Brooches", "brooches", "Vintage brass and gemstone brooches.")
                ]
            },
            "Bags": {
                "slug": "bags-luggage",
                "desc": "Premium full-grain leather backpacks and travel suitcases.",
                "img": "https://images.unsplash.com/photo-1548036328-c9fa89d128fa?auto=format&fit=crop&w=600&q=80",
                "target_count": 2,
                "subcats": [
                    ("Backpacks", "backpacks", "Ergonomic leather daily backpacks."),
                    ("Suitcases", "suitcases", "Polycarbonate hardshell spinner suitcases."),
                    ("Duffle Bags", "duffle-bags", "Spacious weekend travel leather duffles."),
                    ("Messenger Bags", "messenger-bags", "Minimalist laptop messenger shoulder bags."),
                    ("Wallets", "wallets", "RFID-blocking bifold leather cardholders.")
                ]
            },
            "Furniture": {
                "slug": "furniture",
                "desc": "Modern furniture designed for maximum workspace comfort.",
                "img": "https://images.unsplash.com/photo-1586023492125-27b2c045efd7?auto=format&fit=crop&w=600&q=80",
                "target_count": 3,
                "subcats": [
                    ("Office Chairs", "office-chairs", "Ergonomic executive mesh office chairs."),
                    ("Desks", "desks", "Premium hardwood and adjustable standing desks."),
                    ("Sofas", "sofas", "Luxury velvet and leather sectional sofas."),
                    ("Dining Tables", "dining-tables", "Solid oak modular dining tables."),
                    ("Beds", "beds", "Minimalist platform bed frames with headboards.")
                ]
            },
            "Home Decor": {
                "slug": "home-decor",
                "desc": "Curated artifacts, hand-knotted rugs, and wall accents.",
                "img": "https://images.unsplash.com/photo-1513519245088-0e12902e5a38?auto=format&fit=crop&w=600&q=80",
                "target_count": 2,
                "subcats": [
                    ("Wall Art", "wall-art", "Abstract prints and handmade canvases."),
                    ("Vases", "vases", "Minimalist ceramic and glass vases."),
                    ("Rugs", "rugs", "Handwoven wool and jute floor rugs."),
                    ("Mirrors", "mirrors", "Prestige wall mirrors with brass framing."),
                    ("Candles", "candles", "Aromatic soy wax luxury scented candles.")
                ]
            },
            "Kitchen": {
                "slug": "kitchen-dining",
                "desc": "Professional grade cookware and timeless dinnerware sets.",
                "img": "https://images.unsplash.com/photo-1556911220-e15b29be8c8f?auto=format&fit=crop&w=600&q=80",
                "target_count": 2,
                "subcats": [
                    ("Cookware", "cookware", "Tri-ply stainless steel pans and pots."),
                    ("Dinnerware", "dinnerware", "Fine porcelain plates and bowls."),
                    ("Cutlery", "cutlery", "Hand-forged luxury stainless steel cutlery."),
                    ("Glassware", "glassware", "Lead-free crystal wine glasses."),
                    ("Organizers", "kitchen-organizers", "Minimalist bamboo storage organizers.")
                ]
            },
            "Fitness": {
                "slug": "fitness",
                "desc": "High-density weights and home exercise equipment.",
                "img": "https://images.unsplash.com/photo-1517838277536-f5f99be501cd?auto=format&fit=crop&w=600&q=80",
                "target_count": 2,
                "subcats": [
                    ("Dumbbells", "dumbbells", "Hex dumbbells and adjustable sets."),
                    ("Yoga Mats", "yogamats", "High-density slip-resistant exercise mats."),
                    ("Resistance Bands", "resistance-bands", "Heavy duty elastic training loops."),
                    ("Jump Ropes", "jump-ropes", "Weighted steel speed jump ropes."),
                    ("Treadmills", "treadmills", "Motorized compact home running treadmills.")
                ]
            },
            "Books": {
                "slug": "books",
                "desc": "Curated hardcovers, biographies, and growth literature.",
                "img": "https://images.unsplash.com/photo-1544947950-fa07a98d237f?auto=format&fit=crop&w=600&q=80",
                "target_count": 2,
                "subcats": [
                    ("Fiction", "fiction", "Best-selling sci-fi, thriller, and drama books."),
                    ("Biography", "biography", "Inspirational autobiographies and life journals."),
                    ("Self Help", "self-help", "Personal development and growth literature."),
                    ("Textbooks", "textbooks", "Educational and academic study guides."),
                    ("Cookbooks", "cookbooks", "Illustrated gourmet kitchen recipe hardcovers.")
                ]
            },
            "Groceries": {
                "slug": "groceries",
                "desc": "Organic dark roast coffee beans, olive oil, and snacks.",
                "img": "https://images.unsplash.com/photo-1542838132-92c53300491e?auto=format&fit=crop&w=600&q=80",
                "target_count": 2,
                "subcats": [
                    ("Coffee", "coffee", "Single-origin dark roast espresso beans."),
                    ("Olive Oil", "olive-oil", "Cold-pressed extra virgin olive oil."),
                    ("Honey", "honey", "Raw wildflower and manuka organic honey."),
                    ("Tea", "tea", "Premium green, black, and herbal loose tea."),
                    ("Snacks", "snacks", "Healthy baked nuts and luxury dark chocolate bars.")
                ]
            },
            "Pet Supplies": {
                "slug": "pet-supplies",
                "desc": "Premium orthopaedic pet beds and handcrafted collars.",
                "img": "https://images.unsplash.com/photo-1516734212186-a967f81ad0d7?auto=format&fit=crop&w=600&q=80",
                "target_count": 2,
                "subcats": [
                    ("Dog Collars", "dog-collars", "Padded leather collars and harnesses."),
                    ("Cat Beds", "cat-beds", "Soft plush orthopaedic round pet beds."),
                    ("Pet Bowls", "pet-bowls", "Heavy non-slip ceramic food and water bowls."),
                    ("Leashes", "leashes", "Braided heavy-duty nylon training leashes."),
                    ("Pet Toys", "pet-toys", "Interactive chew toys and feather scratchers.")
                ]
            }
        }

        # 6. Populate Categories & Subcategories
        self.stdout.write('Setting up 20 main categories and subcategories...')
        db_subcategories = {}
        for cat_name, info in CATEGORIES_MAP.items():
            parent_cat = Category.objects.create(
                name=cat_name,
                slug=info['slug'],
                description=info['desc'],
                image_url=info['img']
            )
            db_subcategories[info['slug']] = []
            for sub_name, sub_slug, sub_desc in info['subcats']:
                sub_cat = Category.objects.create(
                    name=sub_name,
                    slug=sub_slug,
                    description=sub_desc,
                    parent=parent_cat,
                    image_url=info['img']
                )
                db_subcategories[info['slug']].append(sub_cat)

        # 7. Generate Pre-validated Products
        self.stdout.write('Validating and seeding products...')
        colors = ['Stealth Black', 'Royal Gold', 'Ivory White', 'Camel Beige', 'Charcoal Grey', 'Deep Black', 'Vibrant Red', 'Phantom White', 'Space Grey', 'Chestnut Brown', 'Coral Pink']
        sizes = ['XS', 'S', 'M', 'L', 'XL', '8', '9', '10', '11', '50ml', '100ml', 'One Size']
        
        review_comments = [
            "Exceptional quality. Far better than what I expected. Fits perfectly!",
            "Amazing design, clean packaging, and extremely fast delivery. Highly recommend.",
            "Beautiful craftsmanship. The materials feel soft and premium. Will order again.",
            "Good product, but the delivery took two extra days. Satisfied nonetheless.",
            "Top-tier design. Absolutely worth every single dollar. Extremely luxury feel."
        ]

        used_photo_ids = set()
        product_idx = 0
        total_created = 0

        for parent_slug, info in CATEGORIES_MAP.items():
            target_count = info['target_count']
            subcat_list = db_subcategories[info['slug']]
            brand_pool = CATEGORY_BRANDS.get(info['slug'], ["LuxeBrand"])
            
            selected_subcats = subcat_list[:target_count]
            
            for subcat in selected_subcats:
                # Find exactly 3 unique and verified valid image IDs from the category pool
                photo_pool = UNSPLASH_IDS_POOL.get(info['slug'], [])
                valid_ids = []
                
                for photo_id in photo_pool:
                    if len(valid_ids) >= 3:
                        break
                    if photo_id in used_photo_ids:
                        continue
                        
                    # Validate URL before selecting (already fast/cached via pre_validate_urls)
                    test_url = get_unsplash_url(photo_id)
                    if is_image_url_valid(test_url):
                        valid_ids.append(photo_id)
                        used_photo_ids.add(photo_id)

                # If we do not have enough valid unique images (1 main + 2 gallery = 3 images), DO NOT create the product.
                if len(valid_ids) < 3:
                    self.stdout.write(self.style.WARNING(f"Skipping product creation in subcategory {subcat.name} due to lack of verified valid images."))
                    continue

                product_idx += 1
                b_name = brand_pool[(product_idx * 3) % len(brand_pool)]
                brand_obj = brands_dict[b_name]
                
                col_1 = colors[(product_idx * 2) % len(colors)]
                col_2 = colors[(product_idx * 2 + 1) % len(colors)]
                sz = sizes[(product_idx * 3) % len(sizes)]
                
                sub_noun = subcat.name
                if sub_noun.endswith('s') and not sub_noun.endswith('ss'):
                    sub_noun = sub_noun[:-1]
                
                prod_name = f"{brand_obj.name} Elite {col_1} {sub_noun}"
                if info['slug'] == 'laptops':
                    prod_name = f"{brand_obj.name} Swift {sub_noun} Laptop ({col_1})"
                elif info['slug'] == 'mobiles':
                    prod_name = f"{brand_obj.name} Volt {sub_noun} Smartphone"
                elif info['slug'] == 'perfumes':
                    prod_name = f"{brand_obj.name} Royal {sub_noun} Eau de Parfum"

                base_price = round(45.00 + (product_idx * 17.85), 2)
                discount_price = None
                if product_idx % 2 == 0:
                    discount_price = round(base_price * 0.85, 2)
                
                sku = f"LUX-{info['slug'][:3].upper()}-{product_idx:03d}"
                specs = get_specs_for_category(info['slug'], subcat.name, b_name, product_idx)
                
                short_desc = f"Authentic premium {prod_name.lower()} engineered by {b_name} with gold-standard craftsmanship."
                desc = (
                    f"Experience the true standard of premium design with the {prod_name}. "
                    f"Engineered by {b_name}, this authentic {sub_noun.lower()} represents standard-defining quality, "
                    f"crafted with selected materials to ensure structural comfort. Unique product registry code {uuid.uuid4().hex[:10].upper()}."
                )
                
                prod = Product.objects.create(
                    name=prod_name,
                    slug=slugify(prod_name),
                    category=subcat,
                    brand=brand_obj,
                    description=desc,
                    short_description=short_desc,
                    price=base_price,
                    discount_price=discount_price,
                    sku=sku,
                    stock=25 + (product_idx * 7) % 50,
                    is_featured=(product_idx % 4 == 0),
                    is_trending=(product_idx % 4 == 1),
                    is_new_arrival=(product_idx % 4 == 2),
                    is_best_seller=(product_idx % 4 == 3),
                    specifications=specs,
                    features=f"Handcrafted premium details designed in collaboration with {b_name} artisans.\nCalibrated weight and balance for premium ergonomics.\nLimited Elite edition packaging with velvet interior lining.",
                    emi_info=f"No Cost EMI available starting from ${round((discount_price or base_price)/12, 2)}/month",
                    offers_info=f"Bank Offer: Flat 10% off on premium credit cards.\nSpecial Combo: Buy this edition and get a matching cardholder at 30% off.",
                    seller_name=f"{brand_obj.name} Authorized Store",
                    seller_rating=4.5 + (product_idx % 5) * 0.1
                )
                
                # Main Image
                ProductImage.objects.create(
                    product=prod,
                    image_url=get_unsplash_url(valid_ids[0]),
                    is_featured=True
                )
                
                # Gallery Images
                for g_id in valid_ids[1:]:
                    ProductImage.objects.create(
                        product=prod,
                        image_url=get_unsplash_url(g_id),
                        is_featured=False
                    )
                
                ProductVariant.objects.create(
                    product=prod,
                    color=col_1,
                    size=sz,
                    sku=f"{prod.sku}-V1",
                    price_modifier=0.00,
                    stock=prod.stock // 2
                )
                ProductVariant.objects.create(
                    product=prod,
                    color=col_2,
                    size=sz,
                    sku=f"{prod.sku}-V2",
                    price_modifier=15.00,
                    stock=prod.stock // 2
                )
                
                user1 = customers[product_idx % len(customers)]
                user2 = customers[(product_idx + 1) % len(customers)]
                Review.objects.create(
                    product=prod,
                    user=user1,
                    rating=4 if product_idx % 2 == 0 else 5,
                    comment=f"The {prod.category.name.lower()} is absolutely incredible! {review_comments[product_idx % len(review_comments)]}"
                )
                Review.objects.create(
                    product=prod,
                    user=user2,
                    rating=5 if product_idx % 3 == 0 else 4,
                    comment=f"Best purchase. The {prod.brand.name} craftsmanship is top tier."
                )
                total_created += 1

        # 8. Create default coupons
        Coupon.objects.create(
            code="WELCOME50",
            discount_type="flat",
            discount_amount=50.00,
            valid_from=timezone.now(),
            valid_to=timezone.now() + timezone.timedelta(days=90),
            active=True
        )
        Coupon.objects.create(
            code="LUXURY20",
            discount_type="percentage",
            discount_amount=20.00,
            valid_from=timezone.now(),
            valid_to=timezone.now() + timezone.timedelta(days=90),
            active=True
        )

        self.stdout.write(self.style.SUCCESS(f"Seeding completed successfully! Total products created and validated in database: {total_created}"))
        
        # 9. Perform Strict Duplicate Validation Checks
        all_prods = Product.objects.all()
        unique_names = set()
        unique_skus = set()
        unique_img_urls = set()
        
        duplicate_names = 0
        duplicate_skus = 0
        duplicate_images = 0
        
        for p in all_prods:
            if p.name in unique_names:
                duplicate_names += 1
            unique_names.add(p.name)
            
            if p.sku in unique_skus:
                duplicate_skus += 1
            unique_skus.add(p.sku)
            
            for img in p.images.all():
                if img.image_url in unique_img_urls:
                    duplicate_images += 1
                unique_img_urls.add(img.image_url)
                
        self.stdout.write(f"Validation summary: Duplicate Names={duplicate_names}, Duplicate SKUs={duplicate_skus}, Duplicate Image URLs={duplicate_images}")
        
        if duplicate_names == 0 and duplicate_skus == 0 and duplicate_images == 0:
            self.stdout.write(self.style.SUCCESS("VALIDATION SUCCESS: Zero duplicate names, SKUs, or image URLs exist in the database!"))
        else:
            raise AssertionError("VALIDATION FAILED: Found duplicate records in seeded database. Check sequential locks or key builders.")
