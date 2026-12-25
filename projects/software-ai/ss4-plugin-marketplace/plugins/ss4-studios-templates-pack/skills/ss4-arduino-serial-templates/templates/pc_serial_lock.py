# SS4 Studios Serial-to-PC Action Listener
import ctypes
import time
import serial

COM_PORT = "COM3"  # Update to match your Arduino COM port
BAUD_RATE = 9600

def listen_ss4_node():
    with serial.Serial(COM_PORT, BAUD_RATE, timeout=1) as ser:
        time.sleep(2)
        print(f"[SS4 Studios] Connected on {COM_PORT}")
        while True:
            msg = ser.readline().decode("utf-8", errors="ignore").strip()
            if msg == "SS4_TRIGGER_ACTION":
                print("[SS4 Studios] Hardware trigger received!")
                # Example: Lock Windows workstation
                ctypes.windll.user32.LockWorkStation()

if __name__ == "__main__":
    listen_ss4_node()
