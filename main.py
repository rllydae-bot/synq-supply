
import os
import time
import json
import hashlib
import hmac
import logging
import requests

from decimal import Decimal, InvalidOperation
from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
app.logger.setLevel(logging.INFO)

WEBSITE_ORIGIN = "https://rllydae-bot.github.io"
HELCIM_API_TOKEN = os.environ.get("HELCIM_API_TOKEN")

CORS(
    app,
    resources={r"/api/*": {"origins": [WEBSITE_ORIGIN]}},
    methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"]
)

PRODUCTS = {
    "iPhone 11 Pro": {
        "64GB": "144.99", "128GB": "154.99", "256GB": "165.99"
    },
    "iPhone 11 Pro Max": {
        "64GB": "160.99", "128GB": "180.99"
    },
    "iPhone 12 mini": {
        "64GB": "139.99", "128GB": "147.99", "256GB": "160.99"
    },
    "iPhone 12": {
        "64GB": "158.99", "128GB": "171.99"
    },
    "iPhone 12 Pro": {
        "128GB": "184.99", "256GB": "197.99"
    },
    "iPhone 12 Pro Max": {
        "128GB": "230.99", "256GB": "250.99"
    },
    "iPhone 13 mini": {
        "128GB": "155.99", "256GB": "170.99"
    },
    "iPhone 13": {
        "128GB": "223.99", "256GB": "234.99"
    },
    "iPhone 13 Pro": {
        "128GB": "275.99", "256GB": "285.99"
    },
    "iPhone 13 Pro Max": {
        "128GB": "346.99", "256GB": "361.99"
    },
    "iPhone 14": {
        "128GB": "418.99", "256GB": "432.99"
    },
    "iPhone 14 Plus": {
        "128GB": "446.99", "256GB": "455.99"
    },
    "iPhone 14 Pro": {
        "128GB": "464.99", "256GB": "461.99"
    },
    "iPhone 14 Pro Max": {
        "128GB": "523.99", "256GB": "532.99"
    },
    "iPhone 15": {
        "128GB": "475.99", "256GB": "485.99"
    },
    "iPhone 15 Plus": {
        "128GB": "520.99", "256GB": "531.99"
    },
    "iPhone 15 Pro": {
        "128GB": "495.99", "256GB": "520.99"
    },
    "iPhone 15 Pro Max": {
        "256GB": "563.99", "512GB": "585.99"
    },
    "iPhone 16": {
        "128GB": "622.99", "256GB": "640.99"
    },
    "iPhone 16 Pro": {
        "128GB": "644.99", "256GB": "654.99"
    },
    "iPhone 16 Pro Max": {
        "256GB": "660.99", "512GB": "677.99"
    },
    "iPhone 17 Pro": {
        "256GB": "685.99", "512GB": "700.99"
    },
    "iPhone 17 Pro Max": {
        "256GB": "690.99",
        "512GB": "720.99",
        "1TB": "780.99",
        "2TB": "810.99"
    },
    "iPhone 18 Pro": {
        "256GB": "980.99",
        "512GB": "1010.99",
        "1TB": "1160.99",
        "2TB": "1310.99"
    },
    "iPhone 18 Pro Max": {
        "256GB": "1110.99",
        "512GB": "1210.99",
        "1TB": "1510.99",
        "2TB": "1710.99"
    }
}

checkout_sessions = {}


@app.get("/")
def home():
    return "SYNQ SUPPLY payment server is running."


