//! Connections of the games: encryption, WebSocket, and a task for each of them.

use std::collections::HashMap;
use std::net::{IpAddr, SocketAddr};
use std::path::Path;
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::{Arc, Mutex, RwLock};
use std::time::{Duration, SystemTime, UNIX_EPOCH};

use futures_util::{SinkExt, StreamExt};
use tokio::io::{AsyncRead, AsyncReadExt, AsyncWrite, AsyncWriteExt};
use tokio::net::{TcpListener, TcpStream, UdpSocket};
use tokio::sync::{OwnedSemaphorePermit, Semaphore, mpsc};
use tokio::time::{interval, timeout};
use tokio_rustls::TlsAcceptor;
use tokio_rustls::rustls::ServerConfig;
use tokio_rustls::rustls::crypto::ring;
use tokio_rustls::rustls::pki_types::pem::PemObject;
use tokio_rustls::rustls::pki_types::{CertificateDer, PrivateKeyDer};
use tokio_tungstenite::accept_hdr_async_with_config;
use tokio_tungstenite::tungstenite::Message;
use tokio_tungstenite::tungstenite::handshake::server::{ErrorResponse, Request, Response};
use tokio_tungstenite::tungstenite::protocol::WebSocketConfig;

use crate::config::{Config, Tls};
use crate::hub::{Done, Event, Hub, Out, house, street};
use crate::protocol::LONGEST_MESSAGE;
use crate::store::{Store, secret_file};
use crate::terms::Terms;
use crate::udp::{self, Relay};

/// What the certificate that the server makes itself is called.
pub const OWN_NAME: &str = "zero-aeterna-lobby";
const PATIENCE: Duration = Duration::from_secs(10);
/// So long the server waits for the game to say goodbye.
const LAST_WORDS: Duration = Duration::from_secs(2);
/// So many messages may wait for a slow connection.
const WAITING: usize = 1024;
/// Whoever does not even answer a ping for so long is gone.
const SILENT: Duration = Duration::from_secs(70);
/// The game sends pings now and then, but not more than so many in a minute.
const MOST_PINGS: u32 = 30;
/// Houses of the same line may have so many times more connections than one of them.
const HOUSES: usize = 4;

pub fn milliseconds() -> i64 {
    SystemTime::now().duration_since(UNIX_EPOCH).map_or(0, |d| i64::try_from(d.as_millis()).unwrap_or(i64::MAX))
}

/// The certificate and key as text, made at the first start if the server has to do it itself.
pub fn certificate(config: &Config) -> Result<(String, String), String> {
    let (certificate, key) = match config.tls {
        Tls::Files => (config.file(&config.certificate), config.file(&config.key)),
        _ => (config.data.join("certificate.pem"), config.data.join("key.pem")),
    };
    if config.tls == Tls::Own && !(certificate.exists() && key.exists()) {
        let made = make_certificate().map_err(|e| e.to_string())?;
        write_secret(&key, &made.1)?;
        std::fs::write(&certificate, &made.0).map_err(|e| format!("{}: {e}", certificate.display()))?;
    }
    let read = |path: &Path| std::fs::read_to_string(path).map_err(|e| format!("{}: {e}", path.display()));
    Ok((read(&certificate)?, read(&key)?))
}

/// What players compare to be sure that they are talking to this server. The game shows it in the same way.
pub fn fingerprint(certificate: &str) -> String {
    let Ok(der) = CertificateDer::from_pem_slice(certificate.as_bytes()) else { return String::new() };
    let hash = <sha2::Sha256 as sha2::Digest>::digest(&der);
    hash.chunks(2).map(|c| format!("{:02X}{:02X}", c[0], c[1])).collect::<Vec<_>>().join(" ")
}

