import mysql.connector
from Config import DatabaseName,config

def drop_n_create(db_name):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    cur.execute("SET NAMES utf8mb4;") 
    cur.execute(f'DROP DATABASE IF EXISTS {db_name};')
    cur.execute(f'CREATE DATABASE IF NOT EXISTS {db_name};')
    conn.commit()
    cur.close()
    conn.close()
    print(f'database {db_name} created')


def create_table_customer():
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    cur.execute("SET NAMES utf8mb4;")  
    cur.execute("""
        CREATE TABLE IF NOT EXISTS Customer (
            `id`            BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
            `first_name`    VARCHAR(100) NOT NULL,
            `last_name`     VARCHAR(100) NOT NULL,
            `username`      VARCHAR(20) UNIQUE NOT NULL,
            `phone`         VARCHAR(13),
            `password`      VARCHAR(100) NOT NULL,
            `role`          VARCHAR(20) DEFAULT 'customer',
            `date`          DATETIME DEFAULT CURRENT_TIMESTAMP,
            `last_update`   TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
        )CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
    """)
    conn.commit()
    cur.close()
    conn.close()
    print("Table 'Customer' created successfully.")


def insert_customer_and_get_id(data):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    cur.execute("SET NAMES utf8mb4;")
    SQL_QUERY = """
        INSERT INTO Customer (first_name, last_name, username, phone,password, role)
        VALUES (%s, %s, %s, %s, %s,%s);
    """
    cur.execute(SQL_QUERY, data)
    conn.commit()
    cur.execute("SELECT LAST_INSERT_ID();")
    customer_id = cur.fetchone()[0]
    cur.close()
    conn.close()
    return customer_id

def create_table_restaurant():
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    cur.execute("SET NAMES utf8mb4;")
    cur.execute("""
        CREATE TABLE Restaurant (
            `id`            INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
            `name`          VARCHAR(100) NOT NULL,
            `phone`         VARCHAR(13),
            `password`      VARCHAR(100) NOT NULL,
            `city`          VARCHAR(50) NOT NULL,           
            `address`       VARCHAR(500),
            `description`   VARCHAR(500),
            `photo_path`    VARCHAR(300),
            `role`          VARCHAR(20) DEFAULT 'restaurant',
            `date`          DATETIME DEFAULT CURRENT_TIMESTAMP,
            `last_update`   TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
        )CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
    """)
    conn.commit()
    cur.close()
    conn.close()
    print("Table RESTAURANT created with city column.")

def create_table_food():
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    cur.execute("SET NAMES utf8mb4;")
    cur.execute("""
        CREATE TABLE Food (
            `id`            INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
            `res_id`        INT UNSIGNED NOT NULL,
            `cat_id`   INT UNSIGNED,
            FOREIGN KEY (res_id) REFERENCES restaurant(id),
            FOREIGN KEY (cat_id) REFERENCES category(id),
            `name`          VARCHAR(100) NOT NULL,
            `price`         DOUBLE NOT NULL,
            `description`   VARCHAR(500),
            `photo_path`    VARCHAR(300),
            `date`          DATETIME DEFAULT CURRENT_TIMESTAMP,
            `last_update`   TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
        )CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
    """)
    conn.commit()
    cur.close()
    conn.close()
    print("Table FOOD created with category_id.")

def create_table_category():
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    cur.execute("SET NAMES utf8mb4;")
    cur.execute("""
        CREATE TABLE Category(
            `id`            int unsigned auto_increment primary key,
            `name`          varchar(100) not null unique,
            `date`          datetime default current_timestamp,
            `last_update`   timestamp default current_timestamp on update current_timestamp
        )CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
    """)
    conn.commit()
    cur.close()
    conn.close()
    print('Table CATEGORY created.')


def create_table_location():
    conn = mysql.connector.connect(**config)
    cur=conn.cursor()
    cur.execute("SET NAMES utf8mb4;")
    cur.execute("""
    CREATE TABLE Location (
        `id`            BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
        `customer_id`   BIGINT UNSIGNED NOT NULL,
        FOREIGN KEY (`customer_id`) REFERENCES Customer(`id`),
        `name`          VARCHAR(100) NOT NULL,
        `city`          VARCHAR(50) NOT NULL,
        `address`       VARCHAR(500),
        `date`          DATETIME DEFAULT CURRENT_TIMESTAMP,
        `last_update`   TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
    )CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
""")
    conn.commit()
    cur.close()
    conn.close()
    print(f'Table LOCATION created.')

def create_table_rating():
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    cur.execute("SET NAMES utf8mb4;")
    cur.execute("""
        CREATE TABLE Rating(
            `id`            int unsigned auto_increment primary key,
            `res_id`        int unsigned,
            foreign key (res_id) references Restaurant(id),
            `food_id`       int unsigned,
            foreign key (food_id) references Food(id),
            `customer_id`   bigint unsigned,
            foreign key (customer_id) references Customer(id),
            `score`         double not null,
            `comment`       varchar(500),
            `date`          datetime default current_timestamp,
            `last_update`   timestamp default current_timestamp on update current_timestamp
        )CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
    """)
    conn.commit()
    cur.close()
    conn.close()
    print("Table RATING created with food_id.")