@app.post("/api/create-checkout")
def create_checkout():

    if not HELCIM_API_TOKEN:
        app.logger.error("HELCIM_API_TOKEN is missing.")
        return jsonify({
            "error": "Payment server is not configured."
        }), 500

    body = request.get_json(silent=True) or {}
    items = body.get("items")

    if not isinstance(items, list) or not items:
        return jsonify({"error": "Your shopping bag is empty."}), 400

    if len(items) > 20:
        return jsonify({"error": "Too many items in one order."}), 400

    total = Decimal("0.00")
    order_items = []

    for item in items:
        if not isinstance(item, dict):
            return jsonify({"error": "Invalid product selection."}), 400

        model = item.get("model")
        storage = item.get("storage")
        quantity = item.get("quantity", 1)

        if not isinstance(model, str) or not isinstance(storage, str):
            return jsonify({"error": "Invalid product selection."}), 400

        if isinstance(quantity, bool) or not isinstance(quantity, int):
            return jsonify({"error": "Invalid quantity."}), 400

        if quantity < 1 or quantity > 5:
            return jsonify({"error": "Quantity must be between 1 and 5."}), 400

        if model not in PRODUCTS or storage not in PRODUCTS[model]:
            return jsonify({"error": "Product or storage not found."}), 400

        unit_price = Decimal(PRODUCTS[model][storage])
        line_total = unit_price * quantity
        total += line_total

        order_items.append({
            "model": model,
            "storage": storage,
            "quantity": quantity,
            "unit_price": str(unit_price),
            "line_total": str(line_total)
        })

    total = total.quantize(Decimal("0.01"))

    # Use the documented HelcimPay.js initialization fields.
    payload = {
        "paymentType": "purchase",
        "amount": float(total),
        "currency": "USD",
        "paymentMethod": "cc",
        "displayContactFields": 1,
        "language": "en"
    }

    try:
        response = requests.post(
            "https://api.helcim.com/v2/helcim-pay/initialize",
            headers={
                "accept": "application/json",
                "api-token": HELCIM_API_TOKEN,
                "content-type": "application/json"
            },
            json=payload,
            timeout=30
        )

        try:
            result = response.json()
        except ValueError:
            result = {"message": response.text[:1000]}

        if not response.ok:
            # Log Helcim's actual response for troubleshooting.
            app.logger.error(
                "Helcim initialization failed: HTTP %s | %s",
                response.status_code,
                json.dumps(result)
            )

            return jsonify({
                "error": "Helcim rejected checkout initialization.",
                "details": result
            }), 502

        checkout_token = result.get("checkoutToken")
        secret_token = result.get("secretToken")

        if not checkout_token or not secret_token:
            app.logger.error(
                "Helcim response did not contain checkout tokens: %s",
                json.dumps(result)
            )
            return jsonify({
                "error": "Helcim returned an incomplete checkout session."
            }), 502

        checkout_sessions[checkout_token] = {
            "secret_token": secret_token,
            "amount": total,
            "currency": "USD",
            "items": order_items,
            "created": time.time()
        }

        return jsonify({
            "checkoutToken": checkout_token,
            "amount": str(total),
            "currency": "USD"
        })

    except requests.RequestException:
        app.logger.exception("Could not connect to Helcim.")
        return jsonify({
            "error": "Could not contact payment provider."
        }), 502


@app.post("/api/validate-payment")
def validate_payment():

    body = request.get_json(silent=True) or {}

    checkout_token = body.get("checkoutToken")
    raw_data = body.get("rawDataResponse")
    helcim_hash = body.get("hash")

    if not isinstance(checkout_token, str):
        return jsonify({
            "verified": False,
            "error": "Invalid checkout session."
        }), 400

    session = checkout_sessions.get(checkout_token)

    if not session:
        return jsonify({
            "verified": False,
            "error": "Checkout session not found or expired."
        }), 400

    if time.time() - session["created"] > 3600:
        checkout_sessions.pop(checkout_token, None)
        return jsonify({
            "verified": False,
            "error": "Checkout session expired."
        }), 400

    if not isinstance(raw_data, dict) or not isinstance(helcim_hash, str):
        return jsonify({
            "verified": False,
            "error": "Invalid payment response."
        }), 400

    try:
        encoded_data = json.dumps(
            raw_data,
            separators=(",", ":"),
            ensure_ascii=True
        )

        expected_hash = hashlib.sha256(
            (encoded_data + session["secret_token"]).encode("utf-8")
        ).hexdigest()

        if not hmac.compare_digest(expected_hash, helcim_hash):
            return jsonify({
                "verified": False,
                "error": "Payment verification failed."
            }), 400

        status = str(raw_data.get("status", "")).upper()
        transaction_type = str(raw_data.get("type", "")).lower()
        currency = str(raw_data.get("currency", "")).upper()

        try:
            paid_amount = Decimal(
                str(raw_data.get("amount", "0"))
            ).quantize(Decimal("0.01"))
        except (InvalidOperation, ValueError):
            return jsonify({
                "verified": False,
                "error": "Invalid payment amount."
            }), 400

        if status != "APPROVED":
            return jsonify({
                "verified": False,
                "error": "Payment was not approved."
            }), 400

        if transaction_type != "purchase":
            return jsonify({
                "verified": False,
                "error": "Unexpected transaction type."
            }), 400

        if currency != session["currency"]:
            return jsonify({
                "verified": False,
                "error": "Currency does not match."
            }), 400

        if paid_amount != session["amount"]:
            return jsonify({
                "verified": False,
                "error": "Payment amount does not match."
            }), 400

        transaction_id = raw_data.get("transactionId")

        if not transaction_id:
            return jsonify({
                "verified": False,
                "error": "Missing transaction reference."
            }), 400

        checkout_sessions.pop(checkout_token, None)

        app.logger.info(
            "Verified payment transaction: %s",
            str(transaction_id)
        )

        return jsonify({
            "verified": True,
            "message": "Payment response verified.",
            "transactionId": str(transaction_id),
            "amount": str(paid_amount),
            "currency": currency
        })

    except (TypeError, ValueError):
        app.logger.exception("Payment validation error.")
        return jsonify({
            "verified": False,
            "error": "Could not verify payment response."
        }), 400


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
