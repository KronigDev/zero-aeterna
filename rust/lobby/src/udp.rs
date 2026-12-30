//! Datagrams: they show from which address a game speaks to the outside, and carry matches between computers that cannot reach each other.
//!
//! Every datagram to the server begins with `Z`, a number for its kind and a secret of 16 bytes. The server never answers strangers.

use std::collections::HashMap;
use std::net::{IpAddr, SocketAddr};
use std::sync::{Arc, Mutex, MutexGuard};
use std::time::{Duration, Instant};

use tokio::net::UdpSocket;
use tokio::sync::mpsc;

use crate::hub::Event;

pub type Key = [u8; 16];

const MARK: u8 = b'Z';
const HERE: u8 = 1;
const DATA: u8 = 2;
/// The server asks whether somebody really is at a new address: whoever is there sends the same back.
const CHECK: u8 = 5;
const HEAD: usize = 18;
/// A pair that says nothing for so long is forgotten.
const SILENT_SECONDS: u64 = 120;
const MOST_PAIRS: usize = 4000;
/// Not more often than this the server asks at a new address.
const ASK_AGAIN: Duration = Duration::from_millis(200);
/// So many new addresses are noted for one secret within ten seconds. A router may give another one now and then, but not all the time.
const MOST_CHANGES: u32 = 20;

#[derive(Default)]
struct Place {
    /// Where this side has proved to be. Only there something is sent.
    address: Option<SocketAddr>,
    /// Where it seems to be now, and what it has to send back from there.
    asked: Option<(SocketAddr, Key, Instant)>,
}

struct Pair {
    sides: [Place; 2],
    last: Instant,
    budget: f64,
}

struct Known {
    /// Outside addresses of IPv4 and IPv6.
    seen: [Option<SocketAddr>; 2],
    changes: u32,
    since: Instant,
}

struct Inside {
    /// Secrets of games that want to know their outside address.
    known: HashMap<Key, Known>,
    keys: HashMap<Key, (u64, usize)>,
    pairs: HashMap<u64, Pair>,
    /// What has to be sent back, and for which side of which pair.
    checks: HashMap<Key, (u64, usize)>,
    next: u64,
    per_second: f64,
    all_per_second: f64,
    /// What all pairs together may still send.
    budget: f64,
    last: Instant,
}

/// Shared between the socket and the rest of the server.
#[derive(Clone)]
pub struct Relay(Arc<Mutex<Inside>>);

impl Default for Relay {
    fn default() -> Self {
        Self::new(400_000, 2_500_000)
    }
}

/// What to do with a datagram.
#[derive(Debug, Default, PartialEq)]
struct Way {
    to: Option<SocketAddr>,
    ask: Option<Key>,
}

pub fn new_key() -> Key {
    let mut key = [0; 16];
    getrandom::fill(&mut key).expect("the system gives random numbers");
    key
}

pub fn text_of(key: &Key) -> String {
    key.iter().map(|b| format!("{b:02x}")).collect()
}

/// IPv4 addresses that came through an IPv6 socket look like IPv4 again.
pub fn plain(address: SocketAddr) -> SocketAddr {
    SocketAddr::new(address.ip().to_canonical(), address.port())
}

/// Whether an address only means something inside one house.
pub fn is_private(address: IpAddr) -> bool {
    match address {
        IpAddr::V4(a) => a.is_private() || a.is_loopback() || a.is_link_local() || a.octets()[0] == 100 && a.octets()[1] & 0xc0 == 64,
        IpAddr::V6(a) => a.is_loopback() || a.is_unique_local() || a.is_unicast_link_local(),
    }
}

impl Relay {
    /// Bytes per second for each pair and for all together.
    pub fn new(per_second: usize, all_per_second: usize) -> Self {
        let (per_second, all_per_second) = (per_second as f64, all_per_second as f64);
        Self(Arc::new(Mutex::new(Inside {
            known: HashMap::new(),
            keys: HashMap::new(),
            pairs: HashMap::new(),
            checks: HashMap::new(),
            next: 0,
            per_second,
            all_per_second,
            budget: all_per_second,
            last: Instant::now(),
        })))
    }

