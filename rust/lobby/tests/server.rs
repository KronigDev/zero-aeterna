//! The whole server with real connections on this computer.

use std::path::PathBuf;
use std::sync::Arc;
use std::time::Duration;

use futures_util::{SinkExt, StreamExt};
use lobby::config::{Config, Tls};
use lobby::serve::{self, OWN_NAME, Server};
use serde_json::{Value, json};
use tokio::io::{AsyncReadExt, AsyncWriteExt};
use tokio::net::{TcpStream, UdpSocket};
use tokio::time::timeout;
use tokio_rustls::TlsConnector;
use tokio_rustls::rustls::pki_types::pem::PemObject;
use tokio_rustls::rustls::pki_types::{CertificateDer, ServerName};
use tokio_rustls::rustls::{ClientConfig, RootCertStore};
use tokio_tungstenite::WebSocketStream;
use tokio_tungstenite::tungstenite::{ClientRequestBuilder, Message};

const LONG: Duration = Duration::from_secs(10);

struct Folder(PathBuf);

impl Folder {
    fn new() -> Self {
        let path = std::env::temp_dir().join(format!("lobby-test-{}", lobby::store::random_text(6)));
        std::fs::create_dir_all(&path).unwrap();
        Self(path)
    }
}

impl Drop for Folder {
    fn drop(&mut self) {
        let _ = std::fs::remove_dir_all(&self.0);
    }
}

async fn begin(folder: &Folder, change: impl FnOnce(&mut Config)) -> (Server, u16) {
    let mut config = Config { listen: "[::]:0".parse().unwrap(), registrations_per_hour: 0, logins_per_minute: 0, data: folder.0.clone(), ..Config::default() };
    change(&mut config);
    let server = serve::start(config).await.unwrap();
    let port = server.address.port();
    (server, port)
}

async fn ask_plainly(port: u16, path: &str) -> String {
    let mut stream = TcpStream::connect(("127.0.0.1", port)).await.unwrap();
    stream.write_all(format!("GET {path} HTTP/1.1\r\nHost: x\r\n\r\n").as_bytes()).await.unwrap();
    let mut text = String::new();
    timeout(LONG, stream.read_to_string(&mut text)).await.unwrap().unwrap();
    text
}

struct Game<S>(WebSocketStream<S>);

impl<S: tokio::io::AsyncRead + tokio::io::AsyncWrite + Unpin> Game<S> {
    async fn begin(stream: S, forwarded: &str) -> Self {
        let request = ClientRequestBuilder::new("ws://lobby/".parse().unwrap()).with_header("X-Forwarded-For", forwarded);
        let mut game = Self(tokio_tungstenite::client_async(request, stream).await.unwrap().0);
        assert_eq!(game.get("hello").await["protocol"], 1);
        game.say(json!({"do": "hello", "protocol": 1, "version": "1.1.0"})).await;
        game
    }

    async fn say(&mut self, message: Value) {
        self.0.send(Message::text(message.to_string())).await.unwrap();
    }

    async fn get(&mut self, is: &str) -> Value {
        timeout(LONG, async {
            loop {
                match self.0.next().await {
                    Some(Ok(Message::Text(text))) => {
                        let message: Value = serde_json::from_str(text.as_str()).unwrap();
                        if message["is"] == is {
                            return message;
                        }
                    }
                    Some(Ok(_)) => {}
                    end => panic!("waited for {is}, but {end:?}"),
                }
            }
        })
        .await
        .unwrap_or_else(|_| panic!("no {is}"))
    }

    async fn register(&mut self, name: &str) -> Value {
        self.say(json!({"do": "terms"})).await;
        let terms = self.get("terms").await["version"].clone();
        self.say(json!({"do": "register", "name": name, "password": "password-1", "terms": terms})).await;
        self.get("in").await
    }
}

