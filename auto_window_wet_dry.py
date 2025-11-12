# auto_window_LCD_final.py
# KS5009 Smart Home: Steam sensor (ADC34), Window servo (IO5), LCD1602 (I2C)
# Behavior: "Storms a brewin!" when wet, "This drought is lasting forever" otherwise.

from machine import Pin, PWM, ADC, I2C
import time
from lcd_api import LcdApi
from i2c_lcd import I2cLcd

# ----- LCD Setup -----
I2C_ADDR = 0x27    # Try 0x3f if nothing shows
i2c = I2C(0, sda=Pin(21), scl=Pin(22), freq=100000)
lcd = I2cLcd(i2c, I2C_ADDR, 2, 16)

# ----- Servo Setup -----
servo = PWM(Pin(5), freq=50)

def _set_pulse_us(us):
    period_us = int(1_000_000 // servo.freq())
    us = max(500, min(2500, us))
    if hasattr(servo, "duty_ns"):
        servo.duty_ns(us * 1000)
    elif hasattr(servo, "duty_u16"):
        servo.duty_u16(int((us / period_us) * 65535))
    else:
        servo.duty(int((us / period_us) * 1023))

def set_angle(deg):
    deg = max(0, min(180, deg))
    pulse = int(500 + (deg / 180.0) * (2500 - 500))
    _set_pulse_us(pulse)

# ----- Steam Sensor -----
adc = ADC(Pin(34))
adc.atten(ADC.ATTN_11DB)
adc.width(ADC.WIDTH_12BIT)

def read_voltage_avg(n=8):
    total = 0
    for _ in range(n):
        total += adc.read()
        time.sleep_ms(3)
    raw = total / n
    return raw, raw / 4095.0 * 3.3

# ----- Constants -----
WET_VTH = 0.6
DRY_VTH = 0.4
OPEN_ANGLE = 120
CLOSE_ANGLE = 0
is_open = False
lcd_state = "DRY"  # track current display message

# ----- Startup -----
set_angle(CLOSE_ANGLE)
lcd.clear()
lcd.putstr("This drought is\nlasting forever")
print("System started: showing drought message")

while True:
    raw, v = read_voltage_avg()
    state = "WET" if v >= WET_VTH else ("DRY" if v <= DRY_VTH else "HOLD")
    print(f"ADC={raw:.0f}  V={v:.2f}  -> {state}")

    if state == "WET" and not is_open:
        print(">>> Opening window")
        lcd.clear()
        lcd.putstr("Storms a brewin!")
        for a in range(CLOSE_ANGLE, OPEN_ANGLE+1, 10):
            set_angle(a)
            time.sleep(0.05)
        is_open = True
        lcd_state = "WET"

    elif state == "DRY" and is_open:
        print(">>> Closing window")
        lcd.clear()
        lcd.putstr("This drought is\nlasting forever")
        for a in range(OPEN_ANGLE, CLOSE_ANGLE-1, -10):
            set_angle(a)
            time.sleep(0.05)
        is_open = False
        lcd_state = "DRY"

    # keep drought message refreshed in case of power blip
    if state == "DRY" and lcd_state != "DRY":
        lcd.clear()
        lcd.putstr("This drought is\nlasting forever")
        lcd_state = "DRY"

    time.sleep(0.2)
