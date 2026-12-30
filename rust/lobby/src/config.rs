//! What the operator of the server can decide. Everything has a default, so that an empty file is enough.

use std::net::{IpAddr, SocketAddr};
use std::path::{Path, PathBuf};

use serde::Deserialize;

/// The file that is written at the first start.
pub const EXAMPLE: &str = include_str!("../lobby.toml");

#[derive(Debug, Clone, Copy, PartialEq, Eq, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum Tls {
    /// A certificate that the server makes itself. The game asks once whether to trust it, unless it was built with it.
    Own,
    /// Files, for example from Let's Encrypt.
    Files,
    /// Not encrypted here, because a proxy in front of the server does it.
    Off,
}

#[derive(Debug, Clone, Deserialize)]
#[serde(default, deny_unknown_fields)]
pub struct Config {
    pub name: String,
    pub operator: String,
    pub listen: SocketAddr,
    pub udp_host: String,
    pub udp_port: u16,
    pub home_address: String,
    pub tls: Tls,
    pub certificate: PathBuf,
    pub key: PathBuf,
    pub proxies: Vec<String>,
    pub registration: bool,
    pub registrations_per_hour: usize,
    pub logins_per_minute: usize,
    pub connections_per_address: usize,
    pub connections: usize,
    pub history: usize,
    pub keep_log_days: i64,
    pub relay: bool,
    pub relay_bytes_per_second: usize,
    pub relay_bytes_per_second_for_all: usize,
    pub absent_minutes: i64,
    pub shortest_rated_minutes: i64,
    pub rated_matches_per_day: usize,
    pub rate_same_house: bool,
    pub words: Vec<String>,
    pub backups: usize,
    /// Where everything lies; not from the file.
    #[serde(skip)]
    pub data: PathBuf,
}

impl Default for Config {
    fn default() -> Self {
        Self {
            name: "Zero Aeterna".into(),
            operator: String::new(),
            listen: SocketAddr::from(([0u16; 8], 20597)),
            udp_host: String::new(),
            udp_port: 0,
            home_address: String::new(),
            tls: Tls::Own,
            certificate: PathBuf::new(),
            key: PathBuf::new(),
            proxies: Vec::new(),
            registration: true,
            registrations_per_hour: 3,
            logins_per_minute: 10,
            connections_per_address: 16,
            connections: 2000,
            history: 100,
            keep_log_days: 90,
            relay: true,
            relay_bytes_per_second: 400_000,
            relay_bytes_per_second_for_all: 2_500_000,
            absent_minutes: 5,
            shortest_rated_minutes: 3,
            rated_matches_per_day: 5,
            rate_same_house: true,
            words: Vec::new(),
            backups: 7,
            data: PathBuf::from("."),
        }
    }
}

/// Make a folder that only the user of the server can look into, if there is none yet.
pub fn private_folder(path: &Path) -> std::io::Result<()> {
    let mut builder = std::fs::DirBuilder::new();
    builder.recursive(true);
    #[cfg(unix)]
    std::os::unix::fs::DirBuilderExt::mode(&mut builder, 0o700);
    builder.create(path)
}

impl Config {
    /// Read the settings from the folder of the server and write the example there if it has none yet.
    pub fn load(data: &Path) -> Result<Self, String> {
        private_folder(data).map_err(|e| format!("cannot create {}: {e}", data.display()))?;
        let path = data.join("lobby.toml");
        if !path.exists() {
            std::fs::write(&path, EXAMPLE).map_err(|e| format!("cannot write {}: {e}", path.display()))?;
        }
        let text = std::fs::read_to_string(&path).map_err(|e| format!("cannot read {}: {e}", path.display()))?;
        let mut config: Self = toml::from_str(&text).map_err(|e| format!("{}: {e}", path.display()))?;
        config.data = data.to_path_buf();
        config.check()?;
        Ok(config)
    }

    fn check(&self) -> Result<(), String> {
        for text in &self.proxies {
            Network::parse(text).ok_or_else(|| format!("\"{text}\" in proxies is not an address or network"))?;
        }
        if self.tls == Tls::Files && (self.certificate.as_os_str().is_empty() || self.key.as_os_str().is_empty()) {
            return Err("tls = \"files\" needs certificate and key".into());
        }
        Ok(())
    }

    /// A file of the certificate, seen from the folder of the server.
    pub fn file(&self, path: &Path) -> PathBuf {
        self.data.join(path)
    }

    pub fn is_proxy(&self, address: IpAddr) -> bool {
        self.proxies.iter().filter_map(|p| Network::parse(p)).any(|n| n.contains(address))
    }

    /// Where the games send their datagrams.
    pub fn udp_port(&self) -> u16 {
        if self.udp_port == 0 { self.listen.port() } else { self.udp_port }
    }
}

/// An address or a network such as 172.16.0.0/12.
struct Network {
    address: IpAddr,
    bits: u32,
}

impl Network {
    fn parse(text: &str) -> Option<Self> {
        let (address, bits) = match text.split_once('/') {
            Some((address, bits)) => (address.parse::<IpAddr>().ok()?, bits.parse().ok()?),
            None => {
                let address: IpAddr = text.parse().ok()?;
                (address, if address.is_ipv4() { 32 } else { 128 })
            }
        };
        (bits <= if address.is_ipv4() { 32 } else { 128 }).then_some(Self { address, bits })
    }

    fn contains(&self, other: IpAddr) -> bool {
        match (self.address, other) {
            (IpAddr::V4(a), IpAddr::V4(b)) => self.bits == 0 || (a.to_bits() ^ b.to_bits()) >> (32 - self.bits) == 0,
            (IpAddr::V6(a), IpAddr::V6(b)) => self.bits == 0 || (a.to_bits() ^ b.to_bits()) >> (128 - self.bits) == 0,
            _ => false,
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_example_says_the_same_as_the_defaults() {
        // Every line that is commented out shows the default.
        let shown: String = EXAMPLE.lines().filter_map(|l| l.strip_prefix("#: ")).map(|l| format!("{l}\n")).collect();
        let example: Config = toml::from_str(&shown).unwrap();
        assert_eq!(format!("{example:?}"), format!("{:?}", Config::default()));
        assert!(shown.lines().count() > 15);
        toml::from_str::<Config>(EXAMPLE).unwrap();
    }

    #[test]
    fn networks_know_their_addresses() {
        let config = Config { proxies: vec!["127.0.0.1".into(), "172.16.0.0/12".into(), "fd00::/8".into()], ..Config::default() };
        for (address, inside) in [("127.0.0.1", true), ("127.0.0.2", false), ("172.31.255.1", true), ("172.32.0.1", false), ("fd12::1", true), ("fe80::1", false)] {
            assert_eq!(config.is_proxy(address.parse().unwrap()), inside, "{address}");
        }
        assert!(Config { proxies: vec!["nonsense".into()], ..Config::default() }.check().is_err());
    }
}
