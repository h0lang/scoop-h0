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
    assert run(command, "--version") == ["h0-grep 0.2.3"]
    assert run(command, "-Fn", "H0 smoke", str(log)) == ["2:H0 smoke match"]
    assert run(command, "-Eon", "[0-9]+", input_bytes=b"id=12 next=7\n") == ["1:12", "1:7"]
    assert run(command, "-Ew", "[^a]{0,2}", input_bytes=b" a\n") == [" a"]
    assert run(command, "-Eow", "[^a]{0,2}", input_bytes=b" a\n") == []
    assert run(command, "-Ewc", "[^a]{0,2}", input_bytes=b" a\n") == ["1"]
    assert run(command, "-Eo", "[]a]+", input_bytes=b"]aX]\n") == ["]a", "]"]
    assert run(command, "-Go", "[]a]*", input_bytes=b"a]b\n") == ["a]"]
    assert run(command, "-Eo", "[^]a]+", input_bytes=b"]ab cb\n") == ["b cb"]
    assert run(command, "-Eo", "[][:digit:]]+", input_bytes=b"]12x3\n") == ["]12", "3"]
    for pattern in ("[]", "[^]"):
        result = subprocess.run([str(command), "-E", pattern], input=b"]a\n",
                                capture_output=True, timeout=15)
        assert result.returncode == 2 and not result.stdout
        assert b"invalid regular expression" in result.stderr



def verify_md(command, folder):
    doc = folder / "document.md"
    markdown = b"\xef\xbb\xbf# H0 smoke\n\n**bold**\n"
    doc.write_bytes(markdown)
    expected = ["<h1>H0 smoke</h1>", "<p><strong>bold</strong></p>"]
    assert run(command, str(doc)) == expected
    assert run(command, input_bytes=markdown) == expected
    cap = 64 * 1024 * 1024
    prefix, suffix = b"# Start\n\n", b"\n\n# End\n"
    expected_html = b"<h1>Start</h1>\n<h1>End</h1>\n"
    capacity_file = folder / "capacity.md"
    for length in (cap, cap + 1):
        data = prefix + b" " * (length - len(prefix) - len(suffix)) + suffix
        assert len(data) == length
        capacity_file.write_bytes(data)
        for arguments, payload in (([], data), ([str(capacity_file)], None)):
            result = subprocess.run([str(command), *arguments], input=payload,
                                    capture_output=True, timeout=30)
            want = (0, expected_html) if length == cap else (2, b"")
            assert (result.returncode, result.stdout) == want, result
            if length == cap:
                assert result.stderr == b"", result
    print("h0-md 0.1.3 exact-cap stdin/file and oversize rejection passed", flush=True)


