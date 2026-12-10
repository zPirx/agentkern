"""A large pty write arrives whole, to a quiet child and to one that echoes everything back."""
import time

from agentkern import proc

PAYLOAD = "".join("line %05d %s\n" % (i, "x" * 60) for i in range(160))


def test_write_to_a_quiet_child_arrives_whole(tmp_path):
    out = tmp_path / "out.txt"
    s = proc.ProcSession("cat > " + str(out))
    try:
        assert s.write(PAYLOAD) == len(PAYLOAD.encode())
        s.write("\x04")
        deadline = time.time() + 5
        while s.alive and time.time() < deadline:
            time.sleep(0.05)
        assert out.stat().st_size == len(PAYLOAD.encode())
    finally:
        s.kill()


def test_write_to_an_echoing_child_does_not_stop_short():
    s = proc.ProcSession("cat")
    try:
        assert s.write(PAYLOAD * 4) == len(PAYLOAD.encode()) * 4
    finally:
        s.kill()
