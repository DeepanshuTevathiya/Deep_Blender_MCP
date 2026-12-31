import json
import socket

HOST = "127.0.0.1"
PORT = 9876
TIMEOUT = 10.0

# Open connect to Blender, send command and listen to reply.
def send_command(command: str, params: dict | None=None) -> dict:
    payload = {"command": command, "params": params or {}}
    try:
        with socket.create_connection((HOST, PORT), timeout=TIMEOUT) as sock: #setup connect with ip of blender server.
            sock.sendall(json.dumps(payload).encode("utf-8"))

            chunks = []
            while True:
                chunk = sock.recv(65536)
                if not chunk:
                    break
                chunks.append(chunk)
    except ConnectionRefusedError:
        raise RuntimeError("Cannot connect to Blender. Make sure Blender is open and 'Start MCP Bridge' is running.")

    response = json.loads(b"".join(chunks).decode("utf-8"))

    if response.get("status") != "ok":
        raise RuntimeError(response.get("message", "Unknown error from Blender"))

    return response["result"]

if __name__ == "__main__":
    print("Scene before:", send_command("get_scene_info"))
    print("Created:", send_command("create_object", {"type": "cube", "name": "TestCube", "location": [3, 0, 2]}))
    print("Colored:", send_command("set_object_color", {"name": "TestCube", "color": [0.5, 0.2, 0.4, 0.3]}))