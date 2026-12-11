from database import fetchall, fetchone, execute

async def get_categories():
    return await fetchall("SELECT * FROM categories WHERE active=1 ORDER BY id")

async def get_products(category_id):
    return await fetchall(
        """SELECT p.*, c.name AS category_name FROM products p
        JOIN categories c ON c.id=p.category_id WHERE p.category_id=?
        ORDER BY p.id DESC""", (category_id,)
    )

async def get_product(product_id):
    return await fetchone(
        """SELECT p.*,c.name AS category_name FROM products p
        JOIN categories c ON c.id=p.category_id WHERE p.id=?""", (product_id,)
    )

async def add_product(category_id, title, photo, description, price):
    return await execute(
        "INSERT INTO products(category_id,title,photo_file_id,description,price) VALUES(?,?,?,?,?)",
        (category_id,title,photo,description,price)
    )
