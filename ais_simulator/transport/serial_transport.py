import serial
import asyncio
import logging

logger = logging.getLogger(__name__)

class SerialTransport:
    """
    Transmits NMEA 0183 sentences over physical RS-232/RS-422 serial ports.
    Configured for standard AIS marine hardware: 38400 Baud, 8N1.
    """
    def __init__(self, port: str, baudrate: int = 38400):
        self.port = port
        self.baudrate = baudrate
        self._serial = None

    def connect(self) -> bool:
        """Opens the physical serial port."""
        try:
            self._serial = serial.Serial(
                port=self.port,
                baudrate=self.baudrate,
                bytesize=serial.EIGHTBITS,
                parity=serial.PARITY_NONE,
                stopbits=serial.STOPBITS_ONE,
                timeout=0
            )
            logger.info(f"Opened serial port {self.port} at {self.baudrate} baud.")
            return True
        except serial.SerialException as e:
            logger.error(f"Failed to open {self.port}: {e}")
            return False

    async def broadcast(self, sentence: str) -> None:
        """Sends an NMEA sentence out the copper wire."""
        if self._serial and self._serial.is_open:
            # NMEA hardware strictly requires \r\n (Carriage Return + Line Feed) at the end
            data = (sentence + "\r\n").encode('ascii')
            # We use asyncio.to_thread so the physical hardware writing 
            # doesn't freeze our simulation loop physics!
            await asyncio.to_thread(self._serial.write, data)

    def close(self) -> None:
        """Safely closes the serial port."""
        if self._serial and self._serial.is_open:
            self._serial.close()