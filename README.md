---
title: Raspberry Pi 5 + ADS1115 + SCT-013-010 Guide
tags:
  - output
  - pending
  - hardware
  - raspberry-pi
  - ads1115
  - sct-013
status: draft
created: 2026-05-21
updated: 2026-05-21
source_type: user-query-draft
---

# Raspberry Pi 5 使用 ADS1115 讀取 SCT-013-010 指南

## 目的

這份 `guide.md` 整理一個可直接實作的方案：

- `Raspberry Pi 5`
- `ADS1115` 16-bit I2C ADC
- `YHDC SCT-013-010`

目標是讀取交流電流變化，並用程式判斷設備是否啟動，必要時可開啟即時視覺化 `UI`。

## 先講結論

`SCT-013-010` 是：

- `0-10A` input
- `0-1V` output
- 電壓輸出型
- 內建 sampling resistor

所以：

1. **不要再外接 burden resistor**
2. 接到 `ADS1115` 前仍然建議加 `1.65V` 偏壓
3. 如果只要判斷設備有沒有啟動，可用 `RMS` 門檻判定

## 最少元件

- `ADS1115` 模組 x 1
- `SCT-013-010` x 1
- `10 kΩ` 電阻 x 2
- `10 uF` 電容 x 1
- 跳線若干

## 最少接線

### Raspberry Pi 5 到 ADS1115

- `Pi 3.3V` -> `ADS1115 VDD`
- `Pi GND` -> `ADS1115 GND`
- `Pi GPIO2 / SDA` -> `ADS1115 SDA`
- `Pi GPIO3 / SCL` -> `ADS1115 SCL`
- `ADS1115 ADDR` -> `GND`  `0x48`

### 偏壓與感測器

- 兩顆 `10 kΩ` 串接在 `3.3V` 與 `GND` 之間
- 中點約為 `1.65V`
- `10 uF` 接在 `1.65V` 中點與 `GND` 之間
- `SCT-013-010` 一端接 `ADS1115 A0`
- `SCT-013-010` 另一端接 `1.65V` 中點

## 超簡單 ASCII 接線圖

### 保留 `10uF` 版

```text
Raspberry Pi 5                    ADS1115
--------------                    -------
3.3V  --------------------------> VDD
GND   --------------------------> GND
GPIO2 / SDA --------------------> SDA
GPIO3 / SCL --------------------> SCL

3.3V ----[10k]----+----[10k]---- GND
                  |
                  +---- SCT-013-010 wire 2
                  |
                 [10uF]
                  |
                 GND

SCT-013-010 wire 1 -------------> A0
```

### 省略 `10uF` 版

```text
Raspberry Pi 5                    ADS1115
--------------                    -------
3.3V  --------------------------> VDD
GND   --------------------------> GND
GPIO2 / SDA --------------------> SDA
GPIO3 / SCL --------------------> SCL

3.3V ----[10k]----+----[10k]---- GND
                  |
                  +---- SCT-013-010 wire 2

SCT-013-010 wire 1 -------------> A0
```

## `10uF` 可不可以省略

可以省略，但不建議。

- 沒有 `10uF` 時，偏壓點通常比較飄
- 可能仍可讀值，但波形較不穩
- 若只想快速測試，可以先省略
- 若要長時間穩定判斷 `ON/OFF`，建議保留

`50V 0.1uF` 可以接，但它比較像高頻去耦，**不能真正取代 `10uF`**。

## `A1` 要不要接

不是一定要接。

### 方式 1: 不接 `A1`

程式直接假設偏壓固定為：

- `1.65V`

這樣最簡單。

### 方式 2: 把偏壓中點接到 `A1`

如果你想量實際偏壓，可加一條線：

```text
1.65V midpoint ------------------> A1
SCT-013-010 wire 1 -------------> A0
```

然後程式用：

- `signal = A0 - A1`

這通常比直接假設 `1.650V` 更穩。

## 第二、第三通道怎麼接

`ADS1115` 有四個單端輸入：

- `A0`
- `A1`
- `A2`
- `A3`

### 建議配置

最實用的分法是：

- `A0` -> 第 1 組 `SCT-013-010`
- `A1` -> `1.65V` 偏壓中點
- `A2` -> 第 2 組 `SCT-013-010`
- `A3` -> 第 3 組 `SCT-013-010`

三顆感測器共用同一個偏壓中點。

### 多通道接線圖

```text
Raspberry Pi 5                    ADS1115
--------------                    -------
3.3V  --------------------------> VDD
GND   --------------------------> GND
GPIO2 / SDA --------------------> SDA
GPIO3 / SCL --------------------> SCL

3.3V ----[10k]----+----[10k]---- GND
                  |
                  +-----> A1  <- 偏壓監看
                  |
                 [10uF]
                  |
                 GND
                  |
                  +---- SCT #1 wire 2
                  +---- SCT #2 wire 2
                  +---- SCT #3 wire 2

SCT #1 wire 1 ------------------> A0
SCT #2 wire 1 ------------------> A2
SCT #3 wire 1 ------------------> A3
```

## Raspberry Pi 5 設定

先啟用 `I2C`：

```bash
sudo raspi-config
```

進入：

- `Interface Options`
- `I2C`
- 啟用

確認裝置：

```bash
i2cdetect -y 1
```

正常情況通常可看到：

- `0x48`

## `RMS` 是什麼

程式裡的 `rms` 是：

- 扣掉偏壓後的交流訊號 `RMS`
- 單位是 `V`
- 不是直接的安培值

概念是：

