//! The program of the operator: runs the server, or changes something in its database, also while it runs.

use std::path::{Path, PathBuf};
use std::process::ExitCode;

use lobby::config::{Config, Tls};
use lobby::hub::{code_of, new_code};
use lobby::store::{ADMINISTRATOR, Account, MODERATOR, PLAYER, Store, random_text};
use lobby::{password, serve};

const HELP: &str = "Server of the Zero Aeterna game lobby

zero-aeterna-lobby [--data <folder>] [command]

Without a command the server runs. Settings are in the file lobby.toml in the folder,
which is the current one or the one in the variable LOBBY_DATA.

  role <name> <player|moderator|administrator>
  accounts [part of the name]
  password <name>                     give somebody a new password and a new recovery code
  delete <name>                       delete an account
  ban <name> [minutes] [reason]       0 minutes means for good
  unban <name>
  mute <name> [minutes] [reason]
  unmute <name>
  log [lines]
  backup <file>                       copy the database while the server runs
  certificate                         show the certificate that the server has made itself
  version
";

fn main() -> ExitCode {
    let mut words: Vec<String> = std::env::args().skip(1).collect();
    let mut data = PathBuf::from(std::env::var("LOBBY_DATA").unwrap_or_else(|_| ".".into()));
    if words.first().is_some_and(|w| w == "--data") && words.len() >= 2 {
        data = PathBuf::from(&words[1]);
        words.drain(..2);
    }
    let words: Vec<&str> = words.iter().map(String::as_str).collect();
    let result = match words.as_slice() {
        [] | ["run"] => run(&data),
        ["help" | "--help" | "-h"] => {
            print!("{HELP}");
            Ok(())
        }
        ["version" | "--version"] => {
            println!("{}", env!("CARGO_PKG_VERSION"));
            Ok(())
        }
        ["certificate"] => Config::load(&data).and_then(|c| serve::certificate(&c)).map(|(certificate, _)| {
            print!("{certificate}");
            eprintln!("Fingerprint: {}", serve::fingerprint(&certificate));
        }),
        other => command(&data, other),
    };
    match result {
        Ok(()) => ExitCode::SUCCESS,
        Err(error) => {
            eprintln!("{error}");
            ExitCode::FAILURE
        }
    }
}

fn run(data: &Path) -> Result<(), String> {
    let config = Config::load(data)?;
    let runtime = tokio::runtime::Builder::new_multi_thread().enable_all().build().map_err(|e| e.to_string())?;
    runtime.block_on(async {
        let (tls, open) = (config.tls, config.registration);
        let own = if tls == Tls::Own { serve::fingerprint(&serve::certificate(&config)?.0) } else { String::new() };
        let server = serve::start(config).await?;
        println!("The lobby listens at {} (TCP and UDP), encryption: {tls:?}, new accounts: {open}", server.address);
        if !own.is_empty() {
            println!("Fingerprint of its certificate, which players see at their first visit: {own}");
        }
        until_stopped().await;
        println!("The lobby stops.");
        server.stop().await;
        Ok(())
    })
}

async fn until_stopped() {
    #[cfg(unix)]
    {
        use tokio::signal::unix::{SignalKind, signal};
        if let Ok(mut end) = signal(SignalKind::terminate()) {
            tokio::select! {
                _ = end.recv() => {}
                _ = tokio::signal::ctrl_c() => {}
            }
            return;
        }
    }
    let _ = tokio::signal::ctrl_c().await;
}

fn command(data: &Path, words: &[&str]) -> Result<(), String> {
    let path = data.join("lobby.sqlite");
    if !path.exists() {
        return Err(format!("there is no database in {} yet; start the server once, or name its folder with --data", data.display()));
    }
    let store = Store::open(&path)?;
    let now = serve::milliseconds() / 1000;
    let text = |e: lobby::store::Error| e.to_string();
    let find = |name: &str| -> Result<Account, String> { store.find(name).map_err(text)?.ok_or_else(|| format!("nobody is called {name}")) };
    let until = |minutes: &str| -> Result<Option<i64>, String> {
        let minutes: i64 = minutes.parse().map_err(|_| format!("{minutes} is not a number of minutes"))?;
        Ok((minutes > 0).then(|| now + minutes.min(60 * 24 * 3650) * 60))
    };
    let log = |what: &str, whom: &str, more: &str| store.log(now, "operator", what, whom, more).map_err(text);
    match words {
        ["role", name, role] => {
            let number = match *role {
                "player" => PLAYER,
                "moderator" => MODERATOR,
                "administrator" => ADMINISTRATOR,
                _ => return Err("the role has to be player, moderator or administrator".into()),
            };
            let account = find(name)?;
            store.set_role(account.id, number).map_err(text)?;
            log("role", &account.name, role)?;
            println!("{} is {role} now", account.name);
        }
        ["accounts", rest @ ..] => {
            for a in store.accounts(rest.first().unwrap_or(&"")).map_err(text)? {
                let role = ["", " moderator", " administrator"].get(usize::from(a.role)).unwrap_or(&"");
                println!("{}{role}, rating {}, {} rated matches, last seen {} days ago", a.name, a.rating.map_or("-".into(), |r| r.to_string()), a.played, (now - a.seen) / 86400);
            }
        }
        ["password", name] => {
            let account = find(name)?;
            let (new, code) = (random_text(8), new_code());
            store.set_secret(account.id, &password::make(&new)?).map_err(text)?;
            store.set_recovery(account.id, &code_of(&code)).map_err(text)?;
            log("password", &account.name, "")?;
            println!("The new password of {} is {new}\nThe new recovery code is {code}\nWhoever was logged in with the old ones is logged out.", account.name);
        }
        ["delete", name] => {
            let account = find(name)?;
            store.delete(&account).map_err(text)?;
            println!("{} is deleted; the name cannot be used again", account.name);
        }
        [what @ ("ban" | "mute"), name, rest @ ..] => {
            let account = find(name)?;
            let (minutes, reason) = rest.split_first().map_or(("0", String::new()), |(m, r)| (*m, r.join(" ")));
            store.punish(account.id, *what == "ban", until(minutes)?, &reason, "", now).map_err(text)?;
            log(what, &account.name, &format!("{minutes} {reason}"))?;
            println!("done");
        }
        [what @ ("unban" | "unmute"), name] => {
            let account = find(name)?;
            if !store.pardon(account.id, *what == "unban").map_err(text)? {
                return Err("there was nothing to undo".into());
            }
            log(what, &account.name, "")?;
            println!("done");
        }
        ["log", rest @ ..] => {
            let count = rest.first().and_then(|n| n.parse().ok()).unwrap_or(50);
            for l in store.log_lines(count).map_err(text)?.iter().rev() {
                println!("{} minutes ago: {} {} {} {}", (now - l.at) / 60, l.who, l.what, l.whom, l.text);
            }
        }
        ["backup", file] => {
            store.backup(Path::new(file))?;
            println!("copied to {file}");
        }
        _ => return Err(format!("unknown command\n\n{HELP}")),
    }
    Ok(())
}