fn make_certificate() -> Result<(String, String), rcgen::Error> {
    let mut params = rcgen::CertificateParams::new(vec![OWN_NAME.to_string()])?;
    params.distinguished_name = rcgen::DistinguishedName::new();
    params.distinguished_name.push(rcgen::DnType::CommonName, OWN_NAME);
    params.not_before = rcgen::date_time_ymd(2025, 1, 1);
    params.not_after = rcgen::date_time_ymd(2055, 1, 1);
    let key = rcgen::KeyPair::generate()?;
    Ok((params.self_signed(&key)?.pem(), key.serialize_pem()))
}

/// A file that only the user of the server may read.
fn write_secret(path: &Path, text: &str) -> Result<(), String> {
    let write = || -> std::io::Result<()> {
        let mut file = secret_file(path)?;
        file.set_len(0)?;
        std::io::Write::write_all(&mut file, text.as_bytes())
    };
    write().map_err(|e| format!("{}: {e}", path.display()))
}

// The game cannot do post-quantum key exchange yet, so nothing is lost by the smaller library.
#[expect(deprecated)]
fn encryption(config: &Config) -> Result<(TlsAcceptor, String), String> {
    let (certificate, key) = certificate(config)?;
    let chain: Vec<CertificateDer> = CertificateDer::pem_slice_iter(certificate.as_bytes()).collect::<Result<_, _>>().map_err(|e| format!("certificate: {e}"))?;
    let key = PrivateKeyDer::from_pem_slice(key.as_bytes()).map_err(|e| format!("key: {e}"))?;
    let tls = ServerConfig::builder_with_provider(Arc::new(ring::default_provider())).with_safe_default_protocol_versions().map_err(|e| e.to_string())?.with_no_client_auth().with_single_cert(chain, key).map_err(|e| format!("certificate: {e}"))?;
    Ok((TlsAcceptor::from(Arc::new(tls)), certificate))
}

struct Shared {
    config: Arc<Config>,
    hub: mpsc::Sender<Event>,
    tls: RwLock<Option<(TlsAcceptor, String)>>,
    next: AtomicU64,
    /// Connections of each house and each line.
    here: Mutex<HashMap<String, usize>>,
    all: Semaphore,
    /// Connections that nobody has logged in with. They may not take all places away from the others.
    strangers: Arc<Semaphore>,
}

/// A running server, for the program and for tests.
pub struct Server {
    pub address: SocketAddr,
    hub: mpsc::Sender<Event>,
    done: tokio::task::JoinHandle<()>,
}

impl Server {
    /// Say goodbye to everybody and stop.
    pub async fn stop(self) {
        let _ = self.hub.send(Event::Stop).await;
        // The hub ends by itself, the connections need a moment to say goodbye.
        let _ = timeout(PATIENCE, self.done).await;
        tokio::time::sleep(Duration::from_millis(300)).await;
    }
}

pub async fn start(config: Config) -> Result<Server, String> {
    let config = Arc::new(config);
    let store = Store::open(&config.data.join("lobby.sqlite"))?;
    let tls = if config.tls == Tls::Off { None } else { Some(encryption(&config)?) };
    let (listener, socket) = bind(config.listen).map_err(|e| format!("cannot listen at {}: {e}", config.listen))?;
    let address = listener.local_addr().map_err(|e| e.to_string())?;
    let relay = Relay::new(config.relay_bytes_per_second, config.relay_bytes_per_second_for_all);
    let mut told = Config::clone(&config);
    if told.udp_port == 0 {
        told.udp_port = address.port();
    }
    let hub = Hub::new(Arc::new(told), store, Terms::load(&config), relay.clone(), milliseconds())?;
    let (events, inbox) = mpsc::channel(4096);
    let done = tokio::spawn(run_hub(hub, inbox, events.clone()));
    tokio::spawn(udp::serve(Arc::new(socket), relay, events.clone()));
    let shared = Arc::new(Shared {
        all: Semaphore::new(config.connections),
        strangers: Arc::new(Semaphore::new(config.connections.div_ceil(2))),
        config,
        hub: events.clone(),
        tls: RwLock::new(tls),
        next: AtomicU64::new(1),
        here: Mutex::default(),
    });
    tokio::spawn(look_after(shared.clone()));
    tokio::spawn(async move {
        loop {
            match listener.accept().await {
                Ok((stream, from)) => {
                    tokio::spawn(welcome(shared.clone(), stream, udp::plain(from)));
                }
                // Too many open files, for example. A moment later there may be room again.
                Err(_) => tokio::time::sleep(Duration::from_millis(50)).await,
            }
        }
    });
    Ok(Server { address, hub: events, done })
}

