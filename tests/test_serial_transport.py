import pytest
from unittest.mock import MagicMock, patch
from ais_simulator.transport.serial_transport import SerialTransport

@pytest.fixture
def mock_serial():
    # This creates a fake physical serial port for our tests
    with patch("ais_simulator.transport.serial_transport.serial.Serial") as mock:
        yield mock

def test_serial_connect_success(mock_serial):
    transport = SerialTransport(port="COM3", baudrate=38400)
    success = transport.connect()
    
    assert success is True
    # Verify we configured the hardware to exactly 38400 8N1
    mock_serial.assert_called_once_with(
        port="COM3",
        baudrate=38400,
        bytesize=8,
        parity='N',
        stopbits=1,
        timeout=0
    )

def test_serial_connect_failure(mock_serial):
    import serial
    mock_serial.side_effect = serial.SerialException("Port already in use")
    
    transport = SerialTransport(port="COM3")
    success = transport.connect()
    
    assert success is False

@pytest.mark.anyio
async def test_serial_broadcast(mock_serial):
    transport = SerialTransport(port="COM3")
    transport.connect()
    
    mock_instance = mock_serial.return_value
    mock_instance.is_open = True
    
    test_sentence = "!AIVDO,1,1,,A,13M@bwPP00PD>hRMDH@jNOvP0000,0*07"
    await transport.broadcast(test_sentence)
    
    # Verify the \r\n was attached properly before sending
    expected_data = (test_sentence + "\r\n").encode('ascii')
    mock_instance.write.assert_called_once_with(expected_data)

def test_serial_close(mock_serial):
    transport = SerialTransport(port="COM3")
    transport.connect()
    
    mock_instance = mock_serial.return_value
    mock_instance.is_open = True
    
    transport.close()
    mock_instance.close.assert_called_once()