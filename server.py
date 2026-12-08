import argparse
import json
import queue
import random
import socket
import threading

START_HEALTH = 100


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


import time

GRACE_PERIOD = 60


def read_messages(connection, messages):
    try:
        with connection.makefile("r") as stream:
            for line in stream:
                try:
                    message = json.loads(line)
                    if not isinstance(message, dict):
                        message = {}
                except json.JSONDecodeError:
                    message = {}
                messages.put((connection, message))
    except OSError as error:
        print(f"Socket error: {error}")
    finally:
        messages.put((connection, None))


def accept_players(server, messages):
    while True:
        try:
            connection, address = server.accept()
        except OSError:
            return
        threading.Thread(target=read_messages,
                         args=(connection, messages),
                         daemon=True).start()


def run_game(server):
    messages = queue.Queue()
    players = {}
    deadlines = {}
    health = [START_HEALTH, START_HEALTH]
    turn = 0
    round_number = 1
    started = False
    finished = False
    aliases = ["Player1", "Player2"]

    threading.Thread(target=accept_players,
                     args=(server, messages), daemon=True).start()

    def disconnect(alias):
        connection = players.pop(alias, None)
        if connection is not None:
            connection.close()
        if started and not finished:
            deadlines[alias] = time.monotonic() + GRACE_PERIOD
            print(f"{alias}: TEMPORARILY_DISCONNECTED")
            print(f"Saved health {health}, turn {aliases[turn]}, "
                  f"round {round_number}. Grace period: 60 seconds.")
            for other in list(players):
                send(other, {"msg_type": "PLAYER_DISCONNECTED",
                             "message": f"{alias} disconnected. Waiting 60 seconds."})

    def send(alias, message):
        try:
            send_message(players[alias], message)
        except (OSError, KeyError):
            if alias in players:
                disconnect(alias)

    def update(msg_type, **extra):
        for alias in list(players):
            send(alias, {
                "msg_type": msg_type,
                "player_id": alias,
                "health": health,
                "your_turn": not deadlines and alias == aliases[turn],
                "turn_number": round_number,
                "active_turn": aliases[turn],
                **extra
            })

    try:
        while True:
            if deadlines and min(deadlines.values()) <= time.monotonic():
                finished = True
                print("Reconnection grace period expired.")
                update("GAME_OVER", message="Reconnection time expired.")
                return

            try:
                connection, message = messages.get(timeout=0.5)
            except queue.Empty:
                continue

            alias = next((name for name in players
                          if players[name] is connection), None)

            if message is None:
                if alias is not None:
                    disconnect(alias)
                else:
                    connection.close()
                continue

            if alias is None:
                name = message.get("player_id")
                if (message.get("msg_type") != "CONNECT"
                        or name not in aliases or name in players
                        or (started and name not in deadlines)):
                    try:
                        send_message(connection, {"msg_type": "ERROR",
                                                 "message": "Invalid or duplicate player ID."})
                    except OSError:
                        pass
                    connection.close()
                    continue

                players[name] = connection
                print(f"{name} connected.")

                if started:
                    deadlines.pop(name)
                    print(f"{name} reconnected. Resuming saved health {health}, "
                          f"turn {aliases[turn]}, round {round_number}.")
                    update("STATE_RESUME")
                elif len(players) == 2:
                    started = True
                    print("Both players connected. Starting game.")
                    update("GAME_START")
                else:
                    send(name, {"msg_type": "LOBBY_WAIT",
                                "message": "Waiting for other player..."})
                continue

            if not started or deadlines:
                send(alias, {"msg_type": "ERROR",
                             "message": "Waiting for other player."})
                continue

            if (message.get("msg_type") != "MOVE"
                    or message.get("action") != "ATTACK"
                    or alias != aliases[turn]):
                send(alias, {"msg_type": "ERROR",
                             "message": "Invalid move or not your turn."})
                continue

            damage = random.randint(10, 20)
            other = 1 - turn
            health[other] = max(0, health[other] - damage)
            print(f"Turn {round_number}: {alias} dealt {damage} damage.")

            if health[other] == 0:
                finished = True
                update("GAME_OVER", message=f"{alias} wins!")
                return

            turn = other
            round_number += 1
            update("ROUND_RESULT", attacker=alias, damage=damage)
    finally:
        for connection in players.values():
            connection.close()


def main():
    parser = argparse.ArgumentParser(description="Terminal Dualz Server")
    parser.add_argument("-p", type=valid_port, required=True)
    args = parser.parse_args()

    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
            server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server.bind(("0.0.0.0", args.p))
            server.listen(5)
            print(f"Server listening on port {args.p}")
            run_game(server)
    except OSError as error:
        print(f"Server error: {error}")
    except KeyboardInterrupt:
        print("Server stopped.")


if __name__ == "__main__":
    main()
