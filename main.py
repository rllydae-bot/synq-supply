
import os
from decimal import Decimal
from flask import Flask, request, jsonify
from flask_cors import CORS
import requests

app = Flask(__name__)

CORS(
    app,
    resources={r"/api/*": {"origins": "https://rllydae-bot.github.io"}}
)

HELClM_URL = "https://api.helcim.com/v2/helcim-pay/initialize"

# Server-side prices in USD. Customers cannot change these prices.
PRICES = {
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
    return jsonify({"message": "SYNQ SUPPLY payment service is running"})


@app.post("/api/create-checkout")
def create_checkout():
    api_token = os.environ.get("HELCIM_API_TOKEN")

    if not api_token:
        return jsonify({"error": "Payment service is not configured"}), 500

    data = request.get_json(silent=True) or {}
    items = data.get("items")

    if not isinstance(items, list) or not items:
        return jsonify({"error": "Your bag is empty"}), 400

    total = Decimal("0.00")

    try:
        for item in items:
            model = item.get("model")
            storage = item.get("storage")
            quantity = int(item.get("quantity", 1))

            if quantity < 1 or quantity > 5:
                return jsonify({"error": "Invalid quantity"}), 400

            price = PRICES.get((model, storage))
            if price is None:
                return jsonify({"error": "Invalid product selection"}), 400

            total += Decimal(price) * quantity

        total = total.quantize(Decimal("0.01"))

        response = requests.post(
            HELClM_URL,
            headers={
                "accept": "application/json",
                "content-type": "application/json",
                "api-token": api_token
            },
            json={
                "paymentType": "purchase",
                "amount": float(total),
                "currency": "USD",
                "paymentMethod": "cc",
                "confirmationScreen": True,
                "displayContactFields": 1
            },
            timeout=30
        )

        result = response.json()

        if response.status_code != 200:
            return jsonify({"error": "Helcim could not start checkout"}), 502

        if not result.get("checkoutToken") or not result.get("secretToken"):
            return jsonify({"error": "Checkout response was incomplete"}), 502

        return jsonify({
            "checkoutToken": result["checkoutToken"],
            "secretToken": result["secretToken"],
            "amount": str(total)
        })

    except (ValueError, TypeError, AttributeError):
        return jsonify({"error": "Please check your order details"}), 400
    except requests.RequestException:
        return jsonify({"error": "Unable to connect to payment service"}), 502


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))

