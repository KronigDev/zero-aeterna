# The lobby server

This program is the meeting place for matches over the internet: accounts, chat, the list of matches, ratings, moderation,
and it connects players with each other without anybody having to change anything in a router. One small program does it
all; it needs no other database, no mail server and no web server.

A small computer at home is enough: with 500 people who all talk at once it needs about 160 MB of memory and less than
one core. Matches run directly between the computers of the players. Only if two of them cannot reach each other does their
match go through the server, which takes little bandwidth because only orders are sent.

## What it needs

- A computer that is always on, with Linux (x86-64 or ARM 64, for example a Raspberry Pi 4) or Windows 10 or newer
- **Port 20597, TCP and UDP**, reachable from the internet. At home this means: forward both in the router to this
  computer, and give the computer a fixed address in the home network
- A name that always leads to the address of the home connection, for example from a service for dynamic DNS, which most
  routers can keep up to date by themselves. If the provider gives no own IPv4 address (DS-Lite, CGNAT), the server can be
  reached through IPv6 only; many players have no IPv6, so ask the provider for a real IPv4 address, or rent a small server

Packages are in the [releases](https://github.com/KronigDev/zero-aeterna/releases): `linux-x86_64`, `linux-arm64` and `windows`.

## Linux

```sh
tar xf Zero.Aeterna.Lobby.*.linux-x86_64.tar.gz && cd Zero.Aeterna.Lobby.*/
sudo sh install.sh
```

This makes a user of its own for the server, starts it with systemd at every start of the computer, and shuts it off from
everything else on it. To bring it up to date, do the same with the new package; accounts and settings stay.

| | |
|---|---|
| Settings | `/var/lib/zero-aeterna-lobby/lobby.toml`, then `sudo systemctl restart zero-aeterna-lobby` |
| Messages | `journalctl -u zero-aeterna-lobby -f` |
| Commands | `sudo zero-lobby help` |

## Docker

On Linux, in the unpacked package:

```sh
mkdir -p data && cp lobby.toml data/ && sudo chown -R 1000:1000 data
docker compose up -d --build
docker exec zero-aeterna-lobby /zero-aeterna-lobby help
```

The container uses the network of the computer directly, because the server has to see the real addresses of the players.
Docker Desktop on Windows and Mac cannot do that; use the program for Windows there.

## Windows

Unpack the package, for example to `C:\Lobby`, and start `zero-aeterna-lobby.exe`. Windows asks once whether it may use the
network: allow it for public networks too. To start it together with the computer, in a terminal *as administrator*:

```bat
schtasks /Create /TN "Zero Aeterna Lobby" /SC ONSTART /RU "LOCAL SERVICE" /TR "C:\Lobby\zero-aeterna-lobby.exe --data C:\Lobby run"
icacls C:\Lobby /grant "LOCAL SERVICE:(OI)(CI)M"
netsh advfirewall firewall add rule name="Zero Aeterna Lobby TCP" dir=in action=allow protocol=TCP localport=20597
netsh advfirewall firewall add rule name="Zero Aeterna Lobby UDP" dir=in action=allow protocol=UDP localport=20597
schtasks /Run /TN "Zero Aeterna Lobby"
```

## The first steps

1. **Write down who runs the server.** Put a way to reach you into `operator` in `lobby.toml`, for example an e-mail
   address. It is shown in the terms and the privacy policy. These texts are drafts (see `rust/lobby/texts`) and no legal
   advice: read them, and change them if something is different for you. For this, copy the files you want to change into the
   folder `texts` next to `lobby.toml`.
2. **Players in the same house as the server:** put the name of your connection into `home_address`. Otherwise the others are
   told an address that only works inside the house.
3. Start the server again.
4. **Try it:** in the game choose *Multiplayer* → *Lobby* → *Server*, write the name of your connection, and make an account.
   From the home network some routers do not let you use the outer name; then write the inner address of the server there.
   Then open a match. If a message says that the server does not hear your game, UDP does not get through: many routers have
   separate entries for TCP and UDP. The server writes the same into its messages.
5. **Make yourself an administrator:** `sudo zero-lobby role YourName administrator`, then leave the lobby and enter it again.
   Administrators can name moderators in the lobby with a click on a name.

### The server of your own version of the game

The published game knows no server; the players enter the address under *Multiplayer* → *Lobby* → *Server*. Whoever builds
the game for their own group can write a server into `game/net/lobby.json`, and nobody has to enter anything:

```json
{ "server": "lobby.example.org", "certificate": "-----BEGIN CERTIFICATE-----\n…\n-----END CERTIFICATE-----\n" }
```

`sudo zero-lobby certificate` prints the certificate. With it in the game nobody is asked whether they trust the server.
The certificate can stay empty if the server uses one that everybody knows, for example from Let's Encrypt.

## Encryption

Everything between the games and the server is encrypted. There are three ways (`tls` in `lobby.toml`):

- `own` (from the start): the server makes itself a certificate. The game shows its fingerprint at the first
  visit, remembers it and warns if it ever changes. The server prints the same fingerprint when it starts
- `files`: certificate and key from files, for example from Let's Encrypt. They are read again when they change, without a
  restart. The user of the server has to be allowed to read them
- `off`: a proxy such as Caddy, nginx or Traefik encrypts. It has to pass on WebSocket connections and `X-Forwarded-For`,
  and has to stand in `proxies`. UDP does not go through it, so UDP port 20597 still has to lead to the server itself

## Commands

They can be used while the server runs, and always act on the folder of the server.

| | |
|---|---|
| `role <name> <player\|moderator\|administrator>` | Give somebody a role |
| `accounts [part of the name]` | List accounts |
| `password <name>` | Give somebody a new password and a new recovery code, for example after losing both |
| `ban <name> [minutes] [reason]`, `unban <name>` | 0 minutes means for good |
| `mute <name> [minutes] [reason]`, `unmute <name>` | |
| `delete <name>` | Delete an account; the name cannot be used again |
| `log [lines]` | What moderators have done and what people have reported |
| `backup <file>` | Copy the database while the server runs |
| `certificate` | Print the certificate that the server has made itself |

Most of it moderators can also do in the lobby: with a click on a name, or under *Moderation*.

## Copies

Once a day the server copies its database into the folder `backups` and keeps the last seven copies. To move the server to
another computer, stop it and copy the whole folder; `certificate.pem` and `key.pem` belong to it, because the games
recognise the server by them, and so does `secret.txt`, without which the server does not know banned addresses and used-up
names any more. The copies do not contain it, so that nobody can get addresses out of a copy alone.

## How it keeps the players safe

- Passwords are stored as Argon2id hashes; e-mail addresses are not asked for. A recovery code replaces them
- Attempts to log in, new accounts, messages and connections are limited for each address, and half of all places are kept
  for people who have logged in. Nobody can lock somebody else out by trying wrong passwords
- Matches only go through the server for the two people it has introduced to each other, only to addresses that have
  answered, and only as long as the match exists
- Addresses are only kept in memory; the database only contains hashes of banned ones
- Players who are in a match with each other learn each other's address, since their computers talk directly. Nobody else does
- The server runs without special rights and only needs its own folder

## Rated matches, and what the server cannot see

The server does not calculate the match. It hears from both games how it has ended, and only counts what they agree about:

- One victory and one defeat, or somebody leaves: that counts
- One game says that it has won, and the other one is not over: the match does not count
- Whoever loses the connection has `absent_minutes` to come back. If the host does not let them in, the match does not count
- If the two games ever calculate something different, or a game receives orders that cannot be right, the match does not count

So nobody can win points by changing the game, but somebody who does can avoid losing them. After a lost connection a guest gets
the state of the match from the host and has to believe it. Two accounts of one person can play against each other;
`rated_matches_per_day` keeps that small, and `rate_same_house = false` forbids it for people who share a connection.
Moderators see reports about such things under *Moderation*.
