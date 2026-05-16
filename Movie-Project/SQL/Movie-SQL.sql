CREATE DATABASE movie_dw;

USE movie_dw;

CREATE TABLE dim_date (
    date_key INT PRIMARY KEY,
    full_date DATE,
    day INT,
    month INT,
    month_name VARCHAR(20),
    quarter INT,
    year INT
);

CREATE TABLE dim_Customer (
    customer_key INT PRIMARY KEY AUTO_INCREMENT,
    customer_id INT,
    full_name VARCHAR(70),
    email VARCHAR(70),
    city VARCHAR(30),
    country VARCHAR(50)
);

CREATE TABLE dim_Film (
    film_key INT PRIMARY KEY AUTO_INCREMENT,
    film_id INT,
    title VARCHAR(255),
    category VARCHAR(40),
    language VARCHAR(40),
    rental_rate DECIMAL(5,2)
);

CREATE TABLE dim_Store (
    store_key INT PRIMARY KEY AUTO_INCREMENT,
    store_id INT,
    city VARCHAR(30),
    country VARCHAR(30)
);

CREATE TABLE dim_staff (
    staff_key INT PRIMARY KEY AUTO_INCREMENT,
    staff_id INT,
    full_name VARCHAR(100),
    store_id INT
);

CREATE TABLE fact_Rental (
    rental_key INT PRIMARY KEY AUTO_INCREMENT,
    
    date_key INT,
    customer_key INT,
    film_key INT,
    store_key INT,

    rental_count INT,
    rental_amount DECIMAL(10,2),
    rental_duration INT,
    late_return_count INT,

    FOREIGN KEY (date_key) REFERENCES dim_date(date_key),
    FOREIGN KEY (customer_key) REFERENCES dim_customer(customer_key),
    FOREIGN KEY (film_key) REFERENCES dim_film(film_key),
    FOREIGN KEY (store_key) REFERENCES dim_store(store_key)
);

CREATE TABLE fact_payment (
    payment_key INT PRIMARY KEY AUTO_INCREMENT,

    date_key INT,
    customer_key INT,
    store_key INT,
    staff_key INT,

    payment_amount DECIMAL(10,2),
    payment_count INT,

    FOREIGN KEY (date_key) REFERENCES dim_date(date_key),
    FOREIGN KEY (customer_key) REFERENCES dim_customer(customer_key),
    FOREIGN KEY (store_key) REFERENCES dim_store(store_key)
);


SELECT * FROM dim_store;

SELECT * FROM dim_film;

SELECT * FROM dim_customer;

SELECT * FROM dim_staff;

SELECT * FROM dim_date;

SELECT * FROM fact_rental;

SELECT * FROM fact_payment;