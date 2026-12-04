"""Exercise the five installed Windows commands with local fixtures."""
import json
from pathlib import Path
import queue
import socket
import subprocess
import sys
import tempfile
from threading import Thread


def run(command, *args, input_bytes=None):
    result = subprocess.run([str(command), *args], input=input_bytes,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            timeout=15, check=True)
    return result.stdout.decode("utf-8").splitlines()


def verify_grep(command, log):
    assert run(command, "--version") == ["h0-grep 0.2.1"]
    assert run(command, "-Fn", "H0 smoke", str(log)) == ["2:H0 smoke match"]
    assert run(command, "-Eon", "[0-9]+", input_bytes=b"id=12 next=7\n") == ["1:12", "1:7"]
    assert run(command, "-Ew", "[^a]{0,2}", input_bytes=b" a\n") == [" a"]
    assert run(command, "-Eow", "[^a]{0,2}", input_bytes=b" a\n") == []
    assert run(command, "-Ewc", "[^a]{0,2}", input_bytes=b" a\n") == ["1"]


def verify_mcp(command):
    requests = [
        {"id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05",
         "capabilities": {}, "clientInfo": {"name": "scoop-smoke", "version": "1.0"}}},
        {"method": "notifications/initialized"},
        {"id": 2, "method": "tools/list"},
        {"id": 3, "method": "tools/call", "params": {"name": "h0_base64", "arguments": {"input": "H0!"}}},
    ]
    payload = "".join(json.dumps({"jsonrpc": "2.0", **r}) + "\n" for r in requests)
    responses = [json.loads(line) for line in run(command, input_bytes=payload.encode("utf-8"))]
    assert [r["id"] for r in responses] == [1, 2, 3], responses
    assert responses[0]["result"]["serverInfo"]["name"] == "h0-mcp"
    names = {tool["name"] for tool in responses[1]["result"]["tools"]}
    assert names == {"h0_sha256", "h0_base64", "h0_merkle_root", "h0_cabi_layout"}
    assert responses[2]["result"]["content"][0]["text"] == "SDAh", responses[2]


def verify_redis(command):
    with tempfile.TemporaryFile() as errors:
        server = subprocess.Popen([str(command)], stdout=subprocess.PIPE, stderr=errors)
        try:
            ready = queue.Queue()
            Thread(target=lambda: ready.put(server.stdout.readline()), daemon=True).start()
            port = int(ready.get(timeout=12).strip())
            assert 0 < port < 65536
            with socket.create_connection(("127.0.0.1", port), timeout=5) as connection:
                with connection.makefile("rb") as reply:
                    connection.sendall(b"*1\r\n$4\r\nPING\r\n")
                    assert reply.readline() == b"+PONG\r\n"
                    connection.sendall(b"*3\r\n$3\r\nSET\r\n$2\r\nh0\r\n$2\r\nok\r\n")
                    assert reply.readline() == b"+OK\r\n"
                    connection.sendall(b"*2\r\n$3\r\nGET\r\n$2\r\nh0\r\n")
                    assert [reply.readline(), reply.readline()] == [b"$2\r\n", b"ok\r\n"]
        finally:
            if server.poll() is None:
                subprocess.run(["taskkill.exe", "/PID", str(server.pid), "/T", "/F"],
                               capture_output=True, timeout=10, check=False)
            server.wait(timeout=10)
            server.stdout.close()


def main(shims, scratch):
    def exe(name):
        return shims / (name + ".exe")

    with tempfile.TemporaryDirectory(prefix="h0 smoke ", dir=scratch) as folder:
        log = Path(folder) / "search.txt"
        log.write_bytes(b"first\nH0 smoke match\nlast\n")
        verify_grep(exe("h0-grep"), log)
        print("h0-grep version, fixed-string, regex and whole-word regressions passed", flush=True)
        assert run(exe("h0-jq"), "-nc", "[1,2,3,4] | add") == ["10"]
        assert run(exe("h0-jq"), "-c", "keys", input_bytes=b'{"z":1,"a":2}') == ['["a","z"]']
        assert run(exe("h0-jq"), "-c", "keys", input_bytes=b'[7,8]') == ['[0,1]']
        print("h0-jq JSON query and sorted object/array keys passed", flush=True)
        doc = Path(folder) / "document.md"
        markdown = b"\xef\xbb\xbf# H0 smoke\n\n**bold**\n"
        doc.write_bytes(markdown)
        expected = ["<h1>H0 smoke</h1>", "<p><strong>bold</strong></p>"]
        assert run(exe("h0-md"), str(doc)) == expected
        assert run(exe("h0-md"), input_bytes=markdown) == expected
        print("h0-md UTF-8 signature handling passed for file and stdin", flush=True)

    verify_mcp(exe("h0-mcp"))
    print("h0-mcp initialization, discovery, and tool call passed", flush=True)
    verify_redis(exe("h0-redis"))
    print("h0-redis loopback RESP2 commands passed", flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
