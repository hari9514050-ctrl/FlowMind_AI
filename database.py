import os
import pymysql
from dotenv import load_dotenv

load_dotenv()

def get_db_connection():
    return pymysql.connect(
        host=os.getenv("MYSQL_PUBLIC_HOST"),
        port=int(os.getenv("MYSQL_PUBLIC_PORT", "3306")),
        user=os.getenv("MYSQLUSER"),
        password=os.getenv("MYSQLPASSWORD"),
        database=os.getenv("MYSQLDATABASE"),
        
        cursorclass=pymysql.cursors.DictCursor
    )
