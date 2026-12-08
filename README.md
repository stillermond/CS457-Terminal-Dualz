# CS457-Terminal-Dualz
Nathaniel DeLeon

## Project Description

Terminal Dualz is a two-player fighting game that runs in the terminal. Both players start with 100 health and take turns attacking each other until one player wins.

The game uses TCP and JSON messages to communicate between the clients and server. The server uses threading to handle both clients and keep track of the game state.

Players can also disconnect and reconnect within 60 seconds without losing their progress.

## Requirements

- Python 3
- Cisco Modeling Labs for network testing
- Wireshark for packet analysis

No additional Python libraries need to be installed.

## Running the Game

Start the server:

    python3 server.py -p 8080

Start Player 1:

    python3 client.py -i server.deleon.edu -p 8080 -n Player1

Start Player 2:

    python3 client.py -i server.deleon.edu -p 8080 -n Player2

For local testing, replace server.deleon.edu with localhost.

Press Enter when it is your turn to attack.

## Command Line Arguments

| Argument | Description |
|---|---|
| -i | Server IP address or hostname |
| -p | Port number |
| -n | Player ID |

## Repository Contents

| File | Description |
|---|---|
| server.py | Game server |
| client.py | Game client |
| sprint_0_sow.md | Project proposal |
| sprint_1_protocol.md | Application protocol |
| sprint_1_fsm.md | Game state machine |
| sprint_2_concurrency.md | Concurrency design |
| sprint_4_topology.yaml | CML network topology |
| sprint_4_network_report.pdf | Network configuration report |
| sprint_4_dns_lookup.pcap | DNS packet capture |
| sprint_5_report.pdf | Final project report |
| sprint_5_degraded_network.pcap | Network impairment packet capture |

## Sprint 5 Video Walkthrough

https://drive.google.com/file/d/1JkzH_W1MeTiRLZWbc8eytzVYwBY2GXNs/view?usp=sharing
