import os
import signal
import sys

assert sys.argv[1:] == ['--watch']
with open('pids', 'a') as log:
    print(os.getpid(), file=log)
print('{"state":"готов"}')
for index, command in enumerate(sys.stdin):
    assert command == 'refresh\n'
    if index:
        os.kill(os.getpid(), signal.SIGKILL)
    print('{"state":"обновлён"}')
