import pandas as pd
from sqlalchemy import create_engine, text

oltp_username = 'root'
oltp_password = '12345678'
oltp_host = '127.0.0.1'
oltp_port = 3306
oltp_database = 'movie'

dw_username = 'root'
dw_password = '12345678'
dw_host = '127.0.0.1'
dw_port = 3306
dw_database = 'movie_dw'

engine_oltp = create_engine(
    f"mysql+mysqlconnector://{oltp_username}:{oltp_password}@{oltp_host}:{oltp_port}/{oltp_database}"
)

engine_dw = create_engine(
    f"mysql+mysqlconnector://{dw_username}:{dw_password}@{dw_host}:{dw_port}/{dw_database}"
)

print("Database connection successfully.")

with engine_dw.begin() as conn:
    conn.execute(text("SET FOREIGN_KEY_CHECKS = 0;"))
    conn.execute(text("TRUNCATE TABLE fact_rental;"))
    conn.execute(text("TRUNCATE TABLE fact_payment;"))
    conn.execute(text("TRUNCATE TABLE dim_date;"))
    conn.execute(text("TRUNCATE TABLE dim_customer;"))
    conn.execute(text("TRUNCATE TABLE dim_film;"))
    conn.execute(text("TRUNCATE TABLE dim_store;"))
    conn.execute(text("TRUNCATE TABLE dim_staff;"))
    conn.execute(text("SET FOREIGN_KEY_CHECKS = 1;"))

print("DW data cleaned successfully.")





rental = pd.read_sql("SELECT * FROM rental", engine_oltp)
payment = pd.read_sql("SELECT * FROM payment", engine_oltp)
inventory = pd.read_sql("SELECT inventory_id, film_id, store_id FROM inventory", engine_oltp)

customer = pd.read_sql("""
SELECT 
    c.customer_id,
    c.first_name,
    c.last_name,
    c.email,
    ci.city,
    co.country
FROM customer c
JOIN address a ON c.address_id = a.address_id
JOIN city ci ON a.city_id = ci.city_id
JOIN country co ON ci.country_id = co.country_id;
""", engine_oltp)

film = pd.read_sql("""
SELECT 
    f.film_id,
    f.title,
    c.name AS category,
    l.name AS language,
    f.rental_rate,
    f.rental_duration AS expected_rental_duration
FROM film f
JOIN film_category fc ON f.film_id = fc.film_id
JOIN category c ON fc.category_id = c.category_id
JOIN language l ON f.language_id = l.language_id;
""", engine_oltp)

store = pd.read_sql("""
SELECT 
    s.store_id,
    ci.city,
    co.country
FROM store s
JOIN address a ON s.address_id = a.address_id
JOIN city ci ON a.city_id = ci.city_id
JOIN country co ON ci.country_id = co.country_id;
""", engine_oltp)

staff = pd.read_sql("""
SELECT 
    staff_id,
    first_name,
    last_name,
    store_id
FROM staff;
""", engine_oltp)

print("Extract process completed successfully.")


rental["rental_date"] = pd.to_datetime(rental["rental_date"])
rental["return_date"] = pd.to_datetime(rental["return_date"])
payment["payment_date"] = pd.to_datetime(payment["payment_date"])


all_dates = pd.concat([
    rental["rental_date"],
    rental["return_date"],
    payment["payment_date"]
]).dropna()

all_dates = pd.to_datetime(all_dates).dt.date

dim_date = pd.DataFrame()
dim_date["full_date"] = pd.to_datetime(all_dates).dt.date
dim_date["date_key"] = pd.to_datetime(dim_date["full_date"]).dt.strftime("%Y%m%d").astype(int)
dim_date["day"] = pd.to_datetime(dim_date["full_date"]).dt.day
dim_date["month"] = pd.to_datetime(dim_date["full_date"]).dt.month
dim_date["month_name"] = pd.to_datetime(dim_date["full_date"]).dt.month_name()
dim_date["quarter"] = pd.to_datetime(dim_date["full_date"]).dt.quarter
dim_date["year"] = pd.to_datetime(dim_date["full_date"]).dt.year
dim_date = dim_date.drop_duplicates(subset=["date_key"])