/// TCP and UDP at the same number, for IPv4 and IPv6 together if possible.
fn bind(at: SocketAddr) -> std::io::Result<(TcpListener, UdpSocket)> {
    use socket2::{Domain, Protocol, Socket, Type};
    let open = |at: SocketAddr, kind: Type, protocol: Protocol| -> std::io::Result<Socket> {
        let socket = Socket::new(Domain::for_address(at), kind, Some(protocol))?;
        if at.is_ipv6() {
            socket.set_only_v6(false)?;
        }
        #[cfg(unix)]
        if kind == Type::STREAM {
            socket.set_reuse_address(true)?;
        }
        if kind == Type::DGRAM {
            let _ = socket.set_recv_buffer_size(1 << 21);
            let _ = socket.set_send_buffer_size(1 << 21);
        }
        socket.set_nonblocking(true)?;
        socket.bind(&at.into())?;
        Ok(socket)
    };
    let both = |at: SocketAddr| -> std::io::Result<(TcpListener, UdpSocket)> {
        let tcp = open(at, Type::STREAM, Protocol::TCP)?;
        tcp.listen(1024)?;
        let tcp = TcpListener::from_std(tcp.into())?;
        let udp = open(SocketAddr::new(at.ip(), tcp.local_addr()?.port()), Type::DGRAM, Protocol::UDP)?;
        Ok((tcp, UdpSocket::from_std(udp.into())?))
    };
    match both(at) {
        // Some computers have no IPv6 at all.
        Err(_) if at.ip() == IpAddr::from([0u16; 8]) => both(SocketAddr::from(([0, 0, 0, 0], at.port()))),
        other => other,
    }
}

async fn run_hub(mut hub: Hub, mut inbox: mpsc::Receiver<Event>, events: mpsc::Sender<Event>) {
    let mut clock = interval(Duration::from_secs(1));
    // Each password that is being checked needs 19 MB.
    let checking = Arc::new(Semaphore::new(std::thread::available_parallelism().map_or(2, |n| n.get().clamp(1, 8))));
    loop {
        let event = tokio::select! {
            event = inbox.recv() => event.unwrap_or(Event::Stop),
            _ = clock.tick() => Event::Tick,
        };
        let last = matches!(event, Event::Stop);
        hub.now = milliseconds();
        hub.handle(event);
        for job in std::mem::take(&mut hub.jobs) {
            let (events, checking) = (events.clone(), checking.clone());
            tokio::spawn(async move {
                let _permit = checking.acquire_owned().await;
                let link = job.link;
                // Whoever has gone does not need an answer any more.
                let done = if job.alive.strong_count() > 0 { tokio::task::spawn_blocking(move || work(job)).await.ok() } else { None };
                let _ = events.send(Event::Checked { link, done }).await;
            });
        }
        if last {
            break;
        }
    }
}

pub fn work(job: crate::hub::Job) -> Done {
    let fits = job.check.is_none_or(|(password, hash)| crate::password::fits(&password, &hash));
    let made = match job.make {
        Some(new) if fits => crate::password::make(&new).unwrap_or_default(),
        _ => String::new(),
    };
    Done { fits, made, then: job.then }
}

