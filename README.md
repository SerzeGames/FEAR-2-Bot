# FEAR-2-Bot

**Bot management and spawning tool for F.E.A.R. 2: Project Origin**

FEAR-2-Bot is an external tool designed to manage and spawn bots in F.E.A.R. 2 multiplayer matches.

It provides a graphical interface that allows players to configure bots, customize their equipment, and manage their presence in a multiplayer session.

---

## Features

- Spawn bots in multiplayer matches.
- Select bot teams (Replica or ATC).
- Customize bot classes.
- Configure primary and secondary weapons.
- Manage grenades and equipment.
- Adjust bot accuracy.
- Edit existing bots.
- Remove bots from the match.
- Easy-to-use graphical interface.

## Requirements

Before using FEAR-2-Bot, make sure you have:

- Windows 10 or Windows 11.
- A working installation of F.E.A.R. 2: Project Origin.
- Python installed on your computer.
- The Python `pefile` library.
- All project files, including `f2devkit.dll`.

## Installation

### 1. Download the project

Download the repository from GitHub:

https://github.com/SerzeGames/FEAR-2-Bot

Click:

**Code → Download ZIP**

Extract the downloaded archive into a folder of your choice.

### 2. Install Python

Download Python from the official website:

https://www.python.org/downloads/

During installation, make sure to enable:

`Add Python to PATH`

### 3. Install dependencies

Open a command prompt in the project directory and run:

```bash
python -m pip install pefile
```

### 4. Check the project files

Make sure the required files are present:

```text
FEAR-2-Bot/
├── Bots FEAR 2.pyw
├── build/
│   └── f2devkit.dll
└── tools/
    ├── f2.py
    └── inject.py
```

The actual folder structure may vary depending on the downloaded version.

## How to Use

### 1. Launch F.E.A.R. 2

Start the game and create a multiplayer session where you are the host.

### 2. Launch FEAR-2-Bot

Run the following file:

```text
Bots FEAR 2.pyw
```

The graphical interface should open.

### 3. Activate the mod

Click the activation button in the application.

The program uses a DLL to communicate with the game's process.

### 4. Spawn bots

Configure the desired bot settings:

- Bot name.
- Team.
- Class.
- Weapons.
- Grenades.
- Equipment.
- Accuracy.

Once everything is configured, click the button to spawn the bot.

### 5. Manage existing bots

Bots already present in the match can be selected to modify their configuration or remove them.

## Communication

The project uses local TCP communication between the graphical interface and the component loaded into the game.

**Host:**

```text
127.0.0.1
```

**Port:**

```text
27999
```

This communication is intended to operate locally on the user's computer.

## Troubleshooting

| Issue | Possible solution |
|---|---|
| Game not detected | Make sure F.E.A.R. 2 is running. |
| Unable to activate the mod | Check that the required DLL is present. |
| `No module named pefile` | Install the `pefile` library using pip. |
| Bots cannot be spawned | Make sure you are hosting the multiplayer session. |
| Connection failed | Check that the mod component is loaded and the local port is available. |
| Application does not start | Check your Python installation and dependencies. |

## Security

FEAR-2-Bot uses a DLL that is loaded directly into the game's process.

For safety reasons, the following precautions are recommended:

- Download the project only from its official GitHub repository.
- Scan downloaded files with antivirus software before running them.
- Do not disable Windows Defender.
- Do not run unknown files with administrator privileges.
- Review the source code before using the application.

**Important:** This project has not undergone an independent security audit. Use it at your own risk.

## Compatibility

Compatibility depends on the version of F.E.A.R. 2, its executable and the DLL.

Compatibility with every edition of the game is not guaranteed.

## Credits

- Project: [SerzeGames/FEAR-2-Bot](https://github.com/SerzeGames/FEAR-2-Bot)
- Game: F.E.A.R. 2: Project Origin
- Developer: SerzeGames

## License

Please refer to the original GitHub repository for licensing and redistribution information.

---

**FEAR-2-Bot — Bring multiplayer matches back to life!**
