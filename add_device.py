# add_device.py
import sqlite3

def register_new_device(device_id, description):
    conn = sqlite3.connect('koica-iot.db')
    cursor = conn.cursor()
    try:
        cursor.execute(
            'INSERT INTO devices (id, description, gw_id) VALUES (?, ?, ?)',
            (device_id, description, "gw_001")
        )
        conn.commit()
        print(f"✅ Berhasil mendaftarkan device baru: {device_id}")
    except sqlite3.IntegrityError:
        print(f"⚠️ Device dengan ID {device_id} sudah ada.")
    finally:
        conn.close()

if __name__ == "__main__":
    new_id = input("Masukkan ID device baru: ")
    new_desc = input("Masukkan deskripsi device: ")
    register_new_device(new_id, new_desc)