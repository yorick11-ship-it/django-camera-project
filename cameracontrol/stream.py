from flask import Flask, Response
import subprocess
import threading
import time

app = Flask(__name__)

latest_frame = None

def camera_thread():
    global latest_frame

    # Geoptimaliseerde instellingen voor telefoon + meerdere kijkers
    cmd = [
        "rpicam-vid",
        "-t", "0",
        "--codec", "mjpeg",
        "--quality", "30",      # hogere compressie → sneller op telefoon
        "--nopreview",
        "--width", "480",       # lagere resolutie → minder CPU op telefoon
        "--height", "360",
        "--framerate", "7",     # lagere FPS → vloeiender op telefoon
        "-o", "-"
    ]

    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)

    buffer = b""

    while True:
        chunk = p.stdout.read(4096)
        if not chunk:
            continue

        buffer += chunk

        start = buffer.find(b'\xff\xd8')   # JPEG start
        end = buffer.find(b'\xff\xd9')     # JPEG einde

        if start != -1 and end != -1 and end > start:
            latest_frame = buffer[start:end+2]
            buffer = buffer[end+2:]


@app.route('/video_feed')
def video_feed():
    def generate():
        while True:
            if latest_frame is not None:
                yield (
                    b"--frame\r\n"
                    b"Content-Type: image/jpeg\r\n\r\n" +
                    latest_frame +
                    b"\r\n"
                )
            time.sleep(0.05)  # CPU sparen

    return Response(generate(),
                    mimetype="multipart/x-mixed-replace; boundary=frame")


@app.route('/')
def index():
    return "<img src='/video_feed' style='width:100%;'>"


if __name__ == '__main__':
    t = threading.Thread(target=camera_thread, daemon=True)
    t.start()
    app.run(host='0.0.0.0', port=8000)
