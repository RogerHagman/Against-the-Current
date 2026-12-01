# Against the Current

The first voyage starts at anchor on a raft in the Red Sea. Press Space to get underway, read the wind and current, and dock at Jeddah, Suakin, and Massawa in any order. Three merchant sailboats travel between the ports and pause in harbor on their own schedules.

The game world is grounded in real geography and real ports. This opening uses a north-up [Natural Earth coastline](https://www.naturalearthdata.com/downloads/10m-physical-vectors/) with compressed distances, widened east–west scale, and piers placed in navigable water.

## Food, water, and trade

You start with 1,000 coins, five food, and six water. After getting underway, you use one food every 15 seconds and one water every 10 seconds at sea, including while anchored. Running out of either drains health.

Docking opens the local market. All three ports sell food, water, salt, cloth, and spices. Supplies have their own storage, with up to 18 each. The cargo hold carries up to 16 units of trade wares. Prices vary with each port's stock relative to demand.

Paddling into strong headwinds and repeatedly using Read the Water build fatigue, which weakens paddling. At 40% hull or below, bailing a leak adds fatigue at sea, even at anchor. Use lumber to repair the hull. Coasting, anchoring with a sound hull, and resting in port reduce fatigue. Health recovers in port when you have both food and water.

## Run the prototype

From the project directory, create a Python environment, install Pygame Community Edition, and launch the game.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py
```

The chart and interface are designed at 2560 × 1440. Resize the window to fit your desktop or press F11 for full screen.

| Key | Action |
| --- | --- |
| Up | Paddle forward |
| Left / Right | Steer |
| Down | Brake. Wind and current still push the raft |
| Space or A | Drop or raise anchor |
| C | Read the water around the raft |
| E | Dock when close to a pier, or cast off |
| T | Open or close the market while docked |
| Up / Down in market | Select a good |
| B / S in market | Buy / sell one unit, or click the price |
| R | Spend one lumber to repair the hull |
| F11 | Toggle full screen |
| Enter | Restart after the raft breaks or you collapse |
| Esc | Close the market or quit |

Wind shifts during the voyage, and local currents move the raft through stretches of the Red Sea. Press C to watch the water for six seconds, either underway or at anchor. Local foam shows how the water is moving, and the helm reports the flow at your position. The solid gold compass needle shows your heading and the short blue arrow shows where the wind pushes. The speed readout is speed over ground in knots on the compressed game scale. Glancing off the shore at low speed is safe, but a fast strike damages the hull. The voyage is complete after you dock at all three ports, and you can keep sailing afterward.