def create_table_order():
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    cur.execute("SET NAMES utf8mb4;")
    cur.execute("""
    CREATE TABLE `Order` (
        `id`              INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
        `customer_id`     BIGINT UNSIGNED NOT NULL,
        FOREIGN KEY (customer_id) REFERENCES Customer(id),
        `loc_id`          BIGINT UNSIGNED NOT NULL,
        FOREIGN KEY (loc_id) REFERENCES Location(id),
        `res_id`          INT UNSIGNED,
        FOREIGN KEY (res_id) REFERENCES Restaurant(id),
        `total_price`     DOUBLE NOT NULL,
        `status`          VARCHAR(50) NOT NULL,
        `date`            DATETIME DEFAULT CURRENT_TIMESTAMP,
        `last_update`     TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
    )CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
""")
    conn.commit()
    cur.close()
    conn.close()
    print("Table ORDER created with restaurant_id.")

def create_table_order_details():
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    cur.execute("SET NAMES utf8mb4;")
    cur.execute("""
        CREATE TABLE IF NOT EXISTS Order_details (
            `id`           INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
            `order_id`     INT UNSIGNED NOT NULL,
            FOREIGN KEY (`order_id`) REFERENCES `Order`(`id`),
            `food_id`      INT UNSIGNED NOT NULL,
            FOREIGN KEY (`food_id`) REFERENCES Food(`id`),
            `unit_price`   DOUBLE NOT NULL,
            `inv`          INT NOT NULL,
            `date`         DATETIME DEFAULT CURRENT_TIMESTAMP,
            `last_update`  TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
        )CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
    """)
    conn.commit()
    cur.close()
    conn.close()
    print("Table ORDER_DETAILS created.")


def create_table_delivery_person():
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    cur.execute("SET NAMES utf8mb4;")
    cur.execute("""
        CREATE TABLE Delivery_person (
            `id`           INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
            `first_name`   VARCHAR(100) NOT NULL,
            `last_name`    VARCHAR(100) NOT NULL,
            `phone`        VARCHAR(13),
            `city`         VARCHAR(50) NOT NULL,
            `status`       VARCHAR(50) NOT NULL,
            `date`         DATETIME DEFAULT CURRENT_TIMESTAMP,
            `last_update`  TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
        )CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
    """)
    conn.commit()
    cur.close()
    conn.close()
    print("Table Delivery Person created with status as VARCHAR.")



def create_table_delivery():
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    cur.execute("SET NAMES utf8mb4;")
    cur.execute("""
        CREATE TABLE Delivery (
            `id`              INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
            `order_id`        INT UNSIGNED NOT NULL,
            `dp_id`           INT UNSIGNED NOT NULL,
            `status`          ENUM('assigned','delivering','delivered','canceled') DEFAULT 'assigned',
            `arrive_at`       VARCHAR(50),
            `date`            DATETIME DEFAULT CURRENT_TIMESTAMP,
            `last_update`     TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
            CONSTRAINT fk_order FOREIGN KEY (`order_id`) REFERENCES `order`(`id`),
            CONSTRAINT fk_dp FOREIGN KEY (`dp_id`) REFERENCES `delivery_person`(`id`)
        )CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
    """)
    conn.commit()
    cur.close()
    conn.close()
    print("Table Delivery created.")


def create_table_cart():
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    cur.execute("SET NAMES utf8mb4;")
    cur.execute("""
        CREATE TABLE Cart (
            `id`            INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
            `customer_id`   BIGINT UNSIGNED NOT NULL,
            FOREIGN KEY (customer_id) REFERENCES Customer(id),
            `food_id`       INT UNSIGNED NOT NULL,
            FOREIGN KEY (food_id) REFERENCES Food(id),
            `quantity`      INT UNSIGNED NOT NULL DEFAULT 1,
            `unit_price`    DOUBLE NOT NULL,
            `date`          DATETIME DEFAULT CURRENT_TIMESTAMP,
            `last_update`   TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
            UNIQUE(customer_id, food_id)
        )CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
    """)
    conn.commit()
    cur.close()
    conn.close()
    print("Table Cart created. ")

def create_table_res_cat():
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    cur.execute("SET NAMES utf8mb4;")
    cur.execute("""
        CREATE TABLE Res_Cat (
            `id`            INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
            `res_id`        INT UNSIGNED NOT NULL,
            `cat_id`        INT UNSIGNED NOT NULL,
            FOREIGN KEY (res_id) REFERENCES Restaurant(id),
            FOREIGN KEY (cat_id) REFERENCES Category(id),
            UNIQUE(res_id, cat_id),
            `date`          DATETIME DEFAULT CURRENT_TIMESTAMP,
            `last_update`   TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
        )CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
    """)
    conn.commit()
    cur.close()
    conn.close()
    print("Table RESTAURANT_CATEGORY created.")


if __name__=="__main__":
    drop_n_create(DatabaseName)
    create_table_customer()
    create_table_restaurant()
    create_table_category()
    create_table_res_cat() 
    create_table_food()
    create_table_location()
    create_table_order()
    create_table_order_details()
    create_table_delivery_person()
    create_table_delivery()
    create_table_rating()
    create_table_cart()

