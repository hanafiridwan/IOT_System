# gateway.py (Versi Opsi 2)
import paho.mqtt.client as mqtt
import time
import sqlite3
from datetime import datetime

BROKER_URL = "broker.emqx.io"
PORT = 1883
TOPIC_GTD = "koica-iot-x72391-GTD" 
TOPIC_DTG = "koica-iot-x72391-DTG" 
TOPIC_GTS = "koica-iot-x72391-GTS" 
TOPIC_SYNC = "koica-iot-x72391-SYNC" # Ditambahkan untuk mendengarkan update DB

# --- Fungsi Mengupdate DB Lokal dari Server ---
def update_local_db(devices_string):
    device_ids = devices_string.split(",")
    conn = sqlite3.connect('gateway.db')
    cursor = conn.cursor()
    
    # Hapus daftar lama agar sinkron total dengan Master DB
    cursor.execute('DELETE FROM devices')
    
    for d_id in device_ids:
        if d_id:  # Pastikan tidak string kosong
            cursor.execute('INSERT OR IGNORE INTO devices (id, description) VALUES (?, ?)', (d_id, "Synced from Server"))
            
    conn.commit()
    conn.close()
    print(f"📥 [DB Update] Database lokal berhasil diperbarui. Daftar Device Sah: {device_ids}")

def is_device_authenticated(device_id):
    conn = sqlite3.connect('gateway.db')
    cursor = conn.cursor()
    cursor.execute('SELECT 1 FROM devices WHERE id = ?', (device_id,))
    result = cursor.fetchone()
    conn.close()
    return result is not None

def save_to_pending_data(device_id, temp, hum, lux, noise):
    timestamp = datetime.now().isoformat()
    conn = sqlite3.connect('gateway.db')
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO pending_data (device_id, temp, hum, lux, noise, timestamp)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (device_id, temp, hum, lux, noise, timestamp))
    conn.commit()
    conn.close()

def check_and_process_average(device_id, client):
    conn = sqlite3.connect('gateway.db')
    cursor = conn.cursor()
    cursor.execute('SELECT COUNT(*) FROM pending_data WHERE device_id = ?', (device_id,))
    count = cursor.fetchone()[0]
    
    if count >= 5:
        cursor.execute('''
            SELECT AVG(temp), AVG(hum), AVG(lux), AVG(noise) 
            FROM pending_data WHERE device_id = ?
        ''', (device_id,))
        avg_temp, avg_hum, avg_lux, avg_noise = cursor.fetchone()
        
        avg_msg = f"{device_id};{avg_temp};{avg_hum};{avg_lux};{avg_noise}"
        client.publish(TOPIC_GTS, avg_msg)
        print(f"🚀 [Forward] Mengirim data rata-rata ke server: {avg_msg}")
        
        cursor.execute('DELETE FROM pending_data WHERE device_id = ?', (device_id,))
        conn.commit()
    conn.close()

def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print("Gateway Connected to MQTT Broker!")
        client.subscribe(TOPIC_DTG)
        client.subscribe(TOPIC_SYNC)  # WAJIB: Subscribe ke topik sync dari server
        print(f"Subscribed to {TOPIC_DTG} and {TOPIC_SYNC}")
    else:
        print("Failed to connect, return code", rc)

def on_message(client, userdata, message):
    # PILAH PESAN BERDASARKAN TOPIK
    if message.topic == TOPIC_SYNC:
        payload_str = message.payload.decode()
        data_split = payload_str.split(";")
        if data_split[0] == "DB_UPDATE":
            update_local_db(data_split[1])
            
    elif message.topic == TOPIC_DTG:
        msg = message.payload.decode()
        msg_decoded = msg.split(";")
        device_id = msg_decoded[0]
        temp = float(msg_decoded[1])
        hum = float(msg_decoded[2])
        lux = float(msg_decoded[3])
        noise = float(msg_decoded[4])

        # 1. GW Check local DB (Langkah nomor 2 di gambar Option 2)
        if is_device_authenticated(device_id):
            # found? ok, forward (Simpan dulu ke pending lalu kirim jika sudah 5)
            save_to_pending_data(device_id, temp, hum, lux, noise)
            check_and_process_average(device_id, client)
        else:
            # not found? deny / ignore (Sesuai gambar Option 2)
            print(f"❌ [Deny/Ignore] Perangkat '{device_id}' ilegal! Data diabaikan oleh Gateway.")

client = mqtt.Client()
client.on_connect = on_connect
client.on_message = on_message
client.connect(BROKER_URL, PORT)
client.loop_start()

try:
    while True:
        msg = "CMD;SEND_DATA"
        client.publish(TOPIC_GTD, msg)
        time.sleep(5)
except KeyboardInterrupt:
    print("Disconnecting Gateway...")

client.loop_stop()
client.disconnect()