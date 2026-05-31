import serial
import time

s = serial.Serial('COM5', 9600, timeout=2)
time.sleep(2)  # wait for Arduino to reset after connection

s.write(b'READY\n')
print("Sent READY to COM5")

response = s.readline().decode().strip()
print(f"COM5 response: {response}")

s.close()