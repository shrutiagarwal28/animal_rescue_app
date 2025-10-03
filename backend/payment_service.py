"""
Payment Service Integration for Animal Rescue Network
Supports Stripe (International) and Razorpay (India)
"""
import os
import logging
from typing import Dict, Optional
from datetime import datetime
import stripe
import razorpay
from models import DonationCreate, Donation

logger = logging.getLogger(__name__)

# Configuration
STRIPE_SECRET_KEY = os.getenv("STRIPE_SECRET_KEY")
STRIPE_WEBHOOK_SECRET = os.getenv("STRIPE_WEBHOOK_SECRET")
RAZORPAY_KEY_ID = os.getenv("RAZORPAY_KEY_ID")
RAZORPAY_KEY_SECRET = os.getenv("RAZORPAY_KEY_SECRET")

# Initialize payment clients
if STRIPE_SECRET_KEY:
    stripe.api_key = STRIPE_SECRET_KEY

if RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET:
    razorpay_client = razorpay.Client(auth=(RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET))


class PaymentService:
    """Unified payment service for donations"""

    @staticmethod
    async def create_stripe_payment_intent(amount: float, currency: str = "usd", metadata: Dict = None) -> Dict:
        """Create Stripe payment intent"""
        try:
            # Convert to cents for Stripe
            amount_cents = int(amount * 100)

            intent = stripe.PaymentIntent.create(
                amount=amount_cents,
                currency=currency.lower(),
                metadata=metadata or {},
                automatic_payment_methods={'enabled': True}
            )

            return {
                "success": True,
                "client_secret": intent.client_secret,
                "payment_intent_id": intent.id,
                "amount": amount,
                "currency": currency
            }

        except stripe.error.StripeError as e:
            logger.error(f"Stripe error: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }

    @staticmethod
    async def create_razorpay_order(amount: float, currency: str = "INR", metadata: Dict = None) -> Dict:
        """Create Razorpay order"""
        try:
            # Convert to paise for Razorpay (INR)
            amount_paise = int(amount * 100)

            order = razorpay_client.order.create({
                'amount': amount_paise,
                'currency': currency.upper(),
                'notes': metadata or {}
            })

            return {
                "success": True,
                "order_id": order['id'],
                "amount": amount,
                "currency": currency,
                "key_id": RAZORPAY_KEY_ID
            }

        except Exception as e:
            logger.error(f"Razorpay error: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }

    @staticmethod
    async def verify_stripe_payment(payment_intent_id: str) -> Dict:
        """Verify Stripe payment status"""
        try:
            intent = stripe.PaymentIntent.retrieve(payment_intent_id)

            return {
                "success": True,
                "status": intent.status,
                "amount": intent.amount / 100,  # Convert back from cents
                "currency": intent.currency,
                "metadata": intent.metadata
            }

        except stripe.error.StripeError as e:
            logger.error(f"Stripe verification error: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }

    @staticmethod
    async def verify_razorpay_payment(razorpay_order_id: str, razorpay_payment_id: str, razorpay_signature: str) -> Dict:
        """Verify Razorpay payment signature"""
        try:
            # Verify signature
            razorpay_client.utility.verify_payment_signature({
                'razorpay_order_id': razorpay_order_id,
                'razorpay_payment_id': razorpay_payment_id,
                'razorpay_signature': razorpay_signature
            })

            # Get payment details
            payment = razorpay_client.payment.fetch(razorpay_payment_id)

            return {
                "success": True,
                "status": payment['status'],
                "amount": payment['amount'] / 100,  # Convert back from paise
                "currency": payment['currency'],
                "payment_id": razorpay_payment_id,
                "order_id": razorpay_order_id
            }

        except Exception as e:
            logger.error(f"Razorpay verification error: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }

    @staticmethod
    async def process_donation(donation_data: DonationCreate, donor_id: str) -> Dict:
        """Process donation based on payment method"""
        try:
            # Determine payment gateway based on currency or location
            if donation_data.currency.upper() == "INR":
                payment_gateway = "razorpay"
            else:
                payment_gateway = "stripe"

            metadata = {
                "donor_id": donor_id,
                "alert_id": donation_data.alert_id,
                "type": "animal_rescue_donation"
            }

            if payment_gateway == "stripe":
                result = await PaymentService.create_stripe_payment_intent(
                    amount=donation_data.amount,
                    currency=donation_data.currency,
                    metadata=metadata
                )
            else:
                result = await PaymentService.create_razorpay_order(
                    amount=donation_data.amount,
                    currency=donation_data.currency,
                    metadata=metadata
                )

            if result["success"]:
                result["payment_gateway"] = payment_gateway

            return result

        except Exception as e:
            logger.error(f"Donation processing error: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }

    @staticmethod
    async def handle_stripe_webhook(payload: bytes, signature: str) -> Dict:
        """Handle Stripe webhook events"""
        try:
            event = stripe.Webhook.construct_event(
                payload, signature, STRIPE_WEBHOOK_SECRET
            )

            if event['type'] == 'payment_intent.succeeded':
                payment_intent = event['data']['object']
                return {
                    "success": True,
                    "event_type": "payment_succeeded",
                    "payment_intent_id": payment_intent['id'],
                    "amount": payment_intent['amount'] / 100,
                    "currency": payment_intent['currency'],
                    "metadata": payment_intent['metadata']
                }

            elif event['type'] == 'payment_intent.payment_failed':
                payment_intent = event['data']['object']
                return {
                    "success": True,
                    "event_type": "payment_failed",
                    "payment_intent_id": payment_intent['id'],
                    "error": payment_intent.get('last_payment_error', {}).get('message', 'Unknown error')
                }

            return {
                "success": True,
                "event_type": event['type'],
                "message": "Event received but not processed"
            }

        except ValueError as e:
            logger.error(f"Invalid Stripe webhook payload: {str(e)}")
            return {
                "success": False,
                "error": "Invalid payload"
            }

        except stripe.error.SignatureVerificationError as e:
            logger.error(f"Invalid Stripe webhook signature: {str(e)}")
            return {
                "success": False,
                "error": "Invalid signature"
            }

    @staticmethod
    async def create_refund(payment_id: str, amount: float = None, reason: str = None) -> Dict:
        """Create refund for a payment"""
        try:
            # For Stripe
            if payment_id.startswith('pi_'):
                refund_data = {'payment_intent': payment_id}
                if amount:
                    refund_data['amount'] = int(amount * 100)  # Convert to cents
                if reason:
                    refund_data['reason'] = reason

                refund = stripe.Refund.create(**refund_data)

                return {
                    "success": True,
                    "refund_id": refund.id,
                    "amount": refund.amount / 100,
                    "status": refund.status
                }

            # For Razorpay
            else:
                refund_data = {'amount': int(amount * 100) if amount else None}
                if reason:
                    refund_data['notes'] = {'reason': reason}

                refund = razorpay_client.payment.refund(payment_id, refund_data)

                return {
                    "success": True,
                    "refund_id": refund['id'],
                    "amount": refund['amount'] / 100,
                    "status": refund['status']
                }

        except Exception as e:
            logger.error(f"Refund error: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }

    @staticmethod
    async def get_donation_analytics(start_date: datetime, end_date: datetime) -> Dict:
        """Get donation analytics for a date range"""
        try:
            analytics = {
                "total_donations": 0,
                "total_amount": 0.0,
                "successful_payments": 0,
                "failed_payments": 0,
                "refunds": 0,
                "average_donation": 0.0,
                "currency_breakdown": {},
                "daily_breakdown": []
            }

            # This would typically query your database
            # For now, returning structure for implementation

            return {
                "success": True,
                "analytics": analytics
            }

        except Exception as e:
            logger.error(f"Analytics error: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }


# Utility functions for payment processing
def format_amount_for_display(amount: float, currency: str) -> str:
    """Format amount for display with proper currency symbol"""
    currency_symbols = {
        "USD": "$",
        "EUR": "€",
        "GBP": "£",
        "INR": "₹",
        "CAD": "C$",
        "AUD": "A$"
    }

    symbol = currency_symbols.get(currency.upper(), currency.upper())
    return f"{symbol}{amount:.2f}"

def get_payment_gateway_fee(amount: float, gateway: str, currency: str = "USD") -> float:
    """Calculate payment gateway processing fee"""
    if gateway.lower() == "stripe":
        # Stripe fees: 2.9% + $0.30 for USD
        if currency.upper() == "USD":
            return (amount * 0.029) + 0.30
        else:
            return amount * 0.029  # Simplified for other currencies

    elif gateway.lower() == "razorpay":
        # Razorpay fees: 2% for domestic cards in India
        return amount * 0.02

    return 0.0

def validate_donation_amount(amount: float, currency: str) -> Dict:
    """Validate donation amount based on currency and gateway limits"""
    min_amounts = {
        "USD": 1.00,
        "EUR": 1.00,
        "GBP": 1.00,
        "INR": 50.00,
        "CAD": 1.00,
        "AUD": 1.00
    }

    max_amounts = {
        "USD": 10000.00,
        "EUR": 10000.00,
        "GBP": 10000.00,
        "INR": 500000.00,
        "CAD": 10000.00,
        "AUD": 10000.00
    }

    currency = currency.upper()
    min_amount = min_amounts.get(currency, 1.00)
    max_amount = max_amounts.get(currency, 10000.00)

    if amount < min_amount:
        return {
            "valid": False,
            "error": f"Minimum donation amount is {format_amount_for_display(min_amount, currency)}"
        }

    if amount > max_amount:
        return {
            "valid": False,
            "error": f"Maximum donation amount is {format_amount_for_display(max_amount, currency)}"
        }

    return {"valid": True}
