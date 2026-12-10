import requests

PRODUCT_API_URL = "http://localhost:5001"

def get_product(product_id):
    """Fetch a product from product API; return a dict or None"""
    # adds a timeout of 5 seconds to stop app from hanging if API is slow
    response = requests.get(f"{PRODUCT_API_URL}/api/v1/products/{product_id}", timeout = 5)
    if response.status_code == 404:
        return None
    # Raise an error for other errors that is not 404, for eg. 500
    response.raise_for_status()
    # return the reply into a python dictionary
    return response.json()

