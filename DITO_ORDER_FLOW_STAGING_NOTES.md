# Secure DITO order flow — staging branch only

This branch contains the reviewed draft of the customer order form and admin workflow. It is NOT deployed to the live Railway service.

## Current configured catalog
- Weekly Diamond Pass: PHP 200.
- The server selects the amount from the product catalog; customer-submitted amounts are ignored.
- No other package is enabled until its supplier cost and selling price are confirmed.

## Order safeguards
- Player ID and Server ID formats are validated.
- A DITO Share Load transaction/reference number is required.
- A database-level unique index prevents reuse of a non-empty payment reference.
- New orders remain Pending. The seller must independently confirm that the regular DITO load actually arrived before moving an order to Processing.
- Processing can become Completed only after the seller independently confirms actual supplier delivery.
- CSRF tokens protect order submission, admin login, and admin status changes.
- Admin session cookies are HttpOnly and SameSite=Lax; Secure is enabled by default.

## Important limitations
- The app does not connect to DITO and cannot automatically verify incoming load. A typed reference number is not proof of payment.
- DITO regular load is mobile credit, not cash.
- The app does not connect to an MLBB supplier and cannot deliver diamonds automatically.
- The customer-facing page must clearly explain that orders remain Pending until manual load verification and that diamond delivery is not automatic.
- Do not accept customer payments until the receiving number is confirmed, a real small transfer is tested, a supplier and its costs are verified, and the refund policy is clear.
- Do not merge or deploy this branch to production until the changes have been reviewed and tested against a copy of the production database.

## Before release
1. Confirm SELLER_DITO is the intended receiving DITO number.
2. Confirm PHP 200 is the intended selling price and compare it with a verified supplier cost.
3. Test a legitimate regular-load transfer and verify actual receipt in the DITO account.
4. Verify duplicate-reference rejection and all admin status transitions.
5. Obtain approved supplier API credentials and documentation, then implement and test delivery separately.
6. Back up the production database and plan a safe migration before any deployment.
