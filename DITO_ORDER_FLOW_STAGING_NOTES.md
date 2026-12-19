# Secure DITO order flow — staging branch only

This branch contains a safer draft of the order form and admin workflow. It is NOT deployed to the live Railway service.

## Changes
- The customer cannot submit an arbitrary amount. The server selects the price from the PRODUCT catalog in app.py.
- Currently only Weekly Diamond Pass is enabled at PHP 100, matching the previously created sample order. Confirm this selling price and supplier cost before accepting real orders.
- The customer must enter a DITO Share Load transaction/reference number.
- The same reference cannot be reused for a second order.
- New orders remain Pending. An admin must independently confirm that the regular DITO load actually arrived before changing Pending to Processing.
- Processing can become Completed only after the seller independently confirms actual supplier delivery.
- Basic CSRF tokens protect order submission, admin login, and admin status changes.
- Invalid Player ID and Server ID formats are rejected.

## Important limitations
- The app does not connect to DITO and cannot automatically verify incoming load. A reference number alone is not proof of payment.
- The app does not connect to an MLBB supplier and cannot deliver diamonds automatically.
- A seller must inspect the DITO account/app and supplier order separately. Never mark an order Processing or Completed based only on a customer screenshot or typed reference.
- Do not accept customer payments until the DITO number, current product price, supplier availability, refund policy, and complete order workflow have been tested.
- Do not merge or deploy this branch to production until the changes have been reviewed and tested against a copy of the production database.

## Before release
1. Confirm that SELLER_DITO is the intended receiving DITO number.
2. Confirm the PHP 100 Weekly Diamond Pass selling price and supplier cost.
3. Confirm that the customer can successfully send regular load to that number using the supported DITO method.
4. Test payment verification and duplicate-reference rejection using a small, legitimate transfer.
5. Obtain approved supplier API credentials and documentation, then implement and test delivery separately.
6. Back up the database before any production deployment.
