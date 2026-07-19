import re
from django.db import transaction
from shop.models import Product, ProductImage
from shop.utils import UNSPLASH_ID_RE, BACKUP_UNSPLASH_IDS, is_image_url_valid

class DuplicateImageMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Scan, validate, and clean/heal database before rendering pages
        self.scan_validate_and_heal_database()
        response = self.get_response(request)
        return response

    def scan_validate_and_heal_database(self):
        seen_photo_ids = set()
        products_to_delete = []

        # Load all products and prefetch images for efficiency
        products = list(Product.objects.all().prefetch_related('images'))

        for product in products:
            # Determine the main category key to look up backup images
            subcat = product.category
            if subcat and subcat.parent:
                parent_slug = subcat.parent.slug
            elif subcat:
                parent_slug = subcat.slug
            else:
                parent_slug = "mens-fashion"

            category_key = parent_slug if parent_slug in BACKUP_UNSPLASH_IDS else "mens-fashion"

            product_images = list(product.images.all())
            # If a product has no images at all, it's invalid. Mark for deletion.
            if not product_images:
                products_to_delete.append(product)
                continue

            has_issue = False
            for img in product_images:
                # 1. Extract photo ID
                url = img.image_url
                match = UNSPLASH_ID_RE.search(url)
                photo_id = match.group(0) if match else url

                # 2. Check if image is duplicate or invalid
                is_duplicate = (photo_id in seen_photo_ids)
                is_valid = is_image_url_valid(url)

                if is_duplicate or not is_valid:
                    # Attempt to heal: find a fresh, unique, valid image for this category
                    healed = False
                    for backup_id in BACKUP_UNSPLASH_IDS[category_key]:
                        if backup_id not in seen_photo_ids:
                            test_url = f"https://images.unsplash.com/photo-{backup_id}?w=600&auto=format&fit=crop&q=80"
                            if is_image_url_valid(test_url):
                                # Save replacement to database immediately
                                with transaction.atomic():
                                    img.image_url = test_url
                                    img.save()
                                print(f"[DuplicateImageMiddleware] Healed product: {product.name} (SKU: {product.sku}) image from {url} to {test_url}")
                                photo_id = backup_id
                                seen_photo_ids.add(photo_id)
                                healed = True
                                break
                    
                    if not healed:
                        has_issue = True
                        break
                else:
                    seen_photo_ids.add(photo_id)

            if has_issue:
                products_to_delete.append(product)

        # Remove un-healed products to prevent showing blank or broken cards
        if products_to_delete:
            with transaction.atomic():
                for prod in products_to_delete:
                    print(f"[DuplicateImageMiddleware] Deleting un-healable product: {prod.name} (SKU: {prod.sku})")
                    prod.delete()
