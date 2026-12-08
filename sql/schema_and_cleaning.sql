CREATE DATABASE sales_analysis
    DEFAULT CHARACTER SET utf8mb4;

USE sales_analysis;



# orders テーブル
# プラットフォームの注文番号をそのまま主キーにすると、楽天と Amazon で同じ番号がぶつかることがある。
# なので、自動で増える order_id を別に用意して、それを主キーにした。
# 顧客IDは取れないプラットフォームもあるので、空でもいいことにした。
CREATE TABLE orders (
                        order_id BIGINT AUTO_INCREMENT PRIMARY KEY,
                        platform_order_id VARCHAR(50) NOT NULL,
                        customer_id VARCHAR(50),
                        order_date DATETIME NOT NULL,
                        platform VARCHAR(30) NOT NULL,
                        order_status VARCHAR(30) NOT NULL,

# この2つの組み合わせは重複禁止。つまり「楽天＋1001」と「Amazon＋1001」は別物として扱われる。
                        UNIQUE (platform, platform_order_id),

# CHECK は入れる前のチェック。条件に合わない値は、データベースが弾いてエラーにする。
                        CHECK (order_status IN (
                                                'completed',
                                                'processing',
                                                'cancelled',
                                                'refunded'
                            ))
);


# products テーブル（コストは Excel に手で入れたものなので、入れるときにチェックが要る）
# DECIMAL(12,2) は、全部で12桁まで、小数点以下は2桁まで。
CREATE TABLE products (
                          product_id VARCHAR(50) PRIMARY KEY,
                          product_name VARCHAR(200) NOT NULL,
                          category VARCHAR(100) NOT NULL,
                          purchase_cost DECIMAL(12,2) NOT NULL,

                          CHECK (purchase_cost >= 0)
);

# order_items テーブル（中間表。他の2つの表の主キーを、外キーとして持っている）
CREATE TABLE order_items (
                             item_id BIGINT AUTO_INCREMENT PRIMARY KEY,
                             order_id BIGINT NOT NULL,
                             product_id VARCHAR(50) NOT NULL,
                             platform_sku VARCHAR(100) NOT NULL,
                             quantity INT NOT NULL,
                             unit_price DECIMAL(12,2) NOT NULL,

                             FOREIGN KEY (order_id)
                                 REFERENCES orders(order_id),

                             FOREIGN KEY (product_id)
                                 REFERENCES products(product_id),

                             CHECK (quantity > 0),
                             CHECK (unit_price >= 0)
);

USE sales_analysis;

SHOW TABLES;

DESCRIBE orders;
DESCRIBE products;
DESCRIBE order_items;