/// Read a renewed certificate, and find out the outside address of the own network.
async fn look_after(shared: Arc<Shared>) {
    let mut clock = interval(Duration::from_secs(300));
    loop {
        clock.tick().await;
        if shared.config.tls == Tls::Files {
            match encryption(&shared.config) {
                Ok(new) => *shared.tls.write().unwrap_or_else(std::sync::PoisonError::into_inner) = Some(new),
                Err(error) => eprintln!("{error}"),
            }
        }
        if !shared.config.home_address.is_empty() {
            let found = tokio::net::lookup_host((shared.config.home_address.as_str(), 0)).await.ok().and_then(|mut all| all.find(SocketAddr::is_ipv4)).map(|a| a.ip());
            if shared.hub.send(Event::Home(found)).await.is_err() {
                return;
            }
        }
    }
}

async fn welcome(shared: Arc<Shared>, stream: TcpStream, from: SocketAddr) {
    let Ok(_permit) = shared.all.try_acquire() else { return };
    let Ok(stranger) = shared.strangers.clone().try_acquire_owned() else { return };
    let proxy = shared.config.is_proxy(from.ip());
    // A proxy brings many people from one address; they are counted by their own one further below.
    let Some(_place) = Place::take(&shared, from.ip(), proxy) else { return };
    let _ = stream.set_nodelay(true);
    let mut first = [0u8; 16];
    let Ok(Ok(size)) = timeout(PATIENCE, stream.peek(&mut first)).await else { return };
    let tls = shared.tls.read().unwrap_or_else(std::sync::PoisonError::into_inner).clone();
    let encrypted = size > 0 && first[0] == 0x16;
    match tls {
        Some((acceptor, _)) if encrypted => {
            if let Ok(Ok(stream)) = timeout(PATIENCE, acceptor.accept(stream)).await {
                talk(shared.clone(), stream, from.ip(), proxy, stranger).await;
            }
        }
        Some((_, certificate)) => {
            // Without encryption there is only the certificate and a sign of life.
            let own = if shared.config.tls == Tls::Own { certificate } else { String::new() };
            let _ = timeout(PATIENCE, plain_answer(stream, &own)).await;
        }
        None if first.starts_with(b"GET /health") => {
            let _ = timeout(PATIENCE, plain_answer(stream, "")).await;
        }
        None => talk(shared.clone(), stream, from.ip(), proxy, stranger).await,
    }
}

async fn plain_answer(mut stream: TcpStream, certificate: &str) -> std::io::Result<()> {
    let mut head = Vec::new();
    let mut part = [0u8; 512];
    while !head.windows(4).any(|w| w == b"\r\n\r\n") && head.len() < 4096 {
        let size = stream.read(&mut part).await?;
        if size == 0 {
            break;
        }
        head.extend_from_slice(&part[..size]);
    }
    let (status, text) = if head.starts_with(b"GET /health") {
        ("200 OK", "ok\n")
    } else if head.starts_with(b"GET /certificate") && !certificate.is_empty() {
        ("200 OK", certificate)
    } else {
        ("426 Upgrade Required", "This is a lobby server of Zero Aeterna. Please use the game.\n")
    };
    stream.write_all(format!("HTTP/1.1 {status}\r\nContent-Type: text/plain\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{text}", text.len()).as_bytes()).await?;
    stream.shutdown().await
}

/// Counts the connections of a house and its line for as long as it exists.
struct Place(Arc<Shared>, Vec<String>);

impl Place {
    fn take(shared: &Arc<Shared>, address: IpAddr, free: bool) -> Option<Self> {
        let mut names = Vec::new();
        if !free {
            let most = shared.config.connections_per_address;
            let wanted = [Some((house(address), most)), street(address).map(|s| (s, most * HOUSES))];
            let mut here = shared.here.lock().unwrap_or_else(std::sync::PoisonError::into_inner);
            if wanted.iter().flatten().any(|(name, most)| here.get(name).is_some_and(|count| count >= most)) {
                return None;
            }
            for (name, _) in wanted.into_iter().flatten() {
                *here.entry(name.clone()).or_default() += 1;
                names.push(name);
            }
        }
        Some(Self(shared.clone(), names))
    }
}