#[expect(deprecated)]
async fn encrypted(port: u16) -> tokio_rustls::client::TlsStream<TcpStream> {
    let answer = ask_plainly(port, "/certificate").await;
    let certificate = CertificateDer::from_pem_slice(answer.split_once("\r\n\r\n").unwrap().1.as_bytes()).unwrap();
    let mut roots = RootCertStore::empty();
    roots.add(certificate).unwrap();
    let config = ClientConfig::builder_with_provider(Arc::new(tokio_rustls::rustls::crypto::ring::default_provider())).with_safe_default_protocol_versions().unwrap().with_root_certificates(roots).with_no_client_auth();
    let stream = TcpStream::connect(("127.0.0.1", port)).await.unwrap();
    TlsConnector::from(Arc::new(config)).connect(ServerName::try_from(OWN_NAME).unwrap(), stream).await.unwrap()
}

fn datagram(kind: u8, key: &Value, data: &[u8]) -> Vec<u8> {
    let key = key.as_str().unwrap();
    let mut bytes = vec![b'Z', kind];
    bytes.extend((0..16).map(|i| u8::from_str_radix(&key[2 * i..2 * i + 2], 16).unwrap()));
    bytes.extend(data);
    bytes
}

#[tokio::test]
async fn games_meet_through_an_encrypted_server() {
    let folder = Folder::new();
    let (server, port) = begin(&folder, |_| {}).await;
    assert!(ask_plainly(port, "/health").await.starts_with("HTTP/1.1 200"));
    assert!(ask_plainly(port, "/").await.starts_with("HTTP/1.1 426"));
    let mut anna = Game::begin(encrypted(port).await, "9.9.9.9").await;
    let mut bert = Game::begin(encrypted(port).await, "9.9.9.9").await;
    anna.register("Anna").await;
    bert.register("Bert").await;
    let facts = json!({"title": "A match", "version": "1.1.0", "kind": "random", "map": "random/mainland", "size": 256});
    anna.say(json!({"do": "host", "facts": facts, "port": 1})).await;
    let hosting = anna.get("hosting").await;
    let id = bert.get("match").await["match"]["id"].clone();
    // Both show their outside address with a datagram.
    let (one, other) = (UdpSocket::bind("127.0.0.1:0").await.unwrap(), UdpSocket::bind("127.0.0.1:0").await.unwrap());
    one.connect(("127.0.0.1", port)).await.unwrap();
    other.connect(("127.0.0.1", port)).await.unwrap();
    one.send(&datagram(1, &hosting["token"], &[])).await.unwrap();
    assert_eq!(anna.get("outside").await["port"], one.local_addr().unwrap().port());
    bert.say(json!({"do": "join", "id": id, "port": 1})).await;
    let joining = bert.get("joining").await;
    other.send(&datagram(1, &joining["token"], &[])).await.unwrap();
    let knock = anna.get("knock").await;
    anna.say(json!({"do": "answer", "ticket": knock["ticket"]})).await;
    let (first, second) = (anna.get("way").await, bert.get("way").await);
    assert_eq!(second["addresses"], json!([["127.0.0.1", one.local_addr().unwrap().port()]]));
    // The way through the server, in both directions.
    let mut buffer = [0u8; 2000];
    for (socket, key) in [(&one, &first["relay"]), (&other, &second["relay"])] {
        socket.send(&datagram(2, key, &[])).await.unwrap();
        // The server wants to be sure that somebody is there.
        let size = timeout(LONG, socket.recv(&mut buffer)).await.unwrap().unwrap();
        assert_eq!((size, &buffer[..2]), (18, &b"Z\x05"[..]));
        socket.send(&buffer[..size]).await.unwrap();
    }
    for (from, key, to, data) in [(&other, &second["relay"], &one, vec![7u8; 1420]), (&one, &first["relay"], &other, b"hello".to_vec())] {
        tokio::time::sleep(Duration::from_millis(50)).await;
        from.send(&datagram(2, key, &data)).await.unwrap();
        let size = timeout(LONG, to.recv(&mut buffer)).await.unwrap().unwrap();
        assert_eq!(&buffer[..size], data);
    }
    // Strangers are not answered.
    other.send(b"Z\x02nonsense nonsense nonsense").await.unwrap();
    assert!(timeout(Duration::from_millis(200), other.recv(&mut buffer)).await.is_err());
    server.stop().await;
    assert_eq!(anna.get("out").await["why"], "restart");
}

