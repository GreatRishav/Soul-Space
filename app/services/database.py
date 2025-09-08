# app/services/database.py

import mysql.connector
import logging
import traceback
from flask import g, current_app

def get_db():
    """Returns a new database connection or a reusable one from the app context."""
    if 'db' not in g:
        try:
            g.db = mysql.connector.connect(
                host=current_app.config['MYSQL_HOST'],
                user=current_app.config['MYSQL_USER'],
                password=current_app.config['MYSQL_PASSWORD'],
                database=current_app.config['MYSQL_DB']
            )
            logging.info("New database connection established.")
        except mysql.connector.Error as err:
            logging.error(f"Database connection failed: {err}")
            g.db = None
            raise
    return g.db

def close_db(e=None):
    """Closes the database connection at the end of the request."""
    db = g.pop('db', None)
    if db is not None and db.is_connected():
        db.close()
        logging.info("Database connection closed.")

def execute_query(query, params=None, fetch_one=False, commit=False):
    """A utility function to safely execute a database query."""
    connection = get_db()
    if not connection:
        logging.error("Cannot execute query, no database connection.")
        return None

    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute(query, params)
        if commit:
            connection.commit()
            return cursor.lastrowid
        if fetch_one:
            return cursor.fetchone()
        return cursor.fetchall()
    except Exception as e:
        logging.error(f"Error executing query: {e}")
        traceback.print_exc()
        connection.rollback()  # Rollback on error
        return None
    finally:
        cursor.close()