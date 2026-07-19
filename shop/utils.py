import urllib.request
import urllib.error
import re
import ssl
from django.core.cache import cache
from concurrent.futures import ThreadPoolExecutor

# Regular expression to extract the base Unsplash photo ID from its URL.
# Matches "photo-1542291026-7eec264c27ff" from "https://images.unsplash.com/photo-1542291026-7eec264c27ff?w=600..."
UNSPLASH_ID_RE = re.compile(r'photo-[a-zA-Z0-9\-]+')

# Create an unverified SSL context to prevent CERTIFICATE_VERIFY_FAILED errors on local systems
SSL_CONTEXT = ssl._create_unverified_context()

def get_unsplash_url(photo_id):
    """
    Constructs a clean Unsplash image URL from a photo ID.
    Prevents duplicate 'photo-' prefixes if the ID already includes it.
    """
    clean_id = photo_id.replace("photo-", "")
    return f"https://images.unsplash.com/photo-{clean_id}?w=600&auto=format&fit=crop&q=80"

# A rich category-specific pool of valid alternative Unsplash IDs
# Used for runtime automatic replacement of broken images
BACKUP_UNSPLASH_IDS = {
    "mens-fashion": [
        "photo-1617137968427-85924c800a22", "photo-1507679799987-c73779587ccf", "photo-1488161628813-04466f872be2",
        "photo-1534030347209-467a5b0ad3e6", "photo-1550246140-5119ae4790b8", "photo-1516257984-b1b4d707412e",
        "photo-1560243563-062bff001d68", "photo-1505022610485-0249ba5b3675", "photo-1492562080023-ab3db95bfbce",
        "photo-1490367532201-b9bc1dc483f6", "photo-1519085360753-af0119f7cbe7"
    ],
    "womens-fashion": [
        "photo-1490481651871-ab68de25d43d", "photo-1485462537746-965f33f7f6a7", "photo-1539109136881-3be0616acf4b",
        "photo-1509631179647-0177331693ae", "photo-1494790108377-be9c29b29330", "photo-1496747611176-843222e1e57c",
        "photo-1515886657613-9f3515b0c78f", "photo-1529139574466-a303027c1d8b", "photo-1509319117193-57bab727e09d",
        "photo-1581044777550-4cfa60707c03", "photo-1534126511673-b6899657816a"
    ],
    "kids-fashion": [
        "photo-1519457431-44ccd64a579b", "photo-1503919545889-aef636e10ad4", "photo-1519689680058-324335c77eba",
        "photo-1502086223501-7ea6ecd79368", "photo-1513553404607-988bf2703777", "photo-1519238263530-99bdd11df2ea",
        "photo-1555137805-3670f9779370", "photo-1560942485-b2a11cc13456"
    ],
    "footwear": [
        "photo-1542291026-7eec264c27ff", "photo-1491553895911-0055eca6402d", "photo-1560343090-f0409e92791a",
        "photo-1525966222134-fcfa99b8ae77", "photo-1535043934128-cf0b28d52f95", "photo-1549298916-b41d501d3772",
        "photo-1595950653106-6c9ebd614d3a", "photo-1606107557195-0e29a4b5b4aa", "photo-1608231387042-66d1773070a5",
        "photo-1539185441755-769473a23570", "photo-1512374382149-233c42b6a83b"
    ],
    "electronics": [
        "photo-1505740420928-5e560c06d30e", "photo-1527443224154-c4a3942d3acf", "photo-1516035069371-29a1b244cc32",
        "photo-1593642632823-8f785ba67e45", "photo-1601524909162-be87252be298", "photo-1546435770-a3e426bf472b",
        "photo-1583394838336-acd977736f90", "photo-1618384887929-16ec33fab9ef", "photo-1612444530582-fc66183b16f7",
        "photo-1509198397868-475647b2a1e5", "photo-1525547719571-a2d4ac8945e2"
    ],
    "mobiles": [
        "photo-1511707171634-5f897ff02aa9", "photo-1598327105666-5b89351aff97", "photo-1580910051074-3eb694886505",
        "photo-1565849906661-4916c230c559", "photo-1523206489230-c012c64b2b48", "photo-1512941937669-90a1b58e7e9c",
        "photo-1546054454-aa26e2b734c7", "photo-1551645121-d1034da75057", "photo-1573148195900-7845dcb9b127",
        "photo-1567581935884-3349727552db", "photo-1585060544812-6b45742d762f"
    ],
    "laptops": [
        "photo-1496181130204-7552cc145cdb", "photo-1531297484001-80022131f5a1", "photo-1603302576837-37561b2e2302",
        "photo-1588872657578-7efd1f1555ed", "photo-1498050108023-c5249f4df085", "photo-1611186871348-b1ce696e52c9",
        "photo-1541807084-5c52b6b3adef", "photo-1618424181497-157f25b6ddd5"
    ],
    "gaming": [
        "photo-1600861195091-690c92f1d2cc", "photo-1538481199705-c710c4e965fc", "photo-1509198397868-475647b2a1e5",
        "photo-1552820728-8b83bb6b773f", "photo-1580234810907-b40315b76418", "photo-1592578629295-73a151d69c96",
        "photo-1607604276583-eef5d076aa5f", "photo-1542751371-adc38448a05e"
    ],
    "smart-watches": [
        "photo-1523275335684-37898b6baf30", "photo-1508685096489-7aacd43bd3b1", "photo-1579586337278-3befd40fd17a",
        "photo-1517502884422-41eaaced0168", "photo-1434494878577-86c23bcb06b9", "photo-1544265466-527563045f4a",
        "photo-1509198397868-475647b2a1e5", "photo-1575311373937-040b8e1fd5b6"
    ],
    "beauty": [
        "photo-1594035910387-fea47794261f", "photo-1522335789203-aabd1fc54bc9", "photo-1596462502278-27bfdc403348",
        "photo-1608248597481-496100c8c836", "photo-1612817288484-6f916006741a", "photo-1512496015851-a90fb38ba796",
        "photo-1598440947619-2c35fc9aa908", "photo-1571781926291-c477ebfd024b"
    ],
    "perfumes": [
        "photo-1541643600914-78b084683601", "photo-1592945403244-b3fbafd7f539", "photo-1547887537-6158d64c35b3",
        "photo-1616949755610-8c9bbc08f138", "photo-1588405748373-122b2321bc31", "photo-1615397349754-cfa2066a298e",
        "photo-1594035910387-fea47794261f", "photo-1592945403244-b3fbafd7f539"
    ],
    "jewellery": [
        "photo-1599643478518-a784e5dc4c8f", "photo-1535632066927-ab7c9ab60908", "photo-1515562141207-7a88fb7ce338",
        "photo-1605100804763-247f67b3557e", "photo-1603561591411-07134e71a2a9", "photo-1617038260897-41a1f14a8ca0",
        "photo-1611591437281-460bfbe1220a", "photo-1573408301185-9146fe634ad0", "photo-1598560917505-59a3ad559071",
        "photo-1599643478518-a784e5dc4c8f", "photo-1611085583191-a3b1a1a27dbf"
    ],
    "bags-luggage": [
        "photo-1548036328-c9fa89d128fa", "photo-1584917865442-de89df76afd3", "photo-1622560480605-d83c853bc5c3",
        "photo-1553062407-98eeb64c6a62", "photo-1605733513597-a8f8341084e6", "photo-1607604276583-eef5d076aa5f",
        "photo-1553062407-98eeb64c6a62", "photo-1544816155-12df9643f363"
    ],
    "furniture": [
        "photo-1586023492125-27b2c045efd7", "photo-1524758631624-e2822e304c36", "photo-1555041469-a586c61ea9bc",
        "photo-1503602642458-232111445657", "photo-1581539250439-c96689b516dd", "photo-1592078615290-033ee584e267",
        "photo-1540518614846-7eded433c457", "photo-1567538096630-e0c55bd6374c", "photo-1505691938895-1758d7feb511"
    ],
    "home-decor": [
        "photo-1513519245088-0e12902e5a38", "photo-1507598641400-c58257068ef2", "photo-1517816743773-6e0fd518b4a6",
        "photo-1583847268964-b28dc8f51f92", "photo-1534349762230-e0cadf78f5da", "photo-1513694203232-719a280e022f",
        "photo-1507598641400-c58257068ef2", "photo-1513519245088-0e12902e5a38"
    ],
    "kitchen-dining": [
        "photo-1556911220-e15b29be8c8f", "photo-1590794056226-79ef3a8147e1", "photo-1596797882942-f6110f9d5060",
        "photo-1610701596007-11502861dcfa", "photo-1531080800147-5975ff0d7b27", "photo-1584269600464-37b1b58a9fe7",
        "photo-1556911220-e15b29be8c8f", "photo-1544816155-12df9643f363"
    ],
    "fitness": [
        "photo-1517838277536-f5f99be501cd", "photo-1526506118085-60ce8714f8c5", "photo-1605296867304-46d5465a25f1",
        "photo-1584735935682-2f2b69dff9d2", "photo-1518611012118-696072aa579a", "photo-1571019614242-c5c5dee9f50b",
        "photo-1517838277536-f5f99be501cd", "photo-1526506118085-60ce8714f8c5"
    ],
    "books": [
        "photo-1544947950-fa07a98d237f", "photo-1512820790803-83ca734da794", "photo-1516979187457-637abb4f9353",
        "photo-1497633762265-9d179a990aa6", "photo-1506880018603-83d5b814b5a6", "photo-1532012197267-da84d127e765",
        "photo-1512820790803-83ca734da794", "photo-1516979187457-637abb4f9353"
    ],
    "groceries": [
        "photo-1542838132-92c53300491e", "photo-1471193945509-9ad0617afabf", "photo-1578916171728-46686eac8d58",
        "photo-1506084868230-bb9d95c24759", "photo-1569562211093-4ed0d0758f12", "photo-1513558161293-cdaf765ed2fd",
        "photo-1542838132-92c53300491e", "photo-1471193945509-9ad0617afabf"
    ],
    "pet-supplies": [
        "photo-1516734212186-a967f81ad0d7", "photo-1541599540903-216a46cf1df0", "photo-1583511655857-d19b40a7a54e",
        "photo-1535930891776-0c2dfb7fda1a", "photo-1504595403659-908722149b8e", "photo-1601758228041-f3b2795255f1",
        "photo-1516734212186-a967f81ad0d7", "photo-1541599540903-216a46cf1df0"
    ]
}

def is_image_url_valid(url):
    """
    Checks if the given image URL is valid by issuing a fast HEAD or GET request via urllib.
    Caches the results to ensure minimal performance impact on page loads.
    
    If validation fails due to connection errors, DNS errors, or handshake timeouts,
    it falls back to True to allow known Unsplash static assets to function gracefully.
    If the server specifically returns an HTTP error code (e.g. 404, 403), it returns False.
    """
    cache_key = f"image_valid_{url.replace(' ', '_')}"
    cached_val = cache.get(cache_key)
    if cached_val is not None:
        return cached_val

    is_valid = True

    try:
        req = urllib.request.Request(
            url,
            method="HEAD",
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        )
        with urllib.request.urlopen(req, context=SSL_CONTEXT, timeout=2.0) as response:
            is_valid = (response.status == 200)
    except urllib.error.HTTPError as e:
        # Actual HTTP error code from the server (e.g. 404, 403, 500)
        if e.code in [405, 501]:
            # Fallback to GET if HEAD method is disabled
            try:
                req_get = urllib.request.Request(
                    url,
                    method="GET",
                    headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
                )
                with urllib.request.urlopen(req_get, context=SSL_CONTEXT, timeout=2.0) as response_get:
                    is_valid = (response_get.status == 200)
            except urllib.error.HTTPError as e_get:
                print(f"[is_image_url_valid] HTTP Error {e_get.code} on fallback GET for {url}")
                is_valid = False
            except Exception:
                # Connection/timeout error on fallback, trust the static ID
                is_valid = True
        else:
            print(f"[is_image_url_valid] HTTP Error {e.code} on HEAD for {url}")
            is_valid = False
    except urllib.error.URLError as e:
        # DNS issue, SSL handshake timeout, proxy block - fallback to True for reliability
        print(f"[is_image_url_valid] URLError for {url}: {e.reason}. Outbound request blocked or timed out. Falling back to True.")
        is_valid = True
    except Exception as ex:
        # Socket timeouts or generic exceptions
        print(f"[is_image_url_valid] Outbound request exception for {url}: {ex}. Falling back to True.")
        is_valid = True

    # Cache validation result for 1 day
    cache.set(cache_key, is_valid, timeout=86400)
    return is_valid

def pre_validate_urls(urls):
    """
    Validates a list of image URLs in parallel using ThreadPoolExecutor.
    Caches the results for fast synchronous lookup afterwards.
    """
    uncached_urls = [url for url in urls if cache.get(f"image_valid_{url.replace(' ', '_')}") is None]
    if not uncached_urls:
        return
        
    print(f"[pre_validate_urls] Validating {len(uncached_urls)} URLs in parallel...")
    with ThreadPoolExecutor(max_workers=30) as executor:
        executor.map(is_image_url_valid, uncached_urls)
    print("[pre_validate_urls] Parallel validation complete.")
