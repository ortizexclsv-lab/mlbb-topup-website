# Launch readiness checklist

This checklist separates preparation from live operation. A checked item must be supported by evidence.

## Supplier
- [ ] Supplier account approved
- [ ] Written confirmation of deposit, prepaid-wallet, or postpaid terms
- [ ] Current MLBB PH product catalogue and supplier costs received
- [ ] Official API documentation received
- [ ] Test API credentials received
- [ ] Test order and signed callback successfully verified
- [ ] Refund and failed-order process documented

## Store and payments
- [ ] Product/package allowlist configured from verified supplier catalogue
- [ ] Customer price and margin calculations reviewed
- [ ] Payment instructions clearly identify the actual payment method
- [ ] Payment verification is manual or connected to a verified payment provider
- [ ] Refund, delay, and support policies are visible
- [ ] No order is marked Completed without supplier delivery confirmation

## Security
- [ ] Admin password is strong and private
- [ ] Secret keys and supplier credentials are stored as hosting secrets
- [ ] No credentials are committed to Git
- [ ] Customer inputs are validated server-side
- [ ] Admin routes are protected
- [ ] Backups and restore procedure tested

## Release
- [ ] Automated tests pass
- [ ] Test purchase completed without charging a real customer
- [ ] Logs do not expose passwords, API keys, or payment secrets
- [ ] Production deployment reviewed and explicitly approved

**Do not launch live supplier fulfillment or accept customer payments for an unverified package.**