    fn inside(&self) -> MutexGuard<'_, Inside> {
        self.0.lock().unwrap_or_else(std::sync::PoisonError::into_inner)
    }

    pub fn expect(&self, key: Key) {
        self.inside().known.insert(key, Known { seen: [None, None], changes: 0, since: Instant::now() });
    }

    pub fn forget(&self, key: &Key) {
        self.inside().known.remove(key);
    }

    /// The number of a new pair and two secrets, one for each side.
    pub fn connect(&self) -> Option<(u64, Key, Key)> {
        let mut inside = self.inside();
        if inside.pairs.len() >= MOST_PAIRS {
            return None;
        }
        let number = inside.next;
        inside.next += 1;
        let keys = (new_key(), new_key());
        inside.keys.insert(keys.0, (number, 0));
        inside.keys.insert(keys.1, (number, 1));
        let budget = inside.per_second;
        inside.pairs.insert(number, Pair { sides: Default::default(), last: Instant::now(), budget });
        Some((number, keys.0, keys.1))
    }

    /// Nothing is passed on for this pair any more.
    pub fn close(&self, number: u64) {
        let mut inside = self.inside();
        inside.pairs.remove(&number);
        inside.keys.retain(|_, (n, _)| *n != number);
        inside.checks.retain(|_, (n, _)| *n != number);
    }

    pub fn is_open(&self, number: u64) -> bool {
        self.inside().pairs.contains_key(&number)
    }

    pub fn tidy(&self) {
        let mut inside = self.inside();
        inside.pairs.retain(|_, pair| pair.last.elapsed().as_secs() < SILENT_SECONDS);
        let Inside { keys, pairs, checks, .. } = &mut *inside;
        keys.retain(|_, (number, _)| pairs.contains_key(number));
        checks.retain(|_, (number, _)| pairs.contains_key(number));
    }

    pub fn pairs(&self) -> usize {
        self.inside().pairs.len()
    }

    /// Whether this address is new for the secret.
    fn note(&self, key: &Key, from: SocketAddr) -> bool {
        let mut inside = self.inside();
        let Some(known) = inside.known.get_mut(key) else { return false };
        let slot = usize::from(from.is_ipv6());
        if known.seen[slot] == Some(from) {
            return false;
        }
        if known.since.elapsed().as_secs() >= 10 {
            known.since = Instant::now();
            known.changes = 0;
        }
        known.changes += 1;
        if known.changes > MOST_CHANGES {
            return false;
        }
        known.seen[slot] = Some(from);
        true
    }

    /// Where a datagram has to go. Whoever knows the secret may send from anywhere, but gets something only at an address that has
    /// answered, or the server could be made to send to people who have nothing to do with it.
    fn way(&self, key: &Key, from: SocketAddr, bytes: usize) -> Way {
        let mut inside = self.inside();
        let Inside { keys, pairs, checks, per_second, all_per_second, budget, last, .. } = &mut *inside;
        let Some(&(number, side)) = keys.get(key) else { return Way::default() };
        let Some(pair) = pairs.get_mut(&number) else { return Way::default() };
        let now = Instant::now();
        // The budgets fill up steadily; what is too much gets lost, and the games slow down by themselves.
        pair.budget = (pair.budget + now.duration_since(pair.last).as_secs_f64() * *per_second).min(*per_second);
        pair.last = now;
        *budget = (*budget + now.duration_since(*last).as_secs_f64() * *all_per_second).min(*all_per_second);
        *last = now;
        let place = &mut pair.sides[side];
        let mut ask = None;
        if place.address != Some(from) && place.asked.is_none_or(|(_, _, at)| now.duration_since(at) >= ASK_AGAIN) {
            let secret = match place.asked {
                Some((address, secret, _)) if address == from => secret,
                old => {
                    if let Some((_, secret, _)) = old {
                        checks.remove(&secret);
                    }
                    let secret = new_key();
                    checks.insert(secret, (number, side));
                    secret
                }
            };
            place.asked = Some((from, secret, now));
            ask = Some(secret);
        }
        let size = bytes as f64;
        let to = pair.sides[1 - side].address.filter(|_| bytes > 0 && pair.budget >= size && *budget >= size);
        if to.is_some() {
            pair.budget -= size;
            *budget -= size;
        }
        Way { to, ask }
    }

    /// Somebody has answered at a new address.
    fn proved(&self, secret: &Key, from: SocketAddr) {
        let mut inside = self.inside();
        let Some(&(number, side)) = inside.checks.get(secret) else { return };
        let Some(place) = inside.pairs.get_mut(&number).map(|p| &mut p.sides[side]) else { return };
        if place.asked.is_some_and(|(address, ..)| address == from) {
            place.address = Some(from);
            place.asked = None;
            inside.checks.remove(secret);
        }
    }
}

