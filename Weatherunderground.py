import time
import glob
import datetime
import requests
from gpiozero import Button
import Adafruit_ADS1x15

# -----------------------------
# OPTIONS
# -----------------------------
PRINT_CONSOLE = True
UPLOAD_WU = True

# -----------------------------
# WEATHER UNDERGROUND SETTINGS
# -----------------------------
WU_ID = "IREYKJ15"
WU_KEY = "5FDMWAoL"
WU_URL = "https://weatherstation.wunderground.com/weatherstation/updateweatherstation.php"

# -----------------------------
# WIND DIRECTION (ADS1115)
# -----------------------------
adc = Adafruit_ADS1x15.ADS1115()
GAIN = 2/3

def read_wind_dir():
    total = 0
    for _ in range(10):
        total += adc.read_adc(0, gain=GAIN)
        time.sleep(0.2)

    v = round(total / 10)

    if v < 1250: return 'N'
    elif v < 2500: return 'NNA'
    elif v < 3750: return 'NA'
    elif v < 5000: return 'ANA'
    elif v < 6250: return 'A'
    elif v < 7500: return 'ASA'
    elif v < 8750: return 'SA'
    elif v < 10000: return 'SSA'
    elif v < 11250: return 'S'
    elif v < 12500: return 'SSV'
    elif v < 13750: return 'SV'
    elif v < 15000: return 'VSV'
    elif v < 16250: return 'V'
    elif v < 17500: return 'VNV'
    elif v < 18750: return 'NV'
    else: return 'NNV'

# -----------------------------
# WIND SPEED (10 sec sample)
# -----------------------------
wind_sensor = Button(5)
wind_count = 0

def spin():
    global wind_count
    wind_count += 1

wind_sensor.when_pressed = spin

time.sleep(10)
spins = wind_count

def calc_speed_ms(spins, interval):
    return round((spins * (2.25 / interval)) * 0.447, 1)

wind_ms = calc_speed_ms(spins, 10)

# -----------------------------
# TEMPERATURE (DS18B20)
# -----------------------------
def read_temp():
    devices = glob.glob("/sys/bus/w1/devices/28*")
    if not devices:
        return None

    device = devices[0] + "/w1_slave"

    with open(device, "r") as f:
        lines = f.readlines()

    while lines[0].strip()[-3:] != "YES":
        time.sleep(0.2)
        with open(device, "r") as f:
            lines = f.readlines()

    pos = lines[1].find("t=")
    if pos == -1:
        return None

    temp_string = lines[1][pos+2:]
    return round(float(temp_string) / 1000.0, 1)

temp_c = read_temp()

# -----------------------------
# CONVERSIONS
# -----------------------------
WINDDIR_DEG = {
    "N": 0, "NNA": 22.5, "NA": 45, "ANA": 67.5,
    "A": 90, "ASA": 112.5, "SA": 135, "SSA": 157.5,
    "S": 180, "SSV": 202.5, "SV": 225, "VSV": 247.5,
    "V": 270, "VNV": 292.5, "NV": 315, "NNV": 337.5,
}

def c_to_f(c):
    return (c * 9/5) + 32

def ms_to_mph(ms):
    return ms * 2.23694

vindatt = read_wind_dir()

timestamp = datetime.datetime.now().strftime("%d.%m.%Y %H:%M:%S")

if PRINT_CONSOLE:
    print(f"[{timestamp}] Vind: {vindatt}  Vindhraði: {wind_ms} m/s  Hiti: {temp_c}°C")

# -----------------------------
# SEND TO WU
# -----------------------------
if UPLOAD_WU and temp_c is not None:
    params = {
        "ID": WU_ID,
        "PASSWORD": WU_KEY,
        "dateutc": "now",
        "action": "updateraw",
        "softwaretype": "raspi-camweather",
        "winddir": int(WINDDIR_DEG[vindatt]),
        "windspeedmph": round(ms_to_mph(wind_ms), 1),
        "tempf": round(c_to_f(temp_c), 1),
    }

    try:
        r = requests.get(WU_URL, params=params, timeout=10)
        if PRINT_CONSOLE:
            print("WU svar:", r.text.strip())
    except Exception as e:
        if PRINT_CONSOLE:
            print("WU villa:", e)
