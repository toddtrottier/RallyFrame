"""
Simple SPI SD card driver for MicroPython.

This is the stock `sdcard.py` driver from the MicroPython project,
slightly trimmed for this project. It lets us talk to the WWZMDiB
microSD breakout over SPI on boards like the Nano ESP32.
"""

from micropython import const


_CMD_TIMEOUT = const(100)

_R1_IDLE_STATE = const(1 << 0)
_R1_ILLEGAL_COMMAND = const(1 << 2)

_TOKEN_CMD25 = const(0xFC)
_TOKEN_STOP_TRAN = const(0xFD)
_TOKEN_DATA = const(0xFE)


class SDCard:
    def __init__(self, spi, cs, baudrate=1_000_000):
        self.spi = spi
        self.cs = cs
        self.cmdbuf = bytearray(6)
        self.dummybuf = bytearray(512)
        self.tokenbuf = bytearray(1)

        import time

        # Initialise CS pin.
        self.cs.init(self.cs.OUT, value=1)

        # Clock card at low speed to start with.
        self.spi.init(baudrate=baudrate, phase=0, polarity=0)

        # Send 80 dummy clocks with CS high.
        for _ in range(16):
            self.spi.write(b"\xff")

        # Go to idle state.
        if self.cmd(0, 0, 0x95) != _R1_IDLE_STATE:
            raise OSError("no SD card")

        # CMD8: Check voltage range.
        # When 'final' is non-zero, cmd() returns a bytearray where the first
        # byte is the R1 status, followed by the CMD8 response bytes.
        r = self.cmd(8, 0x01AA, 0x87, 4)
        if r[0] == _R1_IDLE_STATE:
            # Card supports CMD8, check echo pattern in the last byte.
            if r[4] != 0xAA:
                raise OSError("invalid CMD8 echo")

            attempts = 0
            # Wait for card to exit idle, logging responses for debugging.
            while True:
                # Some cards expect ACMD41 with arg=0 instead of HCS bit set.
                r55 = self.cmd(55, 0, 0x65)
                r41 = self.cmd(41, 0, 0x77)
                print("ACMD41 loop", attempts, "CMD55=", hex(r55), "ACMD41=", hex(r41))
                if r55 == 0 and r41 == 0:
                    break
                time.sleep_ms(50)
                attempts += 1
                if attempts > 100:
                    raise OSError("timeout waiting for card to exit idle")
            # Read OCR (CMD58).
            ocr = self.cmd(58, 0, 0xFD, 4)
            if (ocr[0] & 0x40) == 0:
                raise OSError("SDHC/SDXC not supported")
            self.cdv = 1
        else:
            # Older card (v1.x or MMC), initialise without CMD8.
            attempts = 0
            while self.cmd(55, 0, 0x65) != 0 or self.cmd(41, 0, 0xE5) != 0:
                time.sleep_ms(50)
                attempts += 1
                if attempts > 100:
                    raise OSError("SD init stuck (old card path)")
            self.cdv = 512

        # Set block length to 512 bytes.
        if self.cmd(16, 512, 0x15) != 0:
            raise OSError("can't set block size")

        # Switch to higher baudrate for data transfer.
        self.spi.init(baudrate=10_000_000, phase=0, polarity=0)

    def cmd(self, cmd, arg, crc, final=0):
        self.cs(0)

        buf = self.cmdbuf
        buf[0] = 0x40 | cmd
        buf[1] = (arg >> 24) & 0xFF
        buf[2] = (arg >> 16) & 0xFF
        buf[3] = (arg >> 8) & 0xFF
        buf[4] = arg & 0xFF
        buf[5] = crc
        self.spi.write(buf)

        for _ in range(_CMD_TIMEOUT):
            self.spi.readinto(self.tokenbuf, 0xFF)
            response = self.tokenbuf[0]
            if not (response & 0x80):
                if final:
                    return bytearray([response]) + self.spi.read(final, 0xFF)
                self.cs(1)
                self.spi.write(b"\xff")
                return response

        self.cs(1)
        self.spi.write(b"\xff")
        raise OSError("timeout waiting for response")

    def readinto(self, buf, sector):
        self.cs(0)
        if self.cmd(17, sector * self.cdv, 0xE1) != 0:
            self.cs(1)
            raise OSError("read sector failed")

        # Wait for data token.
        while True:
            self.spi.readinto(self.tokenbuf, 0xFF)
            if self.tokenbuf[0] == _TOKEN_DATA:
                break

        # Read data.
        self.spi.readinto(buf, 0xFF)
        # Discard CRC.
        self.spi.readinto(self.dummybuf, 0xFF)
        self.cs(1)
        self.spi.write(b"\xff")

    def write(self, buf, sector):
        self.cs(0)
        if self.cmd(24, sector * self.cdv, 0xFF) != 0:
            self.cs(1)
            raise OSError("write sector failed")

        # Send data token.
        self.tokenbuf[0] = _TOKEN_DATA
        self.spi.write(self.tokenbuf)
        # Write data.
        self.spi.write(buf)
        # Dummy CRC.
        self.spi.write(b"\xff\xff")
        # Check data response token.
        self.spi.readinto(self.tokenbuf, 0xFF)
        if (self.tokenbuf[0] & 0x1F) != 0x05:
            self.cs(1)
            raise OSError("write rejected")

        # Wait for write to finish.
        while True:
            self.spi.readinto(self.tokenbuf, 0xFF)
            if self.tokenbuf[0] == 0xFF:
                break

        self.cs(1)
        self.spi.write(b"\xff")

    def readblocks(self, block_num, buf):
        # buf is a bytearray multiple of 512
        for i in range(0, len(buf), 512):
            self.readinto(memoryview(buf)[i : i + 512], block_num)
            block_num += 1

    def writeblocks(self, block_num, buf):
        for i in range(0, len(buf), 512):
            self.write(memoryview(buf)[i : i + 512], block_num)
            block_num += 1