pub async fn serve(socket: Arc<UdpSocket>, relay: Relay, hub: mpsc::Sender<Event>) {
    let mut buffer = [0u8; 2048];
    loop {
        let Ok((size, from)) = socket.recv_from(&mut buffer).await else {
            // Windows reports here that an earlier datagram did not arrive.
            tokio::task::yield_now().await;
            continue;
        };
        if size < HEAD || buffer[0] != MARK {
            continue;
        }
        let key: Key = buffer[2..HEAD].try_into().expect("16 bytes");
        match buffer[1] {
            HERE if relay.note(&key, plain(from)) => {
                let _ = hub.try_send(Event::Datagram { key, from: plain(from) });
            }
            DATA => {
                let way = relay.way(&key, from, size - HEAD);
                if let Some(to) = way.to {
                    let _ = socket.try_send_to(&buffer[HEAD..size], to);
                }
                if let Some(secret) = way.ask {
                    let mut question = [0; HEAD];
                    question[..2].copy_from_slice(&[MARK, CHECK]);
                    question[2..].copy_from_slice(&secret);
                    let _ = socket.try_send_to(&question, from);
                }
            }
            CHECK if size == HEAD => relay.proved(&key, from),
            _ => {}
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn at(port: u16) -> SocketAddr {
        SocketAddr::from(([10, 0, 0, 1], port))
    }

    #[test]
    fn datagrams_find_the_other_side() {
        let relay = Relay::new(1000, 1500);
        let (number, a, b) = relay.connect().unwrap();
        // Nothing goes to an address that has not answered.
        let first = relay.way(&a, at(1), 10);
        assert_eq!(first.to, None);
        assert_eq!(relay.way(&b, at(2), 10).to, None);
        relay.proved(&first.ask.unwrap(), at(7));
        assert_eq!(relay.way(&b, at(2), 10).to, None);
        relay.proved(&first.ask.unwrap(), at(1));
        assert_eq!(relay.way(&b, at(2), 10).to, Some(at(1)));
        // Another router port after a while: the answer goes there as soon as it is sure.
        let moved = relay.way(&a, at(3), 0);
        assert_eq!(relay.way(&b, at(2), 10).to, Some(at(1)));
        relay.proved(&moved.ask.unwrap(), at(3));
        assert_eq!(relay.way(&b, at(2), 10).to, Some(at(3)));
        // Not every datagram from a strange address makes the server ask.
        assert!(relay.way(&a, at(4), 1).ask.is_some() && relay.way(&a, at(5), 1).ask.is_none() && relay.way(&a, at(4), 1).ask.is_none());
        assert_eq!(relay.way(&new_key(), at(9), 10), Way::default());
        assert_eq!(relay.way(&b, at(2), 5000).to, None);
        // All pairs together have a limit too.
        let (_, c, d) = relay.connect().unwrap();
        relay.proved(&relay.way(&c, at(5), 1).ask.unwrap(), at(5));
        assert_eq!((relay.way(&b, at(2), 900).to, relay.way(&d, at(6), 900).to), (Some(at(3)), None));
        relay.tidy();
        assert_eq!((relay.pairs(), relay.is_open(number)), (2, true));
        relay.close(number);
        assert_eq!((relay.pairs(), relay.is_open(number), relay.way(&b, at(2), 10)), (1, false, Way::default()));
    }

    #[test]
    fn only_expected_secrets_are_noted() {
        let relay = Relay::default();
        let key = new_key();
        assert!(!relay.note(&key, at(1)));
        relay.expect(key);
        assert!(relay.note(&key, at(1)) && !relay.note(&key, at(1)) && relay.note(&key, at(2)));
        assert!((3..100).filter(|n| relay.note(&key, at(*n))).count() < 20);
        relay.forget(&key);
        assert!(!relay.note(&key, at(3)));
        assert_eq!(plain("[::ffff:1.2.3.4]:5".parse().unwrap()), "1.2.3.4:5".parse().unwrap());
        assert!(is_private("192.168.1.1".parse().unwrap()) && is_private("100.64.0.1".parse().unwrap()) && !is_private("8.8.8.8".parse().unwrap()));
    }
}