`rms = sqrt(mean(x^2))`

其中 `x` 是：

- `A0 - 1.65V`
- 或 `A0 - A1`

對 `SCT-013-010`，可先用近似換算：

`estimated_current_a = rms_voltage * 10`

例如：

- `0.10 V RMS` 約 `1 A`
- `0.50 V RMS` 約 `5 A`
- `1.00 V RMS` 約 `10 A`

## 單通道範例程式

這份程式支援：

- `SHOW_UI = False`：只在終端輸出
- `SHOW_UI = True`：顯示即時波形
- `USE_A1_BIAS = False`：用固定 `1.65V`
- `USE_A1_BIAS = True`：從 `A1` 讀偏壓

安裝套件：

```bash
uv add smbus2 matplotlib
```

```python
import math
import time
from collections import deque
from smbus2 import SMBus

SHOW_UI = True
USE_A1_BIAS = False
WINDOW_SIZE = 200
RMS_SAMPLES = 200
START_THRESHOLD_V = 0.03
Y_AXIS_LIMIT = 0.5

ADS1115_ADDR = 0x48
REG_CONVERSION = 0x00
REG_CONFIG = 0x01

CONFIG_A0 = 0xC3E3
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
    return raw * 4.096 / 32768.0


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
        current_a = rms * 10.0
        state = "ON" if rms > START_THRESHOLD_V else "OFF"
        print(
            f"state={state} rms={rms:.4f}V "
            f"current={current_a:.3f}A bias={bias:.4f}V"
        )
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
    ax.set_ylim(-Y_AXIS_LIMIT, Y_AXIS_LIMIT)
    status_text = ax.text(0.02, 0.95, "", transform=ax.transAxes, va="top")

    def update(_frame):
        signal_v, bias = read_signal_voltage()
        history.append(signal_v)
        rms = math.sqrt(sum(x * x for x in history) / len(history))
        current_a = rms * 10.0
        state = "ON" if rms > START_THRESHOLD_V else "OFF"
        line.set_data(range(len(history)), list(history))
        status_text.set_text(
            f"state={state}  rms={rms:.4f}V  "
            f"current={current_a:.3f}A  bias={bias:.4f}V"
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
```

## 多通道範例程式

這份範例假設：

- `A0` = 第 1 組感測器
- `A1` = 偏壓中點
- `A2` = 第 2 組感測器
- `A3` = 第 3 組感測器

```python
import math
import time
from smbus2 import SMBus

USE_A1_BIAS = True
RMS_SAMPLES = 200
START_THRESHOLD_V = 0.03

ADS1115_ADDR = 0x48
REG_CONVERSION = 0x00
REG_CONFIG = 0x01

CONFIG_A0 = 0xC3E3
CONFIG_A1 = 0xD3E3
CONFIG_A2 = 0xE3E3
CONFIG_A3 = 0xF3E3

SENSOR_CHANNELS = {
    "device_1": CONFIG_A0,
    "device_2": CONFIG_A2,
    "device_3": CONFIG_A3,
}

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
    return raw * 4.096 / 32768.0


def read_bias_voltage():
    if USE_A1_BIAS:
        return raw_to_voltage(read_ads1115(CONFIG_A1))
    return 1.65


def read_channel_signal(config_value, bias_voltage):
    channel_voltage = raw_to_voltage(read_ads1115(config_value))
    return channel_voltage - bias_voltage


def sample_channel_rms(config_value, sample_count=RMS_SAMPLES):
    values = []
    last_bias = 1.65
    for _ in range(sample_count):
        last_bias = read_bias_voltage()
        signal_v = read_channel_signal(config_value, last_bias)
        values.append(signal_v)
        time.sleep(0.001)

    mean_sq = sum(x * x for x in values) / len(values)
    return math.sqrt(mean_sq), last_bias


while True:
    results = []
    for name, config_value in SENSOR_CHANNELS.items():
        rms_v, bias_v = sample_channel_rms(config_value)
        current_a = rms_v * 10.0
        state = "ON" if rms_v > START_THRESHOLD_V else "OFF"
        results.append(
            f"{name}: {state} rms={rms_v:.4f}V current={current_a:.3f}A"
        )

    print(" | ".join(results) + f" | bias={bias_v:.4f}V")
    time.sleep(0.2)
```

## 常見問題

### `SHOW_UI = True` 出現動畫 warning

如果看到：

- `Animation was deleted without rendering anything`

通常代表 `FuncAnimation(...)` 沒有保留在變數裡。上面的範例已修正為：

- `anim = FuncAnimation(...)`
- `fig._anim = anim`

### 如何調整 `y` 軸 scale

改這個變數即可：

```python
Y_AXIS_LIMIT = 0.5
```

程式會套到：

```python
ax.set_ylim(-Y_AXIS_LIMIT, Y_AXIS_LIMIT)
```

### 如果只想判斷設備有沒有啟動

最簡單的做法是：

1. 算一小段時間窗內的 `RMS`
2. 和 `START_THRESHOLD_V` 比較
3. 超過門檻就視為 `ON`

## 參考來源

- [Texas Instruments ADS1115 product page and datasheet](https://www.ti.com/product/ADS1115?DCM=yes&ds_k=ADS1115+Datasheet)
- [Raspberry Pi GPIO and I2C documentation](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html)
- [YHDC SCT013 product page](https://en.yhdc.com/product/SCT013-401.html)
- [YHDC SCT013 series datasheet mirror](https://www.pe1abr.nl/home-server/pdf/SCT013_YHDC_Datasheet.pdf)
