# MLBB Top-Up Website

Flask starter with customer order creation, order-code checking, and an admin dashboard.

## Railway setup
1. Create a Railway project and deploy this GitHub repository.
2. Add a PostgreSQL database in Railway and attach its `DATABASE_URL` variable to the web service.
3. Add these service variables:
   - `SECRET_KEY`: a long random secret
   - `ADMIN_PASSWORD`: a strong password you choose
   - `GCASH_NAME`: seller's GCash account name (optional until ready)
   - `GCASH_NUMBER`: seller's GCash number (optional until ready)
   - `SELLER_DITO`: optional DITO number displayed as load-payment instructions
4. Deploy using `gunicorn app:app`.

GCash reference numbers entered by customers are stored with their orders and shown in the admin dashboard. Payment verification is manual: confirm the payment in your own GCash account before changing an order to Completed. This project does not connect to the GCash API or automatically collect/verify payments.

IMPORTANT: Never ask customers for their GCash MPIN or OTP. Never publish your admin password or secret key. DITO prepaid load is not cash.