customer["full_name"] = customer["first_name"] + " " + customer["last_name"]

dim_customer = customer[[
    "customer_id",
    "full_name",
    "email",
    "city",
    "country"
]]


dim_film = film[[
    "film_id",
    "title",
    "category",
    "language",
    "rental_rate"
]]


dim_store = store[[
    "store_id",
    "city",
    "country"
]]


staff["full_name"] = staff["first_name"] + " " + staff["last_name"]

dim_staff = staff[[
    "staff_id",
    "full_name",
    "store_id"
]]




fact_rental_s = rental.merge(
    inventory,
    on="inventory_id",
    how="left"
)

fact_rental_s = fact_rental_s.merge(
    film[["film_id", "rental_rate", "expected_rental_duration"]],
    on="film_id",
    how="left"
)

fact_rental_s["date_key"] = fact_rental_s["rental_date"].dt.strftime("%Y%m%d").astype(int)
fact_rental_s["rental_count"] = 1
fact_rental_s["rental_amount"] = fact_rental_s["rental_rate"]

fact_rental_s["rental_duration"] = (
    fact_rental_s["return_date"] - fact_rental_s["rental_date"]
).dt.days

fact_rental_s["late_return_count"] = (
    fact_rental_s["rental_duration"] > fact_rental_s["expected_rental_duration"]
).astype(int)


fact_payment_s = payment.merge(
    staff[["staff_id", "store_id"]],
    on="staff_id",
    how="left"
)

fact_payment_s["date_key"] = fact_payment_s["payment_date"].dt.strftime("%Y%m%d").astype(int)
fact_payment_s["payment_amount"] = fact_payment_s["amount"]
fact_payment_s["payment_count"] = 1

print("Transform process completed successfully.")


dim_date.to_sql("dim_date", engine_dw, if_exists="append", index=False)


dim_customer.to_sql("dim_customer", engine_dw, if_exists="append", index=False)


dim_film.to_sql("dim_film", engine_dw, if_exists="append", index=False)

dim_store.to_sql("dim_store", engine_dw, if_exists="append", index=False)


dim_staff.to_sql("dim_staff", engine_dw, if_exists="append", index=False)


dw_customer = pd.read_sql("SELECT customer_key, customer_id FROM dim_customer", engine_dw)
dw_film = pd.read_sql("SELECT film_key, film_id FROM dim_film", engine_dw)
dw_store = pd.read_sql("SELECT store_key, store_id FROM dim_store", engine_dw)
dw_staff = pd.read_sql("SELECT staff_key, staff_id FROM dim_staff", engine_dw)


fact_rental = fact_rental_s.merge(dw_customer, on="customer_id", how="left")
fact_rental = fact_rental.merge(dw_film, on="film_id", how="left")
fact_rental = fact_rental.merge(dw_store, on="store_id", how="left")

fact_rental_f = fact_rental[[
    "date_key",
    "customer_key",
    "film_key",
    "store_key",
    "rental_count",
    "rental_amount",
    "rental_duration",
    "late_return_count"
]]

fact_payment = fact_payment_s.merge(dw_customer, on="customer_id", how="left")
fact_payment = fact_payment.merge(dw_store, on="store_id", how="left")
fact_payment = fact_payment.merge(dw_staff, on="staff_id", how="left")

fact_payment_f = fact_payment[[
    "date_key",
    "customer_key",
    "store_key",
    "staff_key",
    "payment_amount",
    "payment_count"
]]


fact_rental_f.to_sql("fact_rental", engine_dw, if_exists="append", index=False)

fact_payment_f.to_sql("fact_payment", engine_dw, if_exists="append", index=False)

print("load is Completed successfully.")
print("ETL COMPLETED SUCCESSFULLY.")