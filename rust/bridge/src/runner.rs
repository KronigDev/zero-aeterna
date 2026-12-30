//! Runs a match on its own thread, so that a long turn never holds up a frame. The computer players think there as well,
//! after the picture of a turn has been handed over.
use crate::painter::{Frame, News, Painter};
use crate::recording::{Recorder, Recording};
use ai::Computers;
use ai::chat::{Audience, Message, Parameter};
use serde::{Deserialize, Serialize};
use sim::commands::Command;
use sim::setup::Match;
use sim::world::World;
use std::sync::mpsc::{Receiver, Sender, channel};
use std::sync::{Arc, Mutex, MutexGuard, RwLock, RwLockWriteGuard};
use std::time::Instant;

/// While watching a recording its state is kept this often, in turns, to be able to go back.
const KEEP_EVERY: u64 = 300;
/// The same for a match in which one can go back in time, and how many states are kept there.
const WARP_EVERY: u64 = 10;
const WARP_MOST: usize = 150;
/// Turns between two checksums of a match in a network.
const CHECK_EVERY: u64 = 25;
/// Audience of a message in the news: everybody or all allies.
pub const TO_ALL: u8 = 255;
pub const TO_ALLIES: u8 = 254;

/// What everybody wants in a turn.
pub type Orders = Vec<(u8, Command)>;

pub enum Request {
    /// The orders for the next turn, or for several ones if time passes so quickly that not all of them can be shown.
    Turn(Vec<Orders>),
    /// The computer players look at the last turn. It happens at the latest before the next one.
    Think,
    View(Option<u8>),
    /// Show a recording from this turn on.
    Jump(u64),
    /// Whether one wants to be able to go back in time in a running match.
    Warp(bool),
    /// Go back to the last kept state of a running match.
    Rewind,
    /// End of the match for the recording.
    Finish,
}

/// The computer players and what they want to do next.
#[derive(Default)]
pub struct Brain {
    pub computers: Option<Computers>,
    pub orders: Vec<(u8, Command)>,
    pub said: Vec<(u8, Message)>,
    /// How long they needed the last time, in milliseconds.
    pub milliseconds: f64,
    /// They have not looked at the last turn yet.
    due: bool,
}

/// What the thread shares with the display.
pub struct Table {
    pub game: RwLock<Match>,
    /// Locked from the beginning of a turn until all have thought about it. Always lock it before the game.
    pub brain: Mutex<Brain>,
}

/// Everything about a match that has to be stored.
#[derive(Serialize, Deserialize)]
struct Kept {
    world: Vec<u8>,
    computers: Option<Vec<u8>>,
    orders: Vec<(u8, Command)>,
}

fn turn_of(world: &World) -> u64 {
    world.time / (sim::TURN_MS as u64 * 1000)
}

impl Table {
    /// At the beginning of a match the computer players look around; one that goes on has their orders already.
    pub fn new(game: Match, computers: Option<Computers>, begins: bool) -> Self {
        let mut brain = Brain { computers, due: begins, ..Brain::default() };
        brain.think(&game);
        Self { game: RwLock::new(game), brain: Mutex::new(brain) }
    }

    pub fn brain(&self) -> MutexGuard<'_, Brain> {
        self.brain.lock().unwrap_or_else(|e| e.into_inner())
    }

    pub fn save(&self) -> Result<Vec<u8>, String> {
        let mut brain = self.brain();
        let game = self.game.read().unwrap_or_else(|e| e.into_inner());
        brain.think(&game);
        let kept = Kept { world: game.world.save()?, computers: brain.computers.as_ref().map(Computers::save), orders: brain.orders.clone() };
        postcard::to_stdvec(&kept).map_err(|e| e.to_string())
    }

    /// The state for somebody who joins a running match: the number of turns and the world, without the computer players.
    pub fn save_for_guest(&self) -> Result<(u64, Vec<u8>), String> {
        let _brain = self.brain();
        let game = self.game.read().unwrap_or_else(|e| e.into_inner());
        let kept = Kept { world: game.world.save()?, computers: None, orders: Vec::new() };
        Ok((turn_of(&game.world), postcard::to_stdvec(&kept).map_err(|e| e.to_string())?))
    }

    pub fn restore(&self, bytes: &[u8]) -> Result<(), String> {
        let kept: Kept = postcard::from_bytes(bytes).map_err(|e| e.to_string())?;
        let mut brain = self.brain();
        self.game.write().unwrap_or_else(|e| e.into_inner()).world.restore(&kept.world)?;
        if let (Some(computers), Some(bytes)) = (&mut brain.computers, &kept.computers) {
            computers.restore(bytes)?;
        }
        brain.orders = kept.orders;
        brain.said.clear();
        brain.due = false;
        Ok(())
    }
}

