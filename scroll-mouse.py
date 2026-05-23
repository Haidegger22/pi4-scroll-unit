#!/usr/bin/env python3
"""
M5Stack Scroll Unit -> virtual mouse on Pi4/labwc
Spin wheel -> scroll | Short press -> left click | Hold >=0.5s -> right click
"""
import fcntl, os, time, struct
from evdev import UInput, ecodes as e

I2C_SLAVE = 0x0703
ADDR = 0x40
HOLD_MS = 500


class ScrollMouse:
    def __init__(self):
        self.fd = os.open('/dev/i2c-1', os.O_RDWR)
        fcntl.ioctl(self.fd, I2C_SLAVE, ADDR)
        self._led_state = (0, 0, 0)

        self.ui = UInput({
            e.EV_KEY: [e.BTN_LEFT, e.BTN_RIGHT, e.BTN_MIDDLE],
            e.EV_REL: [e.REL_X, e.REL_Y, e.REL_WHEEL, e.REL_HWHEEL],
        }, name="M5Scroll", vendor=0x1220, product=0x9999)

        print("[Scroll] Ready: scroll | tap=left | hold=right")

    def i2c_read(self, reg, n):
        os.write(self.fd, bytes([reg]))
        time.sleep(0.003)
        return os.read(self.fd, n)

    def i2c_write(self, reg, data):
        if isinstance(data, int): data = [data]
        os.write(self.fd, bytes([reg] + list(data)))
        time.sleep(0.003)

    def read_inc_encoder(self):
        try:
            data = self.i2c_read(0x50, 4)
            val = struct.unpack('<i', data)[0]
            return val if abs(val) < 100 else 0  # filter garbage
        except:
            return 0

    def read_button(self):
        try:
            data = self.i2c_read(0x20, 1)
            return data[0] == 0x00
        except:
            return False

    def set_led(self, r, g, b):
        try:
            self._led_state = (r, g, b)
            # Special band format for WS2812C: proshivka reads [0, g, r, b]
            # where r maps to GREEN, g maps to RED, b maps to BLUE
            self.i2c_write(0x30, [0, g, r, b])
        except: pass

    def scroll(self, steps):
        if steps == 0: return
        self.ui.write(e.EV_REL, e.REL_WHEEL, steps)
        self.ui.syn()
        # Cyan flash on scroll
        prev = self._led_state
        self.set_led(255, 0, 255)
        time.sleep(0.03)
        self.set_led(*prev)

    def emit_click(self, btn_code):
        self.ui.write(e.EV_KEY, btn_code, 1)
        self.ui.syn()
        time.sleep(0.04)
        self.ui.write(e.EV_KEY, btn_code, 0)
        self.ui.syn()
        self.ui.write(e.EV_REL, e.REL_X, 0)
        self.ui.write(e.EV_REL, e.REL_Y, 0)
        self.ui.syn()

    def run(self):
        self.set_led(0, 50, 0); time.sleep(0.15)
        self.set_led(0, 0, 50); time.sleep(0.15)
        self.set_led(0, 0, 0)

        last_btn = False
        press_start = 0
        fired = False
        last_enc = time.time()

        while True:
            try:
                now = time.time()
                if now - last_enc > 0.03:
                    inc = self.read_inc_encoder()
                    if inc: self.scroll(inc)
                    last_enc = now

                btn = self.read_button()

                if btn and not last_btn:
                    press_start = now
                    fired = False

                elif btn and not fired and (now - press_start) >= HOLD_MS / 1000:
                    # Hold: right click + green LED
                    self.emit_click(e.BTN_RIGHT)
                    self.set_led(50, 0, 0)
                    fired = True

                elif not btn and last_btn:
                    self.set_led(0, 0, 0)
                    if not fired:
                        # Short press: left click + red LED blink
                        self.set_led(0, 50, 0)
                        self.emit_click(e.BTN_LEFT)
                        time.sleep(0.1)
                        self.set_led(0, 0, 0)

                last_btn = btn
                time.sleep(0.005)

            except KeyboardInterrupt: break
            except OSError: time.sleep(1)

    def cleanup(self):
        self.set_led(0, 0, 0)
        self.ui.close()
        os.close(self.fd)


if __name__ == "__main__":
    sm = ScrollMouse()
    try: sm.run()
    finally: sm.cleanup()