impl Drop for Place {
    fn drop(&mut self) {
        let mut here = self.0.here.lock().unwrap_or_else(std::sync::PoisonError::into_inner);
        for name in &self.1 {
            if let Some(count) = here.get_mut(name) {
                *count -= 1;
                if *count == 0 {
                    here.remove(name);
                }
            }
        }
    }
}

async fn talk<S: AsyncRead + AsyncWrite + Unpin>(shared: Arc<Shared>, stream: S, mut address: IpAddr, proxy: bool, stranger: OwnedSemaphorePermit) {
    let mut forwarded = None;
    let look = |request: &Request, response: Response| -> Result<Response, ErrorResponse> {
        // The last address is the one that the own proxy has seen; the others could be invented.
        forwarded = request.headers().get_all("x-forwarded-for").iter().next_back().and_then(|v| v.to_str().ok()).and_then(|v| v.rsplit(',').next()).and_then(|v| v.trim().parse::<IpAddr>().ok());
        Ok(response)
    };
    let limits = WebSocketConfig::default().max_message_size(Some(LONGEST_MESSAGE)).max_frame_size(Some(LONGEST_MESSAGE)).max_write_buffer_size(16 << 20);
    let Ok(Ok(socket)) = timeout(PATIENCE, accept_hdr_async_with_config(stream, look, Some(limits))).await else { return };
    let mut _place = None;
    if proxy && let Some(real) = forwarded {
        address = real.to_canonical();
        _place = Place::take(&shared, address, false);
        if _place.is_none() {
            return;
        }
    }
    let link = shared.next.fetch_add(1, Ordering::Relaxed);
    let (out, mut outbox) = mpsc::channel(WAITING);
    if shared.hub.send(Event::Connected { link, address, out }).await.is_err() {
        return;
    }
    let (mut sender, mut receiver) = socket.split();
    let mut ping = interval(Duration::from_secs(25));
    let mut heard = tokio::time::Instant::now();
    let mut stranger = Some(stranger);
    let (mut pings, mut since) = (0, heard);
    loop {
        tokio::select! {
            message = receiver.next() => {
                heard = tokio::time::Instant::now();
                match message {
                    Some(Ok(Message::Text(text))) => {
                        if shared.hub.send(Event::Said { link, text: text.as_str().to_string() }).await.is_err() {
                            break;
                        }
                    }
                    Some(Ok(Message::Close(_)) | Err(_)) | None => break,
                    Some(Ok(_)) => {
                        if since.elapsed() > Duration::from_secs(60) {
                            (pings, since) = (0, heard);
                        }
                        pings += 1;
                        if pings > MOST_PINGS {
                            break;
                        }
                    }
                }
            }
            message = outbox.recv() => {
                let sent = match message {
                    Some(Out::Text(text)) => timeout(PATIENCE * 3, sender.send(Message::Text(text))).await,
                    Some(Out::Known) => {
                        stranger.take();
                        continue;
                    }
                    // The hub has forgotten this connection, but the last messages were still sent.
                    Some(Out::Close) | None => {
                        // The game reads the last message and closes the connection itself. If the server were faster, that message could get lost there.
                        let _ = timeout(LAST_WORDS, async { while !matches!(receiver.next().await, Some(Ok(Message::Close(_)) | Err(_)) | None) {} }).await;
                        let _ = timeout(PATIENCE, sender.close()).await;
                        break;
                    }
                };
                if !matches!(sent, Ok(Ok(()))) {
                    break;
                }
            }
            _ = ping.tick() => {
                if heard.elapsed() > SILENT || !matches!(timeout(PATIENCE, sender.send(Message::Ping(Vec::new().into()))).await, Ok(Ok(()))) {
                    break;
                }
            }
        }
    }
    let _ = shared.hub.send(Event::Closed { link }).await;
}
