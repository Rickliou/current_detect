import math
import time
from collections import deque
from smbus2 import SMBus

SHOW_UI = True
USE_A1_BIAS = False
WINDOW_SIZE = 200
RMS_SAMPLES = 200
START_THRESHOLD_V = 0.003

ADS1115_ADDR = 0x48
REG_CONVERSION = 0x00
REG_CONFIG = 0x01

# AIN0 single-ended, +/-4.096V, single-shot, 860 SPS
CONFIG_A0 = 0xC3E3
# AIN1 single-ended, +/-4.096V, single-shot, 860 SPS
CONFIG_A1 = 0xD3E3

bus = SMBus(1)


def read_ads1115(config_value):
    bus.write_i2c_block_data(
        ADS1115_ADDR,
        REG_CONFIG,
        [(config_value >> 8) & 0xFF, config_value & 0xFF],
    )
    time.sleep(0.002)
    data = bus.read_i2c_block_data(ADS1115_ADDR, REG_CONVERSION, 2)
    raw = (data[0] << 8) | data[1]
    if raw & 0x8000:
        raw -= 1 << 16
    return raw


def raw_to_voltage(raw):
    fs = 4.096
    return raw * fs / 32768.0


def read_signal_voltage():
    a0 = raw_to_voltage(read_ads1115(CONFIG_A0))
    if USE_A1_BIAS:
        a1 = raw_to_voltage(read_ads1115(CONFIG_A1))
        return a0 - a1, a1
    bias_voltage = 1.65
    return a0 - bias_voltage, bias_voltage


def sample_rms(sample_count=RMS_SAMPLES):
    values = []
    last_bias = 1.65
    for _ in range(sample_count):
        signal_v, last_bias = read_signal_voltage()
        values.append(signal_v)
        time.sleep(0.001)

    mean_sq = sum(x * x for x in values) / len(values)
    return math.sqrt(mean_sq), last_bias


def run_text_mode():
    while True:
        rms, bias = sample_rms()
        started = rms > START_THRESHOLD_V
        state = "ON" if started else "OFF"
        print(f"state={state} rms={rms:.4f}V bias={bias:.4f}V")
        time.sleep(0.2)


def run_ui_mode():
    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation

    history = deque([0.0] * WINDOW_SIZE, maxlen=WINDOW_SIZE)
    fig, ax = plt.subplots()
    line, = ax.plot(range(WINDOW_SIZE), list(history))
    ax.set_title("SCT-013-010 Real-Time Signal")
    ax.set_xlabel("Sample")
    ax.set_ylabel("Signal Voltage (V)")
    ax.set_xlim(0, WINDOW_SIZE - 1)
    ax.set_ylim(-0.05, 0.05)
    status_text = ax.text(0.02, 0.95, "", transform=ax.transAxes, va="top")

    def update(_frame):
        signal_v, bias = read_signal_voltage()
        history.append(signal_v)
        rms = math.sqrt(sum(x * x for x in history) / len(history))
        started = rms > START_THRESHOLD_V
        state = "ON" if started else "OFF"

        line.set_data(range(len(history)), list(history))
        status_text.set_text(
            f"state={state}  rms={rms:.4f}V  bias={bias:.4f}V"
        )
        return line, status_text

    anim = FuncAnimation(
        fig,
        update,
        interval=50,
        blit=False,
        cache_frame_data=False,
    )
    fig._anim = anim
    plt.show()
    return anim


if __name__ == "__main__":
    if SHOW_UI:
        run_ui_mode()
    else:
        run_text_mode()
