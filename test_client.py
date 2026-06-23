import socket

s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
s.connect(('127.0.0.1', 10110))
print('Connected. Receiving AIS sentences:')
print('-' * 50)
data = b''
for i in range(20):
    data += s.recv(1024)
    while b'\n' in data:
        line, data = data.split(b'\n', 1)
        print(line.decode('ascii').strip())
s.close()