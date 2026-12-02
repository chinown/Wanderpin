# 📍 Wanderpin

A **free, open-source GPS location changer for iPhone** (iOS 17 and newer), for Windows.
No account, no trial, no subscription.

- **Teleport** — search a place, paste coordinates, or click the map, and the iPhone reports that location.
- **Walk a route** — click stops on the map and the phone moves along them at walking, running, cycling or driving speed (or any speed you set), optionally back and forth.
- **Favourites** — save spots you use often (kept only in your browser).
- **Back to real location** — one click, or just close the program.

It runs entirely on your own computer and talks to the iPhone over USB using the open-source
[pymobiledevice3](https://github.com/doronz88/pymobiledevice3) library. No jailbreak needed.

---

## Requirements

| What | Why |
|---|---|
| Windows 10 or 11 | The launcher is a Windows `.bat` file |
| [Python 3.10+](https://www.python.org/downloads/) | Runs the program |
| Apple's USB driver | Lets Windows talk to the iPhone. Install **Apple Devices** from the Microsoft Store, or **iTunes** from apple.com |
| iPhone on iOS 17 or newer, and a USB cable | |
| Internet on the PC | First-time setup, the map, and Apple's developer image |

## Install

1. **Install Python.** Download it from [python.org](https://www.python.org/downloads/).
   In the installer, **tick "Add python.exe to PATH"** before clicking Install.
2. **Install Apple's driver** by installing **Apple Devices** (Microsoft Store) or **iTunes**.
   Open it once, then you can close it.
3. **Download Wanderpin.** On this GitHub page click the green **Code** button → **Download ZIP**,
   then right-click the ZIP → **Extract All…** to any folder you like.
4. **Start it.** Double-click **`Start Wanderpin.bat`**.
   The first start sets things up (a minute or two); after that it opens in seconds.
   A black window stays open — that is the program. The map opens in your browser at
   `http://127.0.0.1:8765`.

> Windows may warn about running a downloaded `.bat` file. Click **More info → Run anyway**.
> You can open the `.bat` in Notepad first to see exactly what it does (it is 15 lines).

## Connect your iPhone (first time)

1. Plug the iPhone into the PC with a USB cable and **unlock it**.
2. If the phone asks **"Trust This Computer?"**, tap **Trust** and enter your passcode.
3. In Wanderpin, click **Connect**.
4. If it says **Developer Mode is off**: on the iPhone open
   **Settings → Privacy & Security → Developer Mode**, turn it on, let the phone restart,
   and tap **Turn On** when asked. Then click **Connect** again.
   *(If you don't see the Developer Mode option, click Connect once with the phone plugged in — that makes it appear.)*
5. The first connection downloads Apple's developer image for your iOS version, so it can take
   up to a minute. Later connections are quick.

When the dot turns green and shows your phone's name, you're ready.

## Use it

- **Teleport:** type a city/address or `latitude, longitude` in *Find a place* (or click the map), then **Teleport here**.
- **Walk a route:** switch to *Walk a route*, click the map to add stops in order, choose a speed, then **Start moving**. **Stop** ends it.
- **Go back to normal:** click **Back to real location**, or close the black window.

The fake location only lasts **while Wanderpin is running and the phone is plugged in**.

## Privacy & security

- The program only listens on `127.0.0.1` (your own PC). Other devices on your network or the internet can't reach it.
- It only accepts commands from its own page, so other websites open in your browser can't control it.
- It sends **no analytics or tracking** anywhere. It never reads your photos, messages or contacts — it only sets the GPS position.
- Network use: the map tiles and place search come from [OpenStreetMap](https://www.openstreetmap.org/) (they see the map area you view and what you search), and the first connection downloads Apple's developer image, which is signed by Apple and checked by the iPhone.
- **Developer Mode** slightly lowers the iPhone's security (it allows apps from developers to run). You can turn it off in Settings when you're not using Wanderpin.
- Only tap **Trust** on a computer that belongs to you.

## Troubleshooting

| Problem | Fix |
|---|---|
| `'python' is not recognized` | Reinstall Python and tick **Add python.exe to PATH** |
| "No iPhone found" | Use a data cable (not charge-only), unlock the phone, tap **Trust**, make sure Apple Devices/iTunes is installed |
| Developer Mode not in Settings | Click **Connect** with the phone plugged in and unlocked, then look again |
| Map is blank or grey | Check the PC's internet connection, then press **Ctrl+F5** on the page |
| Location jumps back to real | The cable was unplugged or the black window was closed — reconnect |
| Start over from scratch | Delete the folder `%LOCALAPPDATA%\Wanderpin` and run the `.bat` again |

## Uninstall

Delete the Wanderpin folder, and the folder `%LOCALAPPDATA%\Wanderpin`
(paste that path into File Explorer's address bar). Optionally turn off Developer Mode on the iPhone.

## Please use responsibly

Faking your location can break the rules of some apps and games and can get accounts banned.
Don't use it to mislead people or services in ways that could cause harm. You're responsible for how you use it.

## License

[GPL-3.0](LICENSE) (free to use, share and modify; changes you share must stay open source). Built on [pymobiledevice3](https://github.com/doronz88/pymobiledevice3) (GPL-3.0),
[FastAPI](https://fastapi.tiangolo.com/), [Leaflet](https://leafletjs.com/) and
[OpenStreetMap](https://www.openstreetmap.org/copyright) data.
Not affiliated with Apple.
