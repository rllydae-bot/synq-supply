
import os
import requests
from decimal import Decimal
from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)

CORS(
    app,
    resources={
        r"/api/*": {
            "origins": "https://rllydae-bot.github.io"
        }
    }
)

# Official website prices — model and storage must match.
PRODUCTS = {
    ("iPhone 11 Pro", "64GB"): "144.99",
    ("iPhone 11 Pro", "128GB"): "154.99",
    ("iPhone 11 Pro", "256GB"): "165.99",
    ("iPhone 11 Pro Max", "64GB"): "160.99",
    ("iPhone 11 Pro Max", "128GB"): "180.99",

    ("iPhone 12 mini", "64GB"): "139.99",
    ("iPhone 12 mini", "128GB"): "147.99",
    ("iPhone 12 mini", "256GB"): "160.99",
    ("iPhone 12", "64GB"): "158.99",
    ("iPhone 12", "128GB"): "171.99",
    ("iPhone 12 Pro", "128GB"): "184.99",
    ("iPhone 12 Pro", "256GB"): "197.99",
    ("iPhone 12 Pro Max", "128GB"): "230.99",
    ("iPhone 12 Pro Max", "256GB"): "250.99",

    ("iPhone 13 mini", "128GB"): "155.99",
    ("iPhone 13 mini", "256GB"): "170.99",
    ("iPhone 13", "128GB"): "223.99",
    ("iPhone 13", "256GB"): "234.99",
    ("iPhone 13 Pro", "128GB"): "275.99",
    ("iPhone 13 Pro", "256GB"): "285.99",
    ("iPhone 13 Pro Max", "128GB"): "346.99",
    ("iPhone 13 Pro Max", "256GB"): "361.99",

    ("iPhone 14", "128GB"): "418.99",
    ("iPhone 14", "256GB"): "432.99",
    ("iPhone 14 Plus", "128GB"): "446.99",
    ("iPhone 14 Plus", "256GB"): "455.99",
    ("iPhone 14 Pro", "128GB"): "464.99",
    ("iPhone 14 Pro", "256GB"): "461.99",
    ("iPhone 14 Pro Max", "128GB"): "523.99",
    ("iPhone 14 Pro Max", "256GB"): "532.99",

    ("iPhone 15", "128GB"): "475.99",
    ("iPhone 15", "256GB"): "485.99",
    ("iPhone 15 Plus", "128GB"): "520.99",
    ("iPhone 15 Plus", "256GB"): "531.99",
    ("iPhone 15 Pro", "128GB"): "495.99",
    ("iPhone 15 Pro", "256GB"): "520.99",
    ("iPhone 15 Pro Max", "256GB"): "563.99",
    ("iPhone 15 Pro Max", "512GB"): "585.99",

    ("iPhone 16", "128GB"): "622.99",
    ("iPhone 16", "256GB"): "640.99",
    ("iPhone 16 Pro", "128GB"): "644.99",
    ("iPhone 16 Pro", "256GB"): "654.99",
    ("iPhone 16 Pro Max", "256GB"): "660.99",
    ("iPhone 16 Pro Max", "512GB"): "677.99",

    ("iPhone 17 Pro", "256GB"): "685.99",
    ("iPhone 17 Pro", "512GB"): "700.99",
    ("iPhone 17 Pro Max", "256GB"): "690.99",
    ("iPhone 17 Pro Max", "512GB"): "720.99",
    ("iPhone 17 Pro Max", "1TB"): "780.99",
    ("iPhone 17 Pro Max", "2TB"): "810.99",

    ("iPhone 18 Pro", "256GB"): "980.99",
    ("iPhone 18 Pro", "512GB"): "1010.99",
    ("iPhone 18 Pro", "1TB"): "1160.99",
    ("iPhone 18 Pro", "2TB"): "1310.99",
    ("iPhone 18 Pro Max", "256GB"): "1110.99",
    ("iPhone 18 Pro Max", "512GB"): "1210.99",
    ("iPhone 18 Pro Max", "1TB"): "1510.99",
    ("iPhone 18 Pro Max", "2TB"): "1710.99",

    ("iPhone Duo", "256GB"): "1610.99",
    ("iPhone Duo", "512GB"): "1640.99",
    ("iPhone Duo", "1TB"): "1660.99",
    ("iPhone Duo", "2TB"): "1710.99",
}


@app.get("/")
def home():
    return "SYNQ SUPPLY payment server is running."


@app.post("/api/create-checkout")
def create_checkout():
    token = os.environ.get("HELCIM_API_TOKEN")

    if not token:
        return jsonify({
            "error": "Payment configuration is missing."
        }), 500

    data = request.get_json(silent=True) or {}

    model = data.get("model")
    storage = data.get("storage")
    quantity = data.get("quantity", 1)

    if not isinstance(model, str) or not isinstance(storage, str):
        return jsonify({"error": "Invalid product selection."}), 400

    if type(quantity) is not int or quantity < 1 or quantity > 5:
        return jsonify({"error": "Quantity must be between 1 and 5."}), 400

    price = PRODUCTS.get((model, storage))

    if price is None:
        return jsonify({"error": "Product or storage option not found."}), 400

    amount = (Decimal(price) * quantity).quantize(Decimal("0.01"))

    try:
        response = requests.post(
            "https://api.helcim.com/v2/helcim-pay/initialize",
            headers={
                "accept": "application/json",
                "api-token": token,
                "content-type": "application/json"
            },
            json={
                "paymentType": "purchase",
                "amount": float(amount),
                "currency": "USD",
                "paymentMethod": "cc",
                "displayContactFields": 1,
                "confirmationScreen": True
            },
            timeout=30
        )

        result = response.json()

        if not response.ok:
            app.logger.error(
                "Helcim checkout initialization failed: %s",
                response.status_code
            )
            return jsonify({
                "error": "Checkout could not be started."
            }), 502

        return jsonify(result), 200

    except (requests.RequestException, ValueError):
        return jsonify({
            "error": "Unable to contact payment provider."
        }), 502
