-- Пункт 1 ТЗ: дополнительная таблица в БД PostgreSQL (продажи интернет-магазина).
-- Часть текстовых полей намеренно объявлена без NOT NULL, чтобы в данных могли
-- встречаться пропуски — их обрабатывает этап предобработки (пункт 2 ТЗ).

CREATE TABLE IF NOT EXISTS sales (
    order_id      integer PRIMARY KEY,
    order_date    date           NOT NULL,
    customer_name varchar(100),
    region        varchar(50)    NOT NULL,
    city          varchar(60),
    category      varchar(50)    NOT NULL,
    product       varchar(100)   NOT NULL,
    quantity      integer        NOT NULL,
    unit_price    numeric(10, 2) NOT NULL,
    discount      numeric(4, 2)  NOT NULL DEFAULT 0,
    total_amount  numeric(12, 2) NOT NULL,
    payment_type  varchar(30),
    status        varchar(20)    NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_sales_order_date ON sales (order_date);
CREATE INDEX IF NOT EXISTS idx_sales_category   ON sales (category);
CREATE INDEX IF NOT EXISTS idx_sales_region     ON sales (region);
