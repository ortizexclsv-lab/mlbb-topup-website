# MLBB reseller launch — safe setup

## Current status
- Existing customer order flow is preserved.
- Supplier live ordering is **OFF**.
- EsonShopPH is only a candidate supplier until the reseller application is approved.
- "Pay per order" currently appears to deduct from a prepaid Eson Coins wallet; it is not confirmed postpaid/no-deposit.
- No customer payment should be accepted until supplier fulfillment and payment verification are tested.

## Supplier activation checklist
1. Apply for an EsonShopPH reseller account.
2. Ask in writing whether they offer postpaid / no-upfront-deposit fulfillment. Ask for the minimum wallet balance and refund rules.
3. Obtain the activated reseller API documentation, API key, signing secret, IP allowlist requirements, exact MLBB PH catalog IDs, callback signature specification, and test-order instructions.
4. Confirm account age/contract requirements. If under 18, involve a parent or guardian and do not submit false identity details.
5. Test with the supplier's no-charge test-order mode first.
6. Implement server-side HMAC signing, timestamp validation, callback signature verification, idempotency, retry protection, and order reconciliation.
7. Only mark an order Completed after the supplier confirms delivery.

## Railway environment variables
Set these only in Railway Variables, never in GitHub or browser JavaScript:
- ESON_API_BASE_URL (use the exact base URL from the activated API docs)
- ESON_API_KEY
- ESON_SIGNING_SECRET
- ESON_LIVE_ENABLED=false until the integration is verified

The scaffold in `supplier_integration.py` deliberately fails closed. It does not guess the supplier's signature canonicalization or send paid orders.

## No-ad customer acquisition starter
- Make a Facebook page and post transparent package prices only after supplier prices are confirmed.
- Share the page in MLBB community groups only where promotions are allowed; do not spam.
- Offer order-status updates and clear refund terms.
- Start with organic posts and referrals; do not promise instant delivery before it is proven.
- Keep a simple ledger of supplier cost, payment received, fees, refunds, and actual profit.
- Do not advertise "unlimited diamonds", free diamonds, or Moonton affiliation unless officially authorized.