def verify_mcp(command):
    def require(condition, message):
        if not condition:
            raise AssertionError(message)

    requests = [
        {"id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05",
         "capabilities": {}, "clientInfo": {"name": "scoop-smoke", "version": "1.0"}}},
        {"method": "notifications/initialized"},
        {"id": 2, "method": "tools/list"},
        {"id": 3, "method": "tools/call", "params": {"name": "h0_base64", "arguments": {"input": "H0!"}}},
        {"jsonrpc": "1.0", "id": 4, "method": "tools/call", "params": {"name": "h0_base64", "arguments": {"input": "invalid envelope"}}},
        {"id": 5, "method": "ping"},
        {"id": 6, "method": None},
        {"id": 7, "method": "ping"},
        {"id": 8, "method": "tools/call", "params": {"name": "h0_base64", "arguments": {"input": "x" * 16385}}},
        {"id": 9, "method": "tools/call", "params": {"name": "h0_base64", "arguments": {"input": ""}}},
        {"id": 10, "method": "tools/call", "params": {"name": "h0_cabi_layout", "arguments": {"fields": "16"}}},
        {"id": 11, "method": "tools/call", "params": {"name": "h0_cabi_layout", "arguments": {"fields": "1,4,8,8"}}},
        {"id": 12, "method": "tools/call", "params": {"name": "h0_cabi_layout", "arguments": {"fields": "\v1"}}},
        {"id": 13, "method": "ping"},
        {"id": 14, "method": "tools/call", "params": {"name": "h0_cabi_layout", "arguments": {"fields": "1,,4"}}},
        {"id": 15, "method": "ping"},
        {"id": 16, "method": "tools/call", "params": {"name": "h0_cabi_layout", "arguments": {"fields": " 1 , 4,8 , 8 "}}},
        {"id": 17, "method": "tools/call", "params": {"name": "h0_cabi_layout", "arguments": {"fields": "1\f"}}},
        {"id": 18, "method": "ping"},
    ]
    rich = {"jsonrpc": "2.0", "id": 19, "method": "ping", "extra": [[] for _ in range(21000)]}
    rich_frame = json.dumps(rich, separators=(",", ":")).encode("utf-8")
    require(len(rich_frame) < 65536, "Token-rich fixture exceeds the frame limit before padding")
    rich_frame += b" " * (65536 - len(rich_frame))
    require(len(rich_frame) == 65536 and json.loads(rich_frame) == rich,
            "Token-rich fixture must be exact-limit valid JSON")
    frames = [json.dumps({"jsonrpc": "2.0", **r}).encode("utf-8") for r in requests]
    frames.extend([rich_frame, json.dumps({"jsonrpc": "2.0", "id": 20, "method": "ping"}).encode("utf-8")])
    frames.extend(json.dumps({"jsonrpc": "2.0", **request}).encode("utf-8") for request in [
        {"id": 21, "method": "tools/call", "params": {"name": "h0_base64_decode", "arguments": {"input": "SDAh"}}},
        {"id": 22, "method": "tools/call", "params": {"name": "h0_base64_decode", "arguments": {"input": "Zh=="}}},
        {"id": 23, "method": "ping"},
    ])
    responses = [json.loads(line) for line in run(command, input_bytes=b"\n".join(frames) + b"\n")]
    require([r["id"] for r in responses] == list(range(1, 24)), "MCP response IDs or notification silence differ")
    server = responses[0]["result"]["serverInfo"]
    require(server["name"] == "h0-mcp" and server["version"] == "0.1.11", "Installed MCP version differs")
    tools = responses[1]["result"]["tools"]
    require({tool["name"] for tool in tools} == {"h0_sha256", "h0_base64", "h0_base64_decode", "h0_merkle_root", "h0_cabi_layout"}, "Tool inventory differs")
    base64 = next(tool for tool in tools if tool["name"] == "h0_base64")
    require("16384" in base64["inputSchema"]["properties"]["input"]["description"], "Current input capacity description missing")
    require(responses[2]["result"]["content"][0]["text"] == "SDAh", "Base64 reference differs")
    for offset in [3, 5]:
        require(responses[offset]["error"]["code"] == -32600, "Invalid envelope did not return -32600")
    for offset in [4, 6]:
        require(responses[offset]["result"] == {}, "Ping recovery failed")
    require(responses[7]["error"]["code"] == -32602, "Capacity rejection differs")
    require(responses[8]["result"]["content"][0]["text"] == "", "Empty Base64 recovery failed")
    for offset in [9, 11, 13, 16]:
        require(responses[offset].get("error") == {"code": -32602, "message": "Expected widths 1,2,4,8"}, "Width syntax rejection differs")
        require("result" not in responses[offset], "Rejected width produced a layout")
    for offset in [10, 15]:
        require(responses[offset]["result"]["content"] == [{"type": "text", "text": "size=24 offsets=[0,4,8,16]"}], "Corrected C ABI layout differs")
    for offset in [12, 14, 17]:
        require(responses[offset].get("result") == {}, "Width-error ping recovery failed")
    require(responses[18] == {"jsonrpc": "2.0", "id": 19, "result": {}}, "Exact-limit token-rich valid frame failed")
    require(responses[19] == {"jsonrpc": "2.0", "id": 20, "result": {}}, "Token-rich frame recovery failed")
    require(responses[20]["result"]["content"] == [{"type": "text", "text": "H0!"}], "Base64 decode reference differs")
    require(responses[21].get("error") == {"code": -32602, "message": "Expected canonical standard Base64"}, "Noncanonical Base64 rejection differs")
    require("result" not in responses[21], "Rejected Base64 produced decoded text")
    require(responses[22] == {"jsonrpc": "2.0", "id": 23, "result": {}}, "Base64-error ping recovery failed")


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

                    def check_resp(words, expected, label):
                        encoded = [word.encode("ascii") for word in words]
                        payload = (b"*" + str(len(encoded)).encode() + b"\r\n" +
                                   b"".join(b"$" + str(len(word)).encode() + b"\r\n" + word + b"\r\n"
                                            for word in encoded))
                        connection.sendall(payload)
                        actual = [reply.readline() for _ in expected]
                        if actual != expected:
                            raise AssertionError(f"Redis {label}: expected {expected!r}, got {actual!r}")

                    check_resp(("HSET", "hash-smoke", "f1", "v1", "f2", "v2"), [b":2\r\n"], "HSET fields")
                    check_resp(("HGET", "hash-smoke", "f1"), [b"$2\r\n", b"v1\r\n"], "HGET value")
                    check_resp(("HLEN", "hash-smoke"), [b":2\r\n"], "HLEN")
                    check_resp(("SELECT", "1"), [b"+OK\r\n"], "SELECT DB1")
                    check_resp(("GET", "h0"), [b"$-1\r\n"], "DB1 isolation")
                    check_resp(("SELECT", "0"), [b"+OK\r\n"], "SELECT DB0")
                    check_resp(("GET", "h0"), [b"$2\r\n", b"ok\r\n"], "DB0 value retained")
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
        print("h0-grep 0.2.3 version, fixed-string, regex, whole-word and literal-bracket regressions passed", flush=True)
        assert run(exe("h0-jq"), "-nc", "[1,2,3,4] | add") == ["10"]
        assert run(exe("h0-jq"), "-c", "keys", input_bytes=b'{"z":1,"a":2}') == ['["a","z"]']
        assert run(exe("h0-jq"), "-c", "keys", input_bytes=b'[7,8]') == ['[0,1]']
        print("h0-jq JSON query and sorted object/array keys passed", flush=True)
        verify_md(exe("h0-md"), Path(folder))
        print("h0-md UTF-8 signature handling passed for file and stdin", flush=True)

    verify_mcp(exe("h0-mcp"))
    print("h0-mcp 0.1.11 initialization, discovery, input limits, envelope and C ABI syntax rejection, exact-65536 token-rich valid frame, Base64 decode, pad-bit rejection and recovery passed", flush=True)
    verify_redis(exe("h0-redis"))
    print("h0-redis loopback RESP2 commands passed", flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