#[tokio::test]
async fn strangers_cannot_take_all_places() {
    let folder = Folder::new();
    let (server, port) = begin(&folder, |c| {
        c.tls = Tls::Off;
        c.connections = 6;
    })
    .await;
    let connect = async || TcpStream::connect(("127.0.0.1", port)).await.unwrap();
    // Three of the six places are for people who have logged in.
    let mut people = Vec::new();
    for name in ["Anna", "Bert", "Carl"] {
        let mut game = Game::begin(connect().await, "").await;
        game.register(name).await;
        people.push(game);
    }
    let mut strangers = Vec::new();
    for _ in 0..3 {
        strangers.push(Game::begin(connect().await, "").await);
    }
    drop(people);
    tokio::time::sleep(Duration::from_millis(300)).await;
    let request = || ClientRequestBuilder::new("ws://lobby/".parse().unwrap());
    assert!(tokio_tungstenite::client_async(request(), connect().await).await.is_err());
    // Pings are answered, but not without end.
    let mut one = strangers.pop().unwrap();
    for _ in 0..40 {
        let _ = one.0.send(Message::Ping(vec![1].into())).await;
    }
    let end = timeout(LONG, async { while let Some(Ok(_)) = one.0.next().await {} }).await;
    assert!(end.is_ok());
    Game::begin(connect().await, "").await.register("Dora").await;
    server.stop().await;
}

#[tokio::test]
async fn a_proxy_can_encrypt_instead() {
    let folder = Folder::new();
    let (server, port) = begin(&folder, |c| {
        c.tls = Tls::Off;
        c.proxies = vec!["127.0.0.1".into()];
        c.connections_per_address = 2;
        c.registrations_per_hour = 1;
    })
    .await;
    assert!(ask_plainly(port, "/health").await.ends_with("ok\n"));
    let connect = async |forwarded: &str| Game::begin(TcpStream::connect(("127.0.0.1", port)).await.unwrap(), forwarded).await;
    // Two people behind the proxy have different addresses; what they invent before that does not count.
    connect("1.1.1.1, 2.2.2.2").await.register("Anna").await;
    connect("2.2.2.3").await.register("Bert").await;
    let mut carl = connect("5.5.5.5, 2.2.2.2").await;
    carl.say(json!({"do": "terms"})).await;
    let terms = carl.get("terms").await["version"].clone();
    carl.say(json!({"do": "register", "name": "Carl", "password": "password-1", "terms": terms})).await;
    assert_eq!(carl.get("no").await["why"], "too_many_accounts");
    server.stop().await;
}

#[tokio::test]
async fn many_people_at_once() {
    const PEOPLE: usize = 60;
    let folder = Folder::new();
    let (server, port) = begin(&folder, |c| {
        c.tls = Tls::Off;
        c.connections_per_address = 1000;
    })
    .await;
    let mut all = Vec::new();
    for number in 0..PEOPLE {
        all.push(tokio::spawn(async move {
            let mut game = Game::begin(TcpStream::connect(("127.0.0.1", port)).await.unwrap(), "").await;
            game.register(&format!("person-{number}")).await;
            game.say(json!({"do": "say", "text": format!("I am {number}")})).await;
            game
        }));
    }
    let mut games = Vec::new();
    for task in all {
        games.push(timeout(Duration::from_secs(60), task).await.unwrap().unwrap());
    }
    games[0].say(json!({"do": "say", "text": "the last line"})).await;
    for game in &mut games {
        while game.get("said").await["text"] != "the last line" {}
    }
    server.stop().await;
}
