import sqlite3

GW_DB_NAME = 'gateway.db'

def init_gateway_db():
    conn = sqlite3.connect(GW_DB_NAME)
    cur = conn.cursor()

    # 1. Tabel devices (untuk Autentikasi lokal di Gateway)
    cur.execute('''
        CREATE TABLE IF NOT EXISTS devices (
            id TEXT PRIMARY KEY,
            description TEXT
        )
    ''')

    # 2. Tabel pending_data (sesuai gambar papan tulis)
    cur.execute('''
        CREATE TABLE IF NOT EXISTS pending_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            device_id TEXT,
            temp REAL,
            hum REAL,
            lux REAL,
            noise REAL,
            timestamp TEXT
        )
    ''')

    # Contoh data awal untuk testing (ceritanya hasil sync dari Master DB)
    devices = [
        {"id": "node_D1109", "description": "cloud-big data classroom"},
        {"id": "node_D1110", "description": "smart factory classroom"},
    ]

    for device in devices:
        cur.execute('''
            INSERT INTO devices (id, description)
            VALUES (?, ?)
            ON CONFLICT(id) DO NOTHING
        ''', (device["id"], device["description"]))
        
    conn.commit()
    conn.close()
    print("Database Gateway berhasil diinisialisasi!")

if __name__ == "__main__":
    init_gateway_db()