impl Brain {
    fn think(&mut self, game: &Match) {
        if std::mem::take(&mut self.due) && let Some(computers) = &mut self.computers {
            let start = Instant::now();
            self.orders = computers.think(&game.world);
            self.milliseconds = start.elapsed().as_secs_f64() * 1000.0;
            self.said.extend(computers.take_messages());
        }
    }
}

pub struct Runner {
    pub table: Arc<Table>,
    requests: Sender<Request>,
    pub frames: Receiver<Frame>,
    /// Orders of the computer players, if somebody else has to hand them out.
    pub thoughts: Receiver<Orders>,
}

/// What the thread owns.
struct Worker {
    table: Arc<Table>,
    painter: Painter,
    number: u64,
    recorder: Option<Recorder>,
    recording: Option<Recording>,
    /// Compressed states of a recording that is being watched.
    kept: Vec<(u64, Vec<u8>)>,
    warps: bool,
    /// The computer players do not act by themselves.
    relays: bool,
    /// Others take part, so from time to time everybody makes sure that all see the same match.
    checks: bool,
    results: Sender<Frame>,
    thoughts: Sender<Orders>,
}

/// How a match runs.
#[derive(Default)]
pub struct Manner {
    pub viewer: Option<u8>,
    pub recorder: Option<Recorder>,
    pub recording: Option<Recording>,
    pub relays: bool,
    pub checks: bool,
}

/// Whoever only prepares something lets the thread with the pictures go first. Otherwise a turn that keeps all cores busy
/// would be seen as a jerk.
pub fn step_back() {
    #[cfg(windows)]
    let lower = thread_priority::ThreadPriority::Os(thread_priority::WinAPIThreadPriority::BelowNormal.into());
    #[cfg(not(windows))]
    let lower = thread_priority::ThreadPriority::Min;
    let _ = thread_priority::set_current_thread_priority(lower);
}

impl Runner {
    pub fn start(table: Table, manner: Manner) -> (Self, Frame) {
        let table = Arc::new(table);
        let mut painter = Painter::default();
        painter.viewer = manner.viewer;
        let (first, number) = {
            let game = table.game.read().unwrap_or_else(|e| e.into_inner());
            let number = turn_of(&game.world);
            (painter.paint(&game.world, number), number)
        };
        let ((requests, orders), (results, frames), (sender, thoughts)) = (channel(), channel(), channel());
        let worker = Worker { table: table.clone(), painter, number, recorder: manner.recorder, recording: manner.recording, kept: Vec::new(), warps: false, relays: manner.relays, checks: manner.checks, results, thoughts: sender };
        std::thread::Builder::new().name("simulation".to_owned()).spawn(move || worker.work(&orders)).expect("the system has to allow another thread");
        (Self { table, requests, frames, thoughts }, first)
    }

    pub fn request(&self, request: Request) {
        let _ = self.requests.send(request);
    }
}

impl Worker {
    /// Ends by itself as soon as the display is gone.
    fn work(mut self, requests: &Receiver<Request>) {
        step_back();
        self.keep();
        while let Ok(request) = requests.recv() {
            let going = match request {
                Request::View(viewer) => {
                    self.painter.viewer = viewer;
                    true
                }
                Request::Turn(turns) => self.turn(turns),
                Request::Think => self.think(),
                Request::Jump(turn) => self.jump(turn),
                Request::Warp(on) => {
                    self.warps = on && self.recording.is_none();
                    if !self.warps && self.recording.is_none() {
                        self.kept.clear();
                    }
                    self.keep();
                    true
                }
                Request::Rewind => self.rewind(),
                Request::Finish => {
                    self.finish();
                    true
                }
            };
            if !going {
                break;
            }
        }
        self.finish();
    }

    fn finish(&mut self) {
        if let Some(mut recorder) = self.recorder.take() {
            let game = self.table.game.read().unwrap_or_else(|e| e.into_inner());
            recorder.finish(self.number, game.world.checksum());
        }
    }

    /// Returns false if nobody is interested any more.
    fn turn(&mut self, turns: Vec<Orders>) -> bool {
        let start = Instant::now();
        let table = self.table.clone();
        let mut brain = table.brain();
        let mut game = table.game.write().unwrap_or_else(|e| e.into_inner());
        let count = turns.len().max(1) as f64;
        for (turn, mut orders) in turns.into_iter().enumerate() {
            if turn > 0 {
                self.painter.skip(&game.world);
            }
            brain.think(&game);
            if self.relays {
                self.relay(&mut brain);
            } else {
                orders.append(&mut brain.orders);
            }
            self.step(&mut game, &mut brain, orders);
        }
        let game = RwLockWriteGuard::downgrade(game);
        let mut frame = self.painter.paint(&game.world, self.number);
        frame.news.extend(brain.said.drain(..).filter(|(from, message)| self.reads(&game, *from, message)).map(|(from, message)| said(from, &message)));
        frame.milliseconds = start.elapsed().as_secs_f64() * 1000.0 / count;
        if self.checks && self.number.is_multiple_of(CHECK_EVERY) {
            frame.checksum = Some(game.world.checksum());
        }
        if self.results.send(frame).is_err() {
            return false;
        }
        drop((game, brain));
        self.keep();
        true
    }

    fn think(&mut self) -> bool {
        let mut brain = self.table.brain();
        let game = self.table.game.read().unwrap_or_else(|e| e.into_inner());
        brain.think(&game);
        if self.relays {
            self.relay(&mut brain);
        }
        true
    }

    fn relay(&self, brain: &mut Brain) {
        if !brain.orders.is_empty() {
            let _ = self.thoughts.send(std::mem::take(&mut brain.orders));
        }
    }

    fn step(&mut self, game: &mut Match, brain: &mut Brain, mut orders: Vec<(u8, Command)>) {
        let world = &mut game.world;
        world.events.clear();
        let (players, side) = (world.players.len(), world.ground.side());
        orders.retain_mut(|(player, order)| usize::from(*player) < players && order.tidy(side));
        if let Some(entry) = self.recording.as_ref().and_then(|r| r.entries.get(&self.number)) {
            if entry.checksum.is_some_and(|c| c != world.checksum()) {
                eprintln!("the recording has left its way before turn {}", self.number);
            }
            orders.extend(entry.orders.iter().cloned());
        }
        if let Some(recorder) = &mut self.recorder {
            let checksum = Recorder::wants_checksum(self.number).then(|| world.checksum());
            recorder.write(self.number, &orders, checksum);
        }
        for (player, order) in &orders {
            if let Some(computers) = &mut brain.computers {
                computers.hear(*player, order);
            }
            self.painter.hear(world, *player, order);
            world.command(*player, order);
        }
        world.step();
        brain.due = true;
        self.number += 1;
    }

    /// Whether the player at this computer gets to read a message.
    fn reads(&self, game: &Match, from: u8, message: &Message) -> bool {
        let Some(viewer) = self.painter.viewer else { return true };
        match message.to {
            Audience::All => true,
            Audience::Allies => game.world.players.get(usize::from(from)).is_some_and(|p| p.stances.get(usize::from(viewer)).is_some_and(|s| *s > 0)),
            Audience::Player(to) => to == viewer,
        }
    }

    /// Keep the state of a recording from time to time.
    fn keep(&mut self) {
        let every = if self.recording.is_some() { KEEP_EVERY } else { WARP_EVERY };
        if self.recording.is_none() && !self.warps || !self.number.is_multiple_of(every) && !self.kept.is_empty() || self.kept.iter().any(|(turn, _)| *turn == self.number) {
            return;
        }
        if let Ok(state) = self.table.save() {
            self.kept.push((self.number, lz4_flex::block::compress_prepend_size(&state)));
            if self.warps && self.kept.len() > WARP_MOST {
                self.kept.remove(0);
            }
        }
    }

    /// Go back to the last state that is at least a second old, so that one gets further by doing it again.
    fn rewind(&mut self) -> bool {
        while self.kept.len() > 1 && self.kept.last().is_some_and(|(turn, _)| *turn + 5 > self.number) {
            self.kept.pop();
        }
        if let Some((turn, state)) = self.kept.last() {
            let restored = lz4_flex::block::decompress_size_prepended(state).map_err(|e| e.to_string()).and_then(|state| self.table.restore(&state));
            match restored {
                Ok(()) => {
                    self.number = *turn;
                    // What has been recorded would no longer lead to this match.
                    self.recorder = None;
                }
                Err(problem) => eprintln!("going back: {problem}"),
            }
        }
        self.show_jump(false)
    }

    /// Go to another moment of a recording: back to a kept state and forward from there without showing anything.
    fn jump(&mut self, turn: u64) -> bool {
        let turn = turn.min(self.recording.as_ref().map_or(0, |r| r.last));
        let near = self.kept.iter().filter(|(kept, _)| *kept <= turn).max_by_key(|(kept, _)| *kept);
        if let Some((kept, state)) = near && (*kept > self.number || turn < self.number) {
            let restored = lz4_flex::block::decompress_size_prepended(state).map_err(|e| e.to_string()).and_then(|state| self.table.restore(&state));
            match restored {
                Ok(()) => self.number = *kept,
                Err(problem) => eprintln!("going back: {problem}"),
            }
        }
        let table = self.table.clone();
        let mut shown = Instant::now();
        while self.number < turn {
            {
                let mut brain = table.brain();
                let mut game = table.game.write().unwrap_or_else(|e| e.into_inner());
                self.step(&mut game, &mut brain, Vec::new());
            }
            self.keep();
            // A long way is shown like in time lapse.
            if shown.elapsed().as_millis() > 100 && self.number < turn {
                shown = Instant::now();
                if !self.show_jump(true) {
                    return false;
                }
            }
        }
        self.show_jump(false)
    }

    fn show_jump(&mut self, on_the_way: bool) -> bool {
        self.painter.forget();
        let game = self.table.game.read().unwrap_or_else(|e| e.into_inner());
        let mut frame = self.painter.paint(&game.world, self.number);
        frame.news.clear();
        frame.jumped = true;
        frame.on_the_way = on_the_way;
        self.results.send(frame).is_ok()
    }
}

/// A message of a computer player with what its placeholders stand for as JSON.
fn said(from: u8, message: &Message) -> News {
    let parameters: serde_json::Map<String, serde_json::Value> = message.parameters.iter().map(|(name, value)| {
        let value = match value {
            Parameter::Player(number) => serde_json::json!({ "player": number }),
            Parameter::Resource(number) => serde_json::json!({ "resource": sim::kind::RESOURCES[usize::from(*number)] }),
            Parameter::Number(number) => serde_json::json!(number),
        };
        ((*name).to_owned(), value)
    }).collect();
    let to = match message.to {
        Audience::All => TO_ALL,
        Audience::Allies => TO_ALLIES,
        Audience::Player(number) => number,
    };
    News { what: "said", player: from, to, text: serde_json::json!({ "text": message.text, "parameters": parameters }).to_string(), ..News::default() }
}
