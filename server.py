# server.py (Versi Opsi 2)
import paho.mqtt.client as mqtt
import sqlite3
import uuid
import time
import threading  # Tambahan untuk menjalankan fungsi berkala
from datetime import datetime

BROKER_URL = "broker.emqx.io"
PORT = 1883
TOPIC_GTS = "koica-iot-x72391-GTS"  # Gateway -> Server (Data rata-rata)
TOPIC_SYNC = "koica-iot-x72391-SYNC" # Server -> Gateway (Sync DB berkala)

# --- Fungsi Mengambil Semua Device Terdaftar ---
def get_all_registered_devices():
    conn = sqlite3.connect('koica-iot.db')
    cursor = conn.cursor()
    cursor.execute('SELECT id FROM devices')
    devices = [row[0] for row in cursor.fetchall()]
    conn.close()
    return devices

# --- Fungsi Sinkronisasi Berkala (Sesuai Gambar: Per 1 Min) ---
def periodic_sync_worker(client):
    while True:
        # Untuk testing, kamu bisa ganti jadi 10 atau 20 detik agar tidak kelamaan nunggu
        time.sleep(60) 
        try:
            devices = get_all_registered_devices()
            # Gabungkan id device menjadi string dipisah koma, contoh: "node_D1109,node_D1110"
            payload = "DB_UPDATE;" + ",".join(devices)
            client.publish(TOPIC_SYNC, payload)
            print(f"🔄 [Sync Sent] Mengirim pembaruan DB ke Gateway: {devices}")
        except Exception as e:
            print(f"❌ Gagal melakukan sinkronisasi: {e}")

def save_device_data(device_id, temp, hum, lux, noise):
    msg_id = uuid.uuid4().hex
    timestamp = datetime.now().isoformat()
    conn = sqlite3.connect('koica-iot.db')
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO device_data (id, device_id, temp, hum, lux, noise, timestamp)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (msg_id, device_id, temp, hum, lux, noise, timestamp))
    conn.commit()
    conn.close()

def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print("Server Connected to MQTT Broker!")
        client.subscribe(TOPIC_GTS)
    else:
        print("Failed to connect, return code", rc)

def on_message(client, userdata, message):
    msg = message.payload.decode()
    print(f"Received from Gateway: {msg}")
    msg_decoded = msg.split(";")
    device_id = msg_decoded[0]
    temp = float(msg_decoded[1])
    hum = float(msg_decoded[2])
    lux = float(msg_decoded[3])
    noise = float(msg_decoded[4])

    # Sesuai opsi 2, server langsung simpan karena gateway sudah memfilter di depan
    save_device_data(device_id, temp, hum, lux, noise)
    print(f"✅ Data dari {device_id} berhasil disimpan ke Master DB.")

client = mqtt.Client()
client.on_connect = on_connect
client.on_message = on_message
client.connect(BROKER_URL, PORT)
client.loop_start()

# Jalankan fungsi sync berkala di latar belakang (Background Thread)
sync_thread = threading.Thread(target=periodic_sync_worker, args=(client,), daemon=True)
sync_thread.start()

try:
    while True:
        pass
except KeyboardInterrupt:
    print("Disconnecting Server...")

client.loop_stop()
client.disconnect()