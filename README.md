# Pi4 + M5Stack Scroll Unit (U186)

M5Stack Scroll Unit (U186, STM32F030 + EC10E encoder) как виртуальная мышь на Raspberry Pi 4 под Wayland/labwc.

## Возможности

- **Прокрутка колёсика** → колесо мыши (wheel up/down)
- **Короткое нажатие** → левый клик
- **Долгое нажатие (≥0.5с)** → правый клик
- **LED-индикация**: голубой (скролл), красный (левый клик), зелёный (правый)
- **Автозапуск** через systemd

## Железо

| Scroll Unit | Pi4 GPIO | Пин | Цвет провода |
|-------------|----------|-----|-------------|
| **VCC (5V)** | **5V** (вместе с кулером) | **Пин 4** | Красный |
| **GND** | **GND** | **Пин 9** | Чёрный |
| **SDA** | **GPIO 2 (I2C SDA)** | **Пин 3** | Жёлтый |
| **SCL** | **GPIO 3 (I2C SCL)** | **Пин 5** | Белый |

Характеристики:
- Чип: STM32F030F4P6 (Cortex-M0)
- I2C адрес: **0x40**
- Энкодер: EC10E, 12 импульсов на оборот
- LED: WS2812C (RGB)
- Размер: 32×24×18.9 мм

## Установка

```bash
# 1. Копируем скрипт
sudo cp scroll-mouse.py /home/pi/scroll-mouse.py
sudo chmod +x /home/pi/scroll-mouse.py

# 2. Установка зависимостей
sudo apt install -y python3-evdev

# 3. Права на I2C и uinput
sudo usermod -a -G i2c,input pi
sudo chmod 666 /dev/uinput

# 4. Systemd автозапуск
sudo cp scroll-mouse.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now scroll-mouse.service

# 5. Проверка
sudo systemctl status scroll-mouse.service
```

## I2C протокол (расшифрован из прошивки STM32)

| Регистр | Чтение | Запись | Описание |
|---------|--------|--------|----------|
| `0x10` | 4 байта | — | Абсолютное значение энкодера (int32) |
| `0x20` | 1 байт | — | Кнопка: 0x00=нажата, 0x01=отпущена |
| `0x30` | — | 4 байта | LED цвет: [0, g, r, b] (WS2812C, порядок BRG) |
| `0x40` | — | 1 байт | Сброс энкодера (1=сбросить) |
| `0x50` | 4 байта | — | Инкрементальный энкодер (сброс после чтения) |
| `0xFE` | 1 байт | — | Версия прошивки |
| `0xFF` | 1 байт | — | Текущий I2C адрес |

**Важно:** STM32F030 требует I2C repeated start (не STOP между write регистра и read данными).
smbus на Pi4 не поддерживает repeated start → нужно использовать прямой `/dev/i2c`.

## Диагностика

```bash
# Видит ли Pi4 Scroll Unit
sudo i2cdetect -y 1   # должно быть устройство на 0x40

# Тест кнопки (нажать кнопку на Scroll)
sudo python3 -c "
import fcntl, os
fd=os.open('/dev/i2c-1',os.O_RDWR)
fcntl.ioctl(fd,0x0703,0x40)
os.write(fd,bytes([0x20]))
print('Button:',os.read(fd,1)[0])  # 0=нажата
"

# Тест энкодера (покрутить колесо)
sudo python3 -c "
import fcntl,os,struct
fd=os.open('/dev/i2c-1',os.O_RDWR)
fcntl.ioctl(fd,0x0703,0x40)
os.write(fd,bytes([0x50]))
val=struct.unpack('<i',os.read(fd,4))[0]
print('Encoder inc:',val)
"
```

## Стек

- Raspberry Pi 4 (8GB), Debian 13 (trixie)
- Wayland (labwc 0.9.2+)
- Python 3 + evdev (uinput)
- Прямой I2C через `/dev/i2c-1`

## Ссылки

- M5Stack Scroll Unit docs: https://docs.m5stack.com/en/unit/UNIT-Scroll
- GitHub M5Unit-Scroll: https://github.com/m5stack/M5Unit-Scroll
- Прошивка STM32: https://github.com/m5stack/M5Unit-Scroll-Internal-FW
