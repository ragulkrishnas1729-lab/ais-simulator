import logging
import psycopg2
from datetime import datetime

logger = logging.getLogger(__name__)

class DatabaseLogger:
    def __init__(self):
        # The exact credentials from your docker-compose.yml
        self.conn_str = "dbname='ais_history' user='vts_admin' password='supersecretpassword' host='127.0.0.1' port='5432'"
        self.conn = None

    def connect(self):
        """Establish connection and build the tables if they don't exist."""
        try:
            self.conn = psycopg2.connect(self.conn_str)
            self.create_tables()
            logger.info("Successfully wired Python to PostgreSQL Database!")
            return True
        except Exception as e:
            logger.error(f"Database connection failed: {e}")
            return False

    def create_tables(self):
        """Create the permanent history table."""
        if not self.conn:
            return
        cursor = self.conn.cursor()
        
        # SQL Command to build our tracking table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS ship_movements (
                id SERIAL PRIMARY KEY,
                timestamp TIMESTAMP NOT NULL,
                mmsi BIGINT NOT NULL,
                vessel_name VARCHAR(100),
                lat DOUBLE PRECISION,
                lon DOUBLE PRECISION,
                sog REAL,
                cog REAL,
                heading INTEGER
            );
        """)
        self.conn.commit()
        cursor.close()

    def log_vessels(self, vessels):
        """Take the live vessels list and save their current GPS coordinates."""
        if not self.conn:
            return
        
        cursor = self.conn.cursor()
        now = datetime.utcnow()
        
        # The SQL blueprint for injecting data
        insert_query = """
            INSERT INTO ship_movements (timestamp, mmsi, vessel_name, lat, lon, sog, cog, heading)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """
        
        # Loop through every ship and log its exact state
        for v in vessels:
            cursor.execute(insert_query, (now, v.mmsi, v.vessel_name, v.lat, v.lon, v.sog, v.cog, v.heading))
            
        self.conn.commit()
        cursor.close()