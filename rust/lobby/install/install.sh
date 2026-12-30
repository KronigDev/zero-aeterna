#!/bin/sh
# Installs the lobby server on Linux with systemd, or brings an installed one up to date: sudo sh install.sh
# Afterwards: settings in /var/lib/zero-aeterna-lobby/lobby.toml, program /usr/local/bin/zero-aeterna-lobby
set -e
here=$(cd "$(dirname "$0")" && pwd)
data=/var/lib/zero-aeterna-lobby
[ "$(id -u)" = 0 ] || { echo "Please start this with sudo."; exit 1; }
command -v systemctl >/dev/null || { echo "This computer has no systemd. Use Docker, or start the program yourself."; exit 1; }
"$here/zero-aeterna-lobby" version >/dev/null || { echo "The program does not run here. Is it the package for this processor ($(uname -m))?"; exit 1; }
id zero-lobby >/dev/null 2>&1 || useradd --system --user-group --home-dir "$data" --no-create-home --shell /usr/sbin/nologin zero-lobby
install -d -o zero-lobby -g zero-lobby -m 700 "$data"
[ -f "$data/lobby.toml" ] || install -o zero-lobby -g zero-lobby -m 600 "$here/lobby.toml" "$data/lobby.toml"
# A copy of the database from before the update, in case the new version has to be undone.
[ ! -f "$data/lobby.sqlite" ] || [ ! -x /usr/local/bin/zero-aeterna-lobby ] || (cd "$data" && runuser -u zero-lobby -- /usr/local/bin/zero-aeterna-lobby --data "$data" backup "$data/before-update-$(date +%Y%m%d-%H%M%S).sqlite")
install -m 755 "$here/zero-aeterna-lobby" /usr/local/bin/zero-aeterna-lobby.new
mv /usr/local/bin/zero-aeterna-lobby.new /usr/local/bin/zero-aeterna-lobby
# A short command for the operator, which always uses the right folder and the right user.
cat > /usr/local/bin/zero-lobby <<'COMMAND'
#!/bin/sh
cd /var/lib/zero-aeterna-lobby 2>/dev/null || cd /
[ "$(id -u)" = 0 ] || exec sudo "$0" "$@"
exec runuser -u zero-lobby -- /usr/local/bin/zero-aeterna-lobby --data /var/lib/zero-aeterna-lobby "$@"
COMMAND
chmod 755 /usr/local/bin/zero-lobby
install -m 644 "$here/zero-aeterna-lobby.service" /etc/systemd/system/zero-aeterna-lobby.service
systemctl daemon-reload
systemctl enable --quiet zero-aeterna-lobby
systemctl restart zero-aeterna-lobby
sleep 2
systemctl is-active --quiet zero-aeterna-lobby || { journalctl -u zero-aeterna-lobby -n 20 --no-pager; exit 1; }
journalctl -u zero-aeterna-lobby -n 1 --no-pager -o cat
if command -v ufw >/dev/null && ufw status 2>/dev/null | grep -q "Status: active"; then
    echo "The firewall ufw is active. Let the players in with:  sudo ufw allow 20597"
elif command -v firewall-cmd >/dev/null && firewall-cmd --state >/dev/null 2>&1; then
    echo "firewalld is active. Let the players in with:  sudo firewall-cmd --permanent --add-port=20597/tcp --add-port=20597/udp && sudo firewall-cmd --reload"
fi
echo "Done. Settings: $data/lobby.toml  Commands: sudo zero-lobby help"
