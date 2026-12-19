# MLBB Top-Up Website

Flask starter with customer order creation, order-code checking, and an admin dashboard.

## Railway setup
1. Create a Railway project and deploy this GitHub repository.
2. Add a PostgreSQL database in Railway and attach its `DATABASE_URL` variable to the web service.
3. Add these service variables:
   - `SECRET_KEY`: a long random secret
   - `ADMIN_PASSWORD`: a strong password you choose
   - `SELLER_DITO`: your DITO SIM number for customer payment instructions
4. Deploy using `gunicorn app:app`.

Customers can enter a DITO load transaction/reference number with an order. The admin dashboard displays it for manual verification. This website does not connect to DITO or automatically transfer, receive, or verify load. Confirm the supported DITO load-transfer method and verify receipt in your DITO account before marking an order as Completed.

IMPORTANT: Never ask customers for their DITO account password or OTP. Never publish your admin password or secret key.
