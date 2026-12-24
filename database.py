import pymysql
import os

def get_db_connection():
    return pymysql.connect(
        host=os.getenv("DB_HOST", "localhost"),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        database="flowmind_ai",
        cursorclass=pymysql.cursors.DictCursor
    )