//! Prepares a match on its own thread: creates or reads the map, places everything and wakes the computer players.
use crate::runner::Table;
use ai::{Computers, computer_players};
use data::map::Map;
use godot::prelude::*;
use sim::setup::{self, Settings};
use std::path::PathBuf;
use std::sync::{Arc, Mutex};
use std::thread::JoinHandle;

/// How far a random map is, as part of everything.
const SHARE_OF_MAP: f64 = 0.7;

#[derive(Clone, Default)]
struct Progress {
    share: f64,
    step: String,
}

pub struct Ready {
    pub map: Arc<Map>,
    pub table: Table,
    /// The map was created now and exists nowhere else.
    pub made: bool,
    /// What the match really goes by, as JSON.
    pub settings: String,
}

/// What has to be prepared.
struct Plan {
    data: PathBuf,
    /// Path of a map without its ending, or `random/<name>`.
    map: String,
    settings: String,
    /// State of a stored match, map of a stored or somebody else's match.
    state: Vec<u8>,
    map_bytes: Vec<u8>,
    computers: bool,
}

impl Plan {
    fn carry_out(self, tell: &(dyn Fn(f64, &str) + Sync)) -> Result<Ready, String> {
        let root = self.data.join("simulation");
        let script = self.map.strip_prefix("random/");
        tell(0.02, "load.step.map");
        let map = if !self.map_bytes.is_empty() {
            Map::from_bytes(&self.map_bytes).map_err(|e| e.to_string())?
        } else if let Some(script) = script {
            let settings: serde_json::Value = serde_json::from_str(&self.settings).map_err(|e| e.to_string())?;
            let request = maps::Request {
                script: script.to_owned(),
                size: settings["Size"].as_u64().unwrap_or(256) as usize,
                seed: settings["Seed"].as_u64().unwrap_or(0) as u32,
                settings,
            };
            maps::generate(&self.data, &request, &|percent, step| tell(0.03 + f64::from(percent) / 100.0 * (SHARE_OF_MAP - 0.03), step))?
        } else {
            Map::load(&PathBuf::from(&self.map)).map_err(|e| e.to_string())?
        };
        tell(SHARE_OF_MAP, "load.step.build");
        // A script decides what was left to chance, so its map knows more than the wishes.
        let decided = if self.settings.is_empty() || script.is_some() && self.map_bytes.is_empty() { map.settings.clone() } else { self.settings.clone() };
        let settings = Settings::read(&decided)?;
        let mut game = setup::start(&root, &map, &settings)?;
        game.world.events.clear();
        tell(0.9, "load.step.people");
        let players = if self.computers { computer_players(&settings) } else { Vec::new() };
        let computers = (!players.is_empty()).then(|| Computers::new(&game.world, &players, u64::from(settings.seed)));
        let restored = !self.state.is_empty();
        let table = Table::new(game, computers, !restored);
        if restored {
            table.restore(&self.state)?;
        }
        tell(1.0, "load.step.people");
        Ok(Ready { map: Arc::new(map), table, made: script.is_some() || !self.map_bytes.is_empty(), settings: decided })
    }
}

#[derive(GodotClass)]
#[class(init, base = RefCounted)]
pub struct Preparation {
    progress: Arc<Mutex<Progress>>,
    worker: Option<JoinHandle<Result<Ready, String>>>,
    base: Base<RefCounted>,
}

impl Preparation {
    /// Waits for the end.
    pub fn take(&mut self) -> Result<Ready, String> {
        let worker = self.worker.take().ok_or("nothing has been prepared")?;
        worker.join().unwrap_or_else(|panic| {
            let text = panic.downcast_ref::<String>().cloned().or_else(|| panic.downcast_ref::<&str>().map(|t| (*t).to_owned()));
            Err(text.unwrap_or_else(|| "the match could not be prepared".to_owned()))
        })
    }
}

#[godot_api]
impl Preparation {
    /// Begin. `map` is the path of a map without its ending or `random/<name>`; `map_bytes` is used instead if it is not empty.
    /// `settings` are those of the map if empty. `computers` tells whether the computer players think on this computer.
    #[func]
    fn begin(&mut self, data: GString, map: GString, settings: GString, state: PackedByteArray, map_bytes: PackedByteArray, computers: bool) {
        let plan = Plan { data: PathBuf::from(data.to_string()), map: map.to_string(), settings: settings.to_string(), state: state.to_vec(), map_bytes: map_bytes.to_vec(), computers };
        let progress = self.progress.clone();
        *progress.lock().unwrap() = Progress::default();
        let work = move || plan.carry_out(&|share, step| *progress.lock().unwrap() = Progress { share, step: step.to_owned() });
        // Some scripts for random maps need more room than threads usually get.
        self.worker = std::thread::Builder::new().name("preparation".to_owned()).stack_size(32 << 20).spawn(work).ok();
    }

    #[func]
    fn finished(&self) -> bool {
        self.worker.as_ref().is_none_or(JoinHandle::is_finished)
    }

    /// From 0 to 1.
    #[func]
    fn share(&self) -> f64 {
        self.progress.lock().unwrap().share
    }

    /// What happens at the moment.
    #[func]
    fn step(&self) -> GString {
        GString::from(&self.progress.lock().unwrap().step)
    }
}
