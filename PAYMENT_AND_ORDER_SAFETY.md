# Payment and Order Safety

This document describes the current safe operating boundary for the store.

## Payment status

- The current DITO flow is a manual regular-load transfer process, not a DITO payment gateway.
- A customer-entered transaction/reference number is only a claim; it is not proof of receipt.
- Verify the actual incoming load in the seller's own DITO account before accepting payment.
- Never ask a customer for a DITO password, OTP, PIN, or account login.
- Do not describe regular prepaid load as cash, GCash, or a withdrawable balance.
- Do not promise automatic payment confirmation.

## Order status

- Pending: order received; payment and player details are not yet verified.
- Processing: payment has been checked and fulfillment has genuinely started.
- Completed: use only after the supplier confirms successful delivery to the correct player/server.
- Rejected: use when the order cannot be fulfilled; communicate the reason and refund/return policy.

Do not mark an order Completed just because a customer submitted a reference number or because a supplier request was accepted.

## Before enabling a supplier

1. Obtain reseller approval and the current official API documentation.
2. Confirm whether the supplier requires prepaid wallet funding, postpaid credit, or per-order billing. Do not assume pay per order means zero deposit.
3. Obtain credentials privately and store them only as Railway variables.
4. Confirm catalog IDs, price/currency, request signing, timestamps, idempotency, status polling, callback signature verification, and refund behavior.
5. Test using the supplier's no-charge test order.
6. Verify successful delivery, failed delivery, duplicate requests, timeout recovery, and callback replay handling.
7. Keep live ordering disabled until all tests pass.

## Customer-facing transparency

Publish the exact price, payment method, expected delivery window, and refund/cancellation terms before accepting payment. Do not advertise instant delivery, guaranteed stock, zero-deposit supplier access, or Moonton affiliation unless each claim is verified.

## Security

- Never commit environment files, API keys, signing secrets, admin passwords, or database credentials.
- Use a unique strong secret key and admin password.
- Restrict admin access and use HTTPS.
- Keep backups of the order database and periodically test restoration.
- Review price/package validation before opening the store to public orders.

This checklist is operational guidance, not proof that the supplier or payment channel is active.
