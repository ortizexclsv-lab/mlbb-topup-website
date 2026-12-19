# MLBB Top-Up Website

Flask starter with customer order creation, order-code checking, and an admin dashboard.

## Railway setup
1. Create a Railway project and deploy this GitHub repository.
2. Add a PostgreSQL database in Railway and attach its `DATABASE_URL` variable to the web service.
3. Add these service variables:
   - `SECRET_KEY`: a long random secret
   - `ADMIN_PASSWORD`: a strong password you choose
   - `SELLER_DITO`: optional DITO number displayed as load-payment instructions
4. Deploy using `gunicorn app:app`.

IMPORTANT: DITO prepaid load is not cash and this starter does not automatically receive or verify payments. Confirm each payment manually before marking an order Completed. Never publish your admin password. Use a real payment provider if you need automatic cash payments.
