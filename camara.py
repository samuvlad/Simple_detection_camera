import cv2
import time
import os
from datetime import datetime
import subprocess
from concurrent.futures import ThreadPoolExecutor

# ===========================
# Configuración y Parámetros
# ===========================
from config import RTSP_STREAM

DURATION = 10
RELOJ_REGION = (0, 0, 605, 50)
UMBRAL_DETECCION = 5000
REDUCCION_RESOLUCION = 0.5
MAX_HILOS = 2  # Reducido para evitar saturar la CPU de la Raspberry

TMP_DIR = "/home/samuel/Documents/camara/tmp"
VIDEOS_DIR = "/home/samuel/Documents/camara/videos"
os.makedirs(TMP_DIR, exist_ok=True)
os.makedirs(VIDEOS_DIR, exist_ok=True)

executor = ThreadPoolExecutor(max_workers=MAX_HILOS)

def comprimir_y_mover(raw_path):
    base_name = os.path.basename(raw_path)
    # Nombre final sin el prefijo "g_" y con "c_"
    final_name = base_name.replace("raw_", "video_")
    final_path = os.path.join(VIDEOS_DIR, final_name)
    
    try:
        print(f"🗜 Comprimiendo {raw_path}...")
        # FFmpeg repara el archivo si OpenCV lo dejó mal cerrado
        subprocess.run([
            "ffmpeg", "-y", "-i", raw_path,
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "28",
            "-pix_fmt", "yuv420p", # Asegura compatibilidad con reproductores web/Drive
            final_path
        ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)

        os.remove(raw_path)
        print(f"✔ Finalizado y movido a: {final_path}")
    except Exception as e:
        print(f"❌ Error en FFmpeg: {e}")

def detectar_movimiento_y_grabar():
    cap = cv2.VideoCapture(RTSP_STREAM)
    if not cap.isOpened(): return

    # Variables de control
    movemento = False
    inicio = None
    out = None
    
    # Leer frames iniciales
    ret, frame1_orig = cap.read()
    if not ret: return
    
    frame1 = cv2.resize(frame1_orig, None, fx=REDUCCION_RESOLUCION, fy=REDUCCION_RESOLUCION)

    print("🟢 Monitorizando...")

    while cap.isOpened():
        ret, frame2_orig = cap.read()
        if not ret: break

        frame2 = cv2.resize(frame2_orig, None, fx=REDUCCION_RESOLUCION, fy=REDUCCION_RESOLUCION)
        
        # Lógica de detección simplificada
        diff = cv2.absdiff(frame1, frame2)
        gray = cv2.cvtColor(diff, cv2.COLOR_BGR2GRAY)
        
        # Máscara para el reloj
        x, y, w, h = [int(v * REDUCCION_RESOLUCION) for v in RELOJ_REGION]
        gray[y:y+h, x:x+w] = 0
        
        _, th = cv2.threshold(gray, 25, 255, cv2.THRESH_BINARY)
        if cv2.countNonZero(th) > UMBRAL_DETECCION:
            if not movemento:
                movemento = True
                inicio = time.time()
                ts = datetime.now().strftime("%d-%m-%Y__%H-%M-%S")
                video_path = os.path.join(TMP_DIR, f"raw_{ts}.mp4")
                fourcc = cv2.VideoWriter_fourcc(*'mp4v')
                out = cv2.VideoWriter(video_path, fourcc, 20.0, (frame1_orig.shape[1], frame1_orig.shape[0]))
            else:
                inicio = time.time() # Reset de tiempo mientras haya movimiento

        if movemento and out:
            out.write(frame2_orig)
            # Si pasan DURATION segundos sin movimiento detectado
            if time.time() - inicio > DURATION:
                out.release()
                executor.submit(comprimir_y_mover, video_path)
                movemento = False
                out = None

        frame1 = frame2
        frame1_orig = frame2_orig

    cap.release()

if __name__ == "__main__":
    detectar_movimiento_y_grabar()
