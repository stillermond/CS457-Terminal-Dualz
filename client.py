import argparse
import json
import socket
import sys
import threading


def valid_port(value):
    try:
        port = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError("Port must be a number.")

    if port < 1024 or port > 65535:
        raise argparse.ArgumentTypeError("Port must be 1024-65535.")

    return port


def send_message(connection, message):
    data = json.dumps(message) + "\n"
    connection.sendall(data.encode("utf-8"))


def show_health(health):
    print()
    print(f"Player 1 Health: {health[0]}")
    print(f"Player 2 Health: {health[1]}")
    print()


def play(connection):
    can_attack = threading.Event()
    lock = threading.Lock()

    def read_input():
        while True:
            try:
                choice = input()
            except (EOFError, KeyboardInterrupt):
                return

            with lock:
                if can_attack.is_set() and choice == "":
                    can_attack.clear()
                    try:
                        send_message(connection, {
                            "msg_type": "MOVE",
                            "action": "ATTACK"
                        })
                    except OSError:
                        return

    threading.Thread(target=read_input, daemon=True).start()

    with connection.makefile("r") as stream:
        for line in stream:
            message = json.loads(line)
            msg_type = message.get("msg_type")

            with lock:
                if msg_type in ("LOBBY_WAIT", "PLAYER_DISCONNECTED"):
                    can_attack.clear()
                    print(message["message"])

                elif msg_type == "ERROR":
                    print("Error:", message["message"])

                elif msg_type == "GAME_OVER":
                    can_attack.clear()
                    print(message["message"])
                    show_health(message["health"])
                    return

                elif msg_type in ("GAME_START", "ROUND_RESULT", "STATE_RESUME"):
                    can_attack.clear()

                    if msg_type == "GAME_START":
                        print("=== TERMINAL DUALZ ===")
                        print(f"You are {message['player_id']}")
                    elif msg_type == "STATE_RESUME":
                        print("STATE_RESUME: Game state restored.")
                    else:
                        print(f"{message['attacker']} dealt {message['damage']} damage.")

                    show_health(message["health"])
                    print(f"Round: {message['turn_number']}")
                    print(f"Active player: {message['active_turn']}")

                    if message["your_turn"]:
                        can_attack.set()
                        print("Your turn! Press Enter to attack.")
                    else:
                        print("Waiting for other player...")

    print("Disconnected from server.")


def main():
    parser = argparse.ArgumentParser(
        description="Terminal Dualz Client"
    )

    parser.add_argument(
        "-i",
        required=True,
        help="Server hostname or IP"
    )

    parser.add_argument(
        "-p",
        type=valid_port,
        required=True,
        help="Port number (1024-65535)"
    )

    parser.add_argument(
        "-n", "--name",
        choices=["Player1", "Player2"],
        required=True,
        help="Player ID"
    )

    args = parser.parse_args()

    try:
        server_ip = socket.gethostbyname(args.i)

    except socket.gaierror:
        print(f"[ERROR] Unable to resolve DNS hostname '{args.i}'.")
        print("Check your Cisco router DNS configuration "
              "(ip dns server / ip host) or hostname spelling.")
        sys.exit(1)

    # Connect to the server
    try:
        connection = socket.socket(
            socket.AF_INET,
            socket.SOCK_STREAM
        )

        connection.connect((server_ip, args.p))

        print(f"Connected to {args.i} on port {args.p}")

        send_message(connection, {
            "msg_type": "CONNECT",
            "player_id": args.name
        })

        play(connection)

    except OSError as error:
        print(f"Connection error: {error}")
        sys.exit(1)

    except (KeyboardInterrupt, EOFError):
        print("Client stopped.")
        sys.exit(1)

    finally:
        if "connection" in locals():
            connection.close()


if __name__ == "__main__":
    main()
