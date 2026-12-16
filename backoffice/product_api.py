import requests
import os

# Use address in .env or fall back to localhost 
PRODUCT_API_URL = os.environ.get("PRODUCT_API_URL", "http://localhost:5001")

class ProductAPIError(Exception):
    """Raise when product cannot be reached or returns error"""

def get_product(product_id):
    """Fetch a product from product API; return a dict or None"""
    try:
        response = requests.get(f"{PRODUCT_API_URL}/api/v1/products/{product_id}", timeout = 5)
    except requests.RequestException as error:
        raise ProductAPIError("Product API is unavailable") from error
    if response.status_code == 404:
        return None
    # Raise an error for other errors that is not 404, for eg. 500
    response.raise_for_status()
    # return the reply into a python dictionary
    return response.json()


        
def product_exists(product_id):
    """if product API knows SKU = true; otherwise false"""
    product = get_product(product_id)
    if product is None:
        return False
    return True

def list_products():
    try:
        response = requests.get(f"{PRODUCT_API_URL}/api/v1/products", params={"limit": 100}, timeout = 5)
        response.raise_for_status()
    except requests.RequestException as error:
        raise ProductAPIError("Product API is unavailable") from error
    return response.json()["results"] # gives only value stored under results key



