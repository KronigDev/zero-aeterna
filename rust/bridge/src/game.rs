//! A running match as Godot sees it: clock, orders and questions.
use crate::borders::{self, Ribbons};
use crate::facts;
use crate::painter::{Frame, News, TURN_SECONDS, countdown};
use crate::preparation::Preparation;
use crate::recording::{Recorder, Recording};
use crate::runner::{Manner, Orders, Request, Runner};
use crate::stage::Stage;
use data::map::Map;
use godot::classes::{Image, image};
use godot::prelude::*;
use sim::commands::Command;
use sim::fixed::{Fixed, Vec2};
use sim::ground::Use;
use sim::kind::RESOURCES;
use sim::obstacles::Id;
use sim::path;
use sim::world::World;
use std::collections::VecDeque;
use std::hash::{DefaultHasher, Hasher};
use std::path::Path;
use std::sync::Arc;
use std::sync::mpsc::TryRecvError;

/// The next turn is calculated this long before it is needed, so that orders take effect as soon as possible.
const LEAD_SECONDS: f64 = 0.045;
/// More orders of one guest do not fit into a turn.
const MOST_ORDERS: usize = 2000;

fn place(v: Vector3) -> Vec2 {
    Vec2::new(fixed(v.x), fixed(-v.z))
}

fn fixed(value: f32) -> Fixed {
    Fixed((f64::from(value) * 65536.0).round() as i32)
}

/// The same number in an order means exactly the same place.
fn exact(value: Fixed) -> f64 {
    f64::from(value.0) / 65536.0
}

fn vector(world: &World, v: Vec2) -> Vector3 {
    Vector3::new(v.x.to_f32(), world.ground.height(v).max(world.ground.water()).to_f32(), -v.z.to_f32())
}

fn news(news: &News) -> VarDictionary {
    let mut facts = vdict! {
        "what" => &GString::from(news.what),
        "id" => i64::from(news.id),
        "other" => i64::from(news.other),
        "player" => i64::from(news.player),
        "to" => i64::from(news.to),
        "text" => &GString::from(&news.text),
        "amount" => news.amount,
    };
    if let Some([x, y, z]) = news.place {
        facts.set("place", Vector3::new(x, y, -z));
    }
    if let Some(amounts) = news.amounts {
        facts.set("amounts", &PackedFloat32Array::from(amounts));
    }
    if !news.ids.is_empty() {
        facts.set("ids", &facts::numbers(news.ids.iter().copied()));
    }
    facts
}

/// Who decides which orders belong to a turn.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
enum Role {
    /// Nobody else takes part.
    #[default]
    Alone,
    /// This computer collects the orders of everybody and tells the others.
    Host,
    /// Turns arrive from the host.
    Guest,
}

/// This many turns wait for a guest so that small delays in the network are not noticed.
const CUSHION: usize = 2;
/// A guest that is further behind catches up without showing every turn.
const TOO_FAR: usize = 10;
/// So long the turns between two pictures may take together at high speed.
const MOST_MILLISECONDS: f64 = 24.0;
/// Turns of a guest that is catching up between two pictures.
const CATCH_UP: usize = 40;

#[derive(GodotClass)]
#[class(init, base = Node)]
pub struct Game {
    role: Role,
    /// Turns from the host that have not been played yet.
    received: VecDeque<Orders>,
    /// Number of the next turn that will be asked for.
    next: u64,
    pub(crate) runner: Option<Runner>,
    orders: Vec<(u8, Command)>,
    /// Player at this computer; nobody for observers.
    viewer: Option<u8>,
    elapsed: f64,
    /// The next turn has been ordered.
    waiting: bool,
    /// Number of turns that the picture on the screen and the next one stand for; more than one only if time passes very quickly.
    turns: u32,
    next_turns: u32,
    speed: f64,
    #[var]
    paused: bool,
    /// Time stands still because somebody else in the network is not ready yet.
    #[var]
    held: bool,
    turn_times: VecDeque<f64>,
    late_frames: i64,
    /// Jumps whose picture has not arrived yet.
    pub(crate) jumps: u32,
    map: Option<Arc<Map>>,
    /// The map exists only in this match and has to be stored with it.
    made: bool,
    settings: String,
    first_frame: Option<Frame>,
    manner: Manner,
    /// Turn of the picture that is shown, and the last one of a recording.
    number: u64,
    last: u64,
    /// Places that scripts of the map refer to.
    #[var]
    points: VarDictionary,
    #[var]
    problems: PackedStringArray,
    base: Base<Node>,
}

impl Game {
    /// Ask the world something. Only waits while a turn is being calculated.
    pub(crate) fn ask<T>(&self, question: impl FnOnce(&World) -> T) -> Option<T> {
        let game = self.runner.as_ref()?.table.game.read().unwrap_or_else(|e| e.into_inner());
        Some(question(&game.world))
    }

    /// Have the next turns played, if it is known what everybody wants in them.
    fn ask_for_turns(&mut self, delta: f64) {
        let Some(runner) = &self.runner else { return };
        let turns: Vec<Orders> = match self.role {
            Role::Guest => {
                let count = if self.received.len() > TOO_FAR { self.received.len().min(CATCH_UP) } else { 1 };
                if self.received.is_empty() {
                    return;
                }
                self.received.drain(..count).collect()
            }
            Role::Alone | Role::Host => {
                self.orders.extend(runner.thoughts.try_iter().flatten());
                // From asking to showing it takes two pictures at least, and at high speed the clock must not wait for that.
                let wanted = (2.0 * delta.min(1.0 / 30.0) * self.speed / TURN_SECONDS).ceil();
                // Whoever asks the world something has to wait for all of them, so they must not take long: rather a slower clock
                // than a picture that stutters.
                let usual = self.turn_times.iter().sum::<f64>() / self.turn_times.len().max(1) as f64;
                let wanted = wanted.min((MOST_MILLISECONDS / usual.max(0.1)).floor()).clamp(1.0, 16.0) as u64;
                // The end of a recording must not be missed.
                let count = if self.last > 0 { wanted.min(self.last.saturating_sub(self.number).max(1)) } else { wanted };
                std::iter::once(std::mem::take(&mut self.orders)).chain(std::iter::repeat_with(Vec::new)).take(count as usize).collect()
            }
        };
        self.next_turns = turns.len() as u32;
        self.waiting = true;
        let first = self.next;
        self.next += turns.len() as u64;
        let packets: Vec<PackedByteArray> = if self.role == Role::Host {
            turns.iter().map(|t| PackedByteArray::from(postcard::to_stdvec(t).expect("orders can be written down"))).collect()
        } else {
            Vec::new()
        };
        runner.request(Request::Turn(turns));
        for (i, packet) in packets.into_iter().enumerate() {
            self.base_mut().emit_signal("handed_out", &[(first as i64 + i as i64).to_variant(), packet.to_variant()]);
        }
    }

    /// Wait for the picture after a jump; those of turns that were ordered before are not needed any more.
    fn arrive(&mut self, stage: &mut Gd<Stage>) {
        let Some(runner) = &self.runner else { return };
        while let Ok(frame) = runner.frames.try_recv() {
            if !frame.jumped {
                continue;
            }
            if frame.on_the_way {
                self.number = frame.number;
                stage.bind_mut().present(frame);
                continue;
            }
            self.jumps -= 1;
            if self.jumps == 0 {
                self.waiting = false;
                self.turns = 1;
                self.elapsed = 0.0;
                self.number = frame.number;
                self.next = frame.number;
                let number = frame.number as i64;
                stage.bind_mut().present(frame);
                self.base_mut().emit_signal("turn", &[number.to_variant(), Array::<VarDictionary>::new().to_variant()]);
                return;
            }
        }
    }

    /// The same for questions about kinds that may have to be read first. Waits for the computer players as well.
    pub(crate) fn look_up<T>(&self, question: impl FnOnce(&mut World) -> T) -> Option<T> {
        let mut game = self.runner.as_ref()?.table.game.write().unwrap_or_else(|e| e.into_inner());
        Some(question(&mut game.world))
    }

    pub fn map(&self) -> Option<Arc<Map>> {
        self.map.clone()
    }

    fn owner(&self) -> u8 {
        self.viewer.unwrap_or(1)
    }
}

#[godot_api]
impl Game {
    /// A new turn has begun, with everything that happened.
    #[signal]
    fn turn(number: i64, news: Array<VarDictionary>);

    /// Orders of a turn that all others have to get, from the host.
    #[signal]
    fn handed_out(number: i64, orders: PackedByteArray);

    /// Checksum of the world after a turn, in a network now and then.
    #[signal]
    fn checked(number: i64, checksum: i64);

    /// Something went so wrong while calculating that the match cannot go on.
    #[signal]
    fn stopped();

    /// Take part in a network, as its host or as a guest. Before `start`.
    #[func]
    fn connect_as(&mut self, host: bool) {
        self.role = if host { Role::Host } else { Role::Guest };
        self.manner.relays = host;
        self.manner.checks = true;
    }

    /// Orders that were given here since the last time, for the host.
    #[func]
    fn take_orders(&mut self) -> PackedByteArray {
        if self.orders.is_empty() {
            return PackedByteArray::new();
        }
        let orders: Vec<Command> = std::mem::take(&mut self.orders).into_iter().map(|o| o.1).collect();
        PackedByteArray::from(postcard::to_stdvec(&orders).expect("orders can be written down"))
    }

    /// Orders of another player that have arrived here. Returns false if they make no sense.
    #[func]
    fn add_orders(&mut self, player: i64, orders: PackedByteArray) -> bool {
        let Ok(orders) = postcard::from_bytes::<Vec<Command>>(orders.as_slice()) else { return false };
        // Nobody gives that many orders in one turn, and all others would have to calculate them.
        let room = MOST_ORDERS.saturating_sub(self.orders.iter().filter(|o| o.0 == player as u8).count());
        self.orders.extend(orders.into_iter().take(room).map(|o| (player as u8, o)));
        true
    }

    /// A number for every single order, to recognise it again: for the own orders as `take_orders` gives them (`player` 0),
    /// or for those that a turn of the host contains in the name of a player.
    #[func]
    fn marks_of(orders: PackedByteArray, player: i64) -> PackedInt64Array {
        let mark = |order: &Command| {
            let mut hasher = DefaultHasher::new();
            hasher.write(&postcard::to_stdvec(order).unwrap_or_default());
            hasher.finish() as i64
        };
        if player == 0 {
            let orders = postcard::from_bytes::<Vec<Command>>(orders.as_slice()).unwrap_or_default();
            return orders.iter().map(mark).collect();
        }
        let orders = postcard::from_bytes::<Orders>(orders.as_slice()).unwrap_or_default();
        orders.iter().filter(|o| i64::from(o.0) == player).map(|o| mark(&o.1)).collect()
    }

    /// The orders of the next turn from the host. Returns false if they make no sense or are not those that were expected.
    #[func]
    fn feed(&mut self, number: i64, orders: PackedByteArray) -> bool {
        let expected = self.next + self.received.len() as u64;
        // Whoever joins later gets turns that are already part of the state.
        if (number as u64) < expected {
            return true;
        }
        let Ok(orders) = postcard::from_bytes::<Orders>(orders.as_slice()) else { return false };
        if number as u64 != expected {
            return false;
        }
        self.received.push_back(orders);
        true
    }

    /// Turns that have arrived but were not played yet.
    #[func]
    fn waiting_turns(&self) -> i64 {
        self.received.len() as i64
    }

    #[func]
    fn turn_number(&self) -> i64 {
        self.number as i64
    }

    /// State for somebody who joins: {turn, state}
    #[func]
    fn save_for_guest(&self) -> VarDictionary {
        match self.runner.as_ref().map(|r| r.table.save_for_guest()) {
            Some(Ok((turn, state))) => vdict! { "turn" => turn as i64, "state" => &PackedByteArray::from(state) },
            Some(Err(problem)) => {
                godot_error!("saving: {problem}");
                VarDictionary::new()
            }
            None => VarDictionary::new(),
        }
    }

    /// Record the match that `start` begins into a file. Returns what went wrong.
    #[func]
    fn record(&mut self, path: GString) -> GString {
        match Recorder::new(Path::new(&path.to_string())) {
            Ok(recorder) => {
                self.manner.recorder = Some(recorder);
                GString::new()
            }
            Err(e) => GString::from(&e.to_string()),
        }
    }

    /// The match that `start` begins follows a recording.
    #[func]
    fn replay(&mut self, orders: PackedByteArray) {
        let recording = Recording::read(orders.as_slice());
        self.last = recording.last;
        self.manner.recording = Some(recording);
    }

    /// Begin the match that has been prepared, seen by a player or by nobody (-1). Returns what went wrong.
    #[func]
    fn start(&mut self, preparation: Gd<Preparation>, viewer: i64) -> GString {
        let mut preparation = preparation;
        let ready = match preparation.bind_mut().take() {
            Ok(ready) => ready,
            Err(problem) => return GString::from(&problem),
        };
        {
            let game = ready.table.game.read().unwrap_or_else(|e| e.into_inner());
            self.problems = game.problems.iter().map(GString::from).collect();
            self.points = VarDictionary::new();
            for (name, player, at) in &game.world.scripts.points {
                let mut list = self.points.get(&**name).and_then(|v| v.try_to::<VarArray>().ok()).unwrap_or_default();
                list.push(&vdict! { "player" => i64::from(*player), "place" => vector(&game.world, *at) }.to_variant());
                self.points.set(&**name, &list);
            }
            self.viewer = u8::try_from(viewer).ok().filter(|v| usize::from(*v) < game.world.players.len());
        }
        self.map = Some(ready.map);
        self.made = ready.made;
        self.settings = ready.settings;
        self.manner.viewer = self.viewer;
        let (runner, frame) = Runner::start(ready.table, std::mem::take(&mut self.manner));
        self.runner = Some(runner);
        self.number = frame.number;
        self.next = frame.number;
        self.received.clear();
        self.first_frame = Some(frame);
        self.elapsed = 0.0;
        self.turns = 1;
        self.waiting = false;
        self.speed = 1.0;
        self.paused = false;
        self.turn_times.clear();
        self.orders.clear();
        GString::new()
    }

    /// Everything that was decided about this match, as JSON.
    #[func]
    fn settings(&self) -> GString {
        GString::from(&self.settings)
    }

    /// The map as bytes if it was created for this match, otherwise nothing.
    #[func]
    fn made_map(&self) -> PackedByteArray {
        self.map.as_ref().filter(|_| self.made).map_or_else(PackedByteArray::new, |m| PackedByteArray::from(m.to_bytes()))
    }

    /// Bring a recording to its end.
    #[func]
    fn finish(&self) {
        if let Some(runner) = &self.runner {
            runner.request(Request::Finish);
        }
    }

    /// Show another moment of a recording, in seconds from its beginning.
    #[func]
    fn jump(&mut self, seconds: f64) {
        if let Some(runner) = &self.runner {
            runner.request(Request::Jump((seconds.max(0.0) / TURN_SECONDS) as u64));
            self.jumps += 1;
        }
    }

    /// Whether the picture is still on its way to another moment.
    #[func]
    fn jumping(&self) -> bool {
        self.jumps > 0
    }

    /// Seconds from the beginning to the picture on the screen.
    #[func]
    fn shown_seconds(&self) -> f64 {
        self.number as f64 * TURN_SECONDS
    }

    /// Length of the recording in seconds, 0 for a match that is really played.
    #[func]
    fn length(&self) -> f64 {
        self.last as f64 * TURN_SECONDS
    }

    /// The whole state of the match, empty if something went wrong.
    #[func]
    fn save(&self) -> PackedByteArray {
        match self.runner.as_ref().map(|r| r.table.save()) {
            Some(Ok(bytes)) => PackedByteArray::from(bytes),
            Some(Err(problem)) => {
                godot_error!("saving: {problem}");
                PackedByteArray::new()
            }
            None => PackedByteArray::new(),
        }
    }

    /// Give the stage what it needs before the first turn.
    #[func]
    fn prepare(&mut self, stage: Gd<Stage>) {
        let mut stage = stage;
        let mut stage = stage.bind_mut();
        if let Some(map) = &self.map {
            let water = map.environment.get("Water/WaterBody/Height").map_or(0.0, |n| n.number() as f32 / 65536.0);
            stage.use_map(map.clone(), water);
        }
        if let Some(frame) = self.first_frame.take() {
            stage.present(frame);
        }
    }

    #[func]
    fn set_speed(&mut self, speed: f64) {
        self.speed = speed.clamp(0.0, 20.0);
    }

    #[func]
    fn get_speed(&self) -> f64 {
        self.speed
    }

    /// Whose eyes the display uses; -1 sees everything.
    #[func]
    fn view_as(&mut self, player: i64) {
        self.viewer = u8::try_from(player).ok();
        if let Some(runner) = &self.runner {
            runner.request(Request::View(self.viewer));
        }
    }

    /// Advance the clock and take over the next turn when it is due.
    #[func]
    fn advance(&mut self, delta: f64, stage: Gd<Stage>) {
        let mut stage = stage;
        if self.runner.is_none() {
            return;
        }
        if self.jumps > 0 {
            return self.arrive(&mut stage);
        }
        // A guest follows the clock of the host: a little faster if turns are piling up, slower if they run out.
        let pace = match (self.role, self.received.len()) {
            (Role::Guest, 0) => 0.9,
            (Role::Guest, n) => 1.0 + 0.06 * (n.saturating_sub(CUSHION)) as f64,
            _ => 1.0,
        };
        if !self.paused && !self.held && (self.last == 0 || self.number < self.last) {
            self.elapsed += delta * self.speed * pace;
        }
        let usual = self.turn_times.iter().copied().fold(0.0, f64::max) / 1000.0;
        let lead = (LEAD_SECONDS + 1.5 * usual) * self.speed.max(1.0);
        let period = TURN_SECONDS * f64::from(self.turns.max(1));
        if !self.waiting && self.elapsed >= period - lead {
            self.ask_for_turns(delta);
        }
        let Some(runner) = &self.runner else { return };
        if self.elapsed < period {
            stage.bind_mut().set_elapsed(self.elapsed * TURN_SECONDS / period);
            return;
        }
        match runner.frames.try_recv() {
            Ok(frame) => {
                self.turn_times.push_back(frame.milliseconds);
                if self.turn_times.len() > 50 {
                    self.turn_times.pop_front();
                }
                self.waiting = false;
                let hurries = self.role == Role::Guest && self.received.len() > TOO_FAR;
                self.turns = if self.role == Role::Guest { 1 } else { self.next_turns };
                let next = TURN_SECONDS * f64::from(self.turns.max(1));
                self.elapsed = if hurries { next * 0.9 } else { (self.elapsed - period).min(next * 0.9) };
                self.number = frame.number;
                let checksum = frame.checksum;
                let number = frame.number as i64;
                let list: Array<VarDictionary> = frame.news.iter().map(news).collect();
                {
                    let mut stage = stage.bind_mut();
                    stage.present(frame);
                    stage.set_elapsed(self.elapsed * TURN_SECONDS / next);
                }
                self.base_mut().emit_signal("turn", &[number.to_variant(), list.to_variant()]);
                if let Some(checksum) = checksum {
                    self.base_mut().emit_signal("checked", &[number.to_variant(), (checksum as i64).to_variant()]);
                }
                // Everybody has asked what they wanted to know, so now the computer players may take their time.
                if let Some(runner) = &self.runner {
                    runner.request(Request::Think);
                }
                // At high speed the next turns are due already.
                if self.speed > 2.0 && !self.waiting && self.elapsed >= TURN_SECONDS * f64::from(self.turns.max(1)) - lead {
                    self.ask_for_turns(delta);
                }
            }
            Err(TryRecvError::Empty) => {
                self.late_frames += 1;
                self.elapsed = period;
                stage.bind_mut().set_elapsed(TURN_SECONDS);
            }
            Err(TryRecvError::Disconnected) => {
                godot_error!("The simulation has stopped");
                self.runner = None;
                self.base_mut().emit_signal("stopped", &[]);
            }
        }
    }

    /// Give an order as JSON text, see `Command`. Returns what is wrong with the text.
    #[func]
    fn order(&mut self, command: GString) -> GString {
        self.order_as(i64::from(self.owner()), command)
    }

    #[func]
    fn order_as(&mut self, player: i64, command: GString) -> GString {
        match serde_json::from_str::<Command>(&command.to_string()) {
            Ok(command) => {
                self.orders.push((player as u8, command));
                GString::new()
            }
            Err(e) => {
                godot_error!("{e}: {command}");
                GString::from(&e.to_string())
            }
        }
    }

    // Questions

    #[func]
    fn viewer(&self) -> i64 {
        self.viewer.map_or(-1, i64::from)
    }

    #[func]
    fn seconds(&self) -> f64 {
        self.ask(|w| w.time as f64 / 1e6).unwrap_or(0.0)
    }

    /// Rises whenever the tutorial of this match has something new to say; below zero there is none.
    #[func]
    fn tutorial_version(&self) -> i64 {
        self.ask(|w| w.scripts.tutorial().map_or(-1, |t| i64::from(t.version))).unwrap_or(-1)
    }

    /// Everything that the tutorial has told so far: lessons with their lines, a line with the key that it explains.
    #[func]
    fn tutorial(&self) -> VarDictionary {
        self.ask(|w| {
            let Some(tutorial) = w.scripts.tutorial() else { return VarDictionary::new() };
            let lessons: VarArray = tutorial.texts().iter().map(|lines| {
                lines.iter().map(|(text, key)| vdict! { "text" => *text, "key" => *key }.to_variant()).collect::<VarArray>().to_variant()
            }).collect();
            vdict! { "lessons" => &lessons, "warning" => tutorial.warning().unwrap_or(""), "asks" => tutorial.asks, "last" => tutorial.is_last() }
        }).unwrap_or_default()
    }

    #[func]
    fn player_count(&self) -> i64 {
        self.ask(|w| w.players.len() as i64).unwrap_or(0)
    }

    #[func]
    fn player(&self, number: i64) -> VarDictionary {
        self.ask(|w| facts::player(w, number as u8)).unwrap_or_default()
    }

    #[func]
    fn object(&self, id: i64) -> VarDictionary {
        let viewer = self.viewer;
        self.look_up(|w| facts::object(w, id as Id, viewer)).unwrap_or_default()
    }

    #[func]
    fn kind(&self, name: GString, player: i64) -> VarDictionary {
        self.look_up(|w| facts::kind(w, &name.to_string(), player as u8)).unwrap_or_default()
    }

    #[func]
    fn technology(&self, name: GString, player: i64, building: i64) -> VarDictionary {
        self.ask(|w| facts::technology(w, &name.to_string(), player as u8, u32::try_from(building).ok().filter(|b| *b > 0))).unwrap_or_default()
    }

    /// Price in resources and seconds of training several units at once in a building.
    #[func]
    fn training_price(&self, building: i64, kind: GString, count: i64) -> VarDictionary {
        self.look_up(|w| {
            let owner = w.object(building as Id)?.owner;
            let kind = w.kinds.of(&kind.to_string(), owner, &[]).ok()?;
            let (price, time) = w.training_price(building as Id, &kind, count as i32)?;
            Some(vdict! { "cost" => &price.iter().map(|p| p.to_f32()).collect::<PackedFloat32Array>(), "time" => time.to_f64() / 1000.0 })
        }).flatten().unwrap_or_default()
    }

    /// What units can do with a target, in order of preference; for the mouse pointer and the default order.
    #[func]
    fn choices(&self, ids: PackedInt32Array, target: i64) -> PackedStringArray {
        let ids: Vec<Id> = ids.as_slice().iter().map(|i| *i as Id).collect();
        let player = self.owner();
        let list = self.ask(|w| choices(w, player, &ids, target as Id)).unwrap_or_default();
        list.iter().map(|s| GString::from(*s)).collect()
    }

    /// Own units with these classes and nothing to do, or all of them. Whoever sees everything gets those of all players.
    #[func]
    fn own(&self, classes: GString, only_idle: bool) -> PackedInt32Array {
        let viewer = self.viewer;
        self.look_up(|w| {
            let classes = sim::kind::Classes::read(&classes.to_string(), &mut w.kinds.words);
            facts::numbers(w.objects.iter().flatten().filter(|o| {
                viewer.map_or(o.owner > 0, |v| o.owner == v) && o.formation.is_none() && (classes.is_empty() || classes.matches(&o.kind.classes)) && (!only_idle || o.orders.list.is_empty() && o.inside.is_none() && o.turret.is_none() && o.kind.motion.is_some())
            }).map(|o| o.id))
        }).unwrap_or_default()
    }

    /// Own units that gather this resource at the moment.
    #[func]
    fn gatherers_of(&self, resource: GString) -> PackedInt32Array {
        let (viewer, resource) = (self.viewer, resource.to_string());
        self.ask(|w| facts::numbers(w.objects.iter().flatten().filter(|o| viewer.map_or(o.owner > 0, |v| o.owner == v) && facts::gathers(o).is_some_and(|r| RESOURCES[r] == resource)).map(|o| o.id))).unwrap_or_default()
    }

    /// Members of the formations that these units belong to, together with the units themselves.
    #[func]
    fn with_companions(&self, ids: PackedInt32Array) -> PackedInt32Array {
        self.ask(|w| {
            let mut all: Vec<Id> = Vec::new();
            for id in ids.as_slice().iter().map(|i| *i as Id) {
                match w.object(id).and_then(|o| o.leader) {
                    Some(leader) => all.extend(w.members(leader)),
                    None => all.push(id),
                }
            }
            all.sort_unstable();
            all.dedup();
            facts::numbers(all)
        }).unwrap_or_default()
    }

    /// Formations these units can take, those that are not possible at the moment with the reason.
    #[func]
    fn formations(&self, ids: PackedInt32Array) -> Array<VarDictionary> {
        let ids: Vec<Id> = ids.as_slice().iter().map(|i| *i as Id).collect();
        self.look_up(|w| {
            let mut names: Vec<String> = Vec::new();
            for id in &ids {
                if let Some(object) = w.object(*id) {
                    names.extend(object.kind.formations.iter().filter(|f| !names.contains(f)).cloned().collect::<Vec<_>>());
                }
            }
            names.iter().filter_map(|name| {
                let kind = w.kinds.get(name).ok()?;
                let possible = w.can_form(&ids, name);
                let chosen = ids.iter().any(|i| w.formation_of(*i).unwrap_or("special/formations/null") == name);
                Some(vdict! { "name" => &GString::from(name), "title" => &GString::from(&kind.generic_name), "icon" => &GString::from(&kind.icon), "tooltip" => &GString::from(&kind.tooltip), "possible" => possible, "chosen" => chosen, "problem" => &GString::from(kind.formation.as_ref().map_or("", |f| f.problem.as_str())) })
            }).collect()
        }).unwrap_or_default()
    }

    /// Where a building would go when the player points here.
    #[func]
    fn suggest(&self, kind: GString, at: Vector3, angle: f32, snaps: bool) -> VarDictionary {
        let player = self.owner();
        self.look_up(|w| {
            let (place, angle, problem) = w.suggest(&kind.to_string(), player, place(at), fixed(angle), snaps);
            vdict! { "place" => vector(w, place), "x" => exact(place.x), "z" => exact(place.z), "angle" => exact(angle), "problem" => &GString::from(problem.unwrap_or("")) }
        }).unwrap_or_default()
    }

    /// Plan a wall. `finish` equal to `start` means that only the first tower has been placed.
    #[func]
    fn plan_wall(&self, set: GString, start: Vector3, finish: Vector3, angle: f32) -> VarDictionary {
        let player = self.owner();
        self.look_up(|w| {
            let Some(set) = w.wall_set(&set.to_string()) else { return VarDictionary::new() };
            let end = (start != finish).then(|| place(finish));
            let plan = w.plan_wall(&set, player, place(start), end, fixed(angle));
            let pieces: Array<VarDictionary> = plan.pieces.iter().zip(&plan.fits).map(|(p, fits)| vdict! {
                "kind" => &GString::from(&p.kind), "place" => vector(w, p.place), "x" => exact(p.place.x), "z" => exact(p.place.z), "angle" => exact(p.angle), "tower" => p.is_tower, "fits" => *fits
            }).collect();
            vdict! { "pieces" => &pieces, "cost" => &plan.cost.iter().map(|c| c.to_f32()).collect::<PackedFloat32Array>(), "start" => plan.start.map_or(0, i64::from), "end" => plan.end.map_or(0, i64::from) }
        }).unwrap_or_default()
    }

    #[func]
    fn wall_set(&self, name: GString) -> VarDictionary {
        self.look_up(|w| w.wall_set(&name.to_string())).flatten().map(|set| vdict! {
            "tower" => &GString::from(&set.tower), "gate" => &GString::from(&set.gate), "fort" => &GString::from(&set.fort), "long" => &GString::from(&set.long), "medium" => &GString::from(&set.medium), "short" => &GString::from(&set.short)
        }).unwrap_or_default()
    }

    /// What a trader would earn between two markets; without a trader those that the first market trains.
    #[func]
    fn trade_gain(&self, trader: i64, first: i64, second: i64) -> i64 {
        self.look_up(|w| if trader > 0 { w.trade_gain(trader as Id, first as Id, second as Id) } else { w.future_gain(first as Id, second as Id) }).flatten().map_or(0, |g| i64::from(g.trader))
    }

    /// Owner of an object, or -1 if it does not exist any more.
    #[func]
    fn owner_of(&self, id: i64) -> i64 {
        self.ask(|w| w.object(id as Id).map_or(-1, |o| i64::from(o.owner))).unwrap_or(-1)
    }

    /// Prices in percent for buying and selling every resource.
    #[func]
    fn prices(&self) -> VarDictionary {
        let player = self.owner();
        self.ask(|w| {
            let (buy, sell) = w.barter_prices(player);
            vdict! { "buy" => &buy.iter().map(|p| *p as f32).collect::<PackedFloat32Array>(), "sell" => &sell.iter().map(|p| *p as f32).collect::<PackedFloat32Array>() }
        }).unwrap_or_default()
    }

    #[func]
    fn resources(&self) -> PackedStringArray {
        RESOURCES.iter().map(|r| GString::from(*r)).collect()
    }

    /// Countdowns until somebody wins and until the ceasefire ends.
    #[func]
    fn countdowns(&self) -> Array<VarDictionary> {
        self.ask(|w| {
            let mut list = Array::new();
            let entry = |what: &str, players: &[u8], seconds: f64| vdict! { "what" => &GString::from(what), "players" => &players.iter().map(|p| i32::from(*p)).collect::<PackedInt32Array>(), "seconds" => seconds };
            for wonder in w.race.wonders.values() {
                list.push(&entry("wonder", &wonder.players, countdown(w, wonder)));
            }
            if let Some(relics) = &w.race.relic_countdown {
                list.push(&entry("relics", &relics.players, countdown(w, relics)));
            }
            if let Some(ends) = w.race.ceasefire_ends {
                list.push(&entry("ceasefire", &[], ends.saturating_sub(w.time) as f64 / 1e6));
            }
            for notice in &w.scripts.notices {
                let mut entry = entry("notice", &[], notice.until.saturating_sub(w.time) as f64 / 1e6);
                entry.set("text", notice.text.0);
                entry.set("secret", notice.secret);
                list.push(&entry);
            }
            list
        }).unwrap_or_default()
    }

    /// Height of the water in this match, which rises on some maps.
    #[func]
    fn water(&self) -> f64 {
        self.ask(|w| f64::from(w.ground.water().to_f32())).unwrap_or(0.0)
    }

    #[func]
    fn rules(&self) -> GString {
        self.ask(|w| serde_json::to_string(&w.rules).unwrap_or_default()).map_or_else(GString::new, |t| GString::from(&t))
    }

    /// Statistics of all players over time as JSON text.
    #[func]
    fn summary(&self) -> GString {
        self.ask(facts::summary).map_or_else(GString::new, |t| GString::from(&t))
    }

    #[func]
    fn checksum(&self) -> i64 {
        self.ask(|w| w.checksum() as i64).unwrap_or(0)
    }

    // Pictures

    /// Points per side of the picture of what the player sees.
    #[func]
    fn sight_side(&self) -> i64 {
        self.ask(|w| i64::from(w.sight.per_side)).unwrap_or(0)
    }

    /// Brightness of every point: 0 unknown, 128 explored, 255 visible. The first row is the southern edge.
    #[func]
    fn sight(&self, stage: Gd<Stage>) -> Option<Gd<Image>> {
        let stage = stage.bind();
        let sight = &stage.frame().sight;
        let side = (sight.len() as f64).sqrt() as i32;
        if side == 0 {
            return None;
        }
        let bytes: Vec<u8> = sight.iter().map(|s| [0, 128, 255][usize::from(*s)]).collect();
        Image::create_from_data(side, side, false, image::Format::R8, &PackedByteArray::from(bytes))
    }

    /// Owner of every tile of land and whether it is connected (+128), for borders and the minimap.
    #[func]
    fn land(&self) -> PackedByteArray {
        self.ask(|w| w.territories.owners.iter().zip(&w.territories.connected).map(|(o, c)| o | if *c { 128 } else { 0 }).collect()).unwrap_or_default()
    }

    /// Lines around the land of all players, as arrays for a mesh. Empty if nobody owns anything.
    #[func]
    fn borders(&self) -> VarDictionary {
        self.ask(|w| borders::borders(&w.territories)).filter(|b| !b.is_empty()).map(|b| b.dictionary()).unwrap_or_default()
    }

    /// Lines from buildings along their rally points, the way people will take. `ends` are the last points.
    #[func]
    fn rally_lines(&self, ids: PackedInt32Array) -> VarDictionary {
        self.ask(|w| {
            let mut lines = Ribbons::default();
            let mut ends = PackedVector3Array::new();
            for id in ids.as_slice() {
                let id = *id as Id;
                let (Some(object), Some(from)) = (w.object(id), w.place_in_world(id)) else { continue };
                let points: Vec<Vec2> = object.production.rally.iter().map(|r| r.target.and_then(|t| w.place_in_world(t)).unwrap_or(r.place)).collect();
                let layer = w.ground.layer(Use::Walk(object.kind.look.rally_way));
                let mut corners = vec![from];
                for to in &points {
                    let start = *corners.last().unwrap();
                    let mut way = path::find(layer, start, &path::Goal::Point(*to));
                    way.reverse();
                    corners.extend(way.into_iter().filter(|p| *p != start));
                    if corners.last() != Some(to) {
                        corners.push(*to);
                    }
                }
                let Some(end) = points.last() else { continue };
                ends.push(Vector3::new(end.x.to_f32(), w.ground.height(*end).max(w.ground.water()).to_f32(), -end.z.to_f32()));
                let corners: Vec<Vector2> = corners.iter().map(|p| Vector2::new(p.x.to_f32(), p.z.to_f32())).collect();
                lines.line(&borders::along_the_ground(&corners), false, object.owner, false);
            }
            let mut made = if lines.is_empty() { VarDictionary::new() } else { lines.dictionary() };
            made.set("ends", &ends);
            made
        }).unwrap_or_default()
    }

    /// Rises whenever a border moves.
    #[func]
    fn land_version(&self, stage: Gd<Stage>) -> i64 {
        i64::from(stage.bind().frame().land_version)
    }

    /// Median and longest time for a turn in milliseconds, and how many frames had to wait for one.
    #[func]
    fn timing(&self) -> VarDictionary {
        let mut times: Vec<f64> = self.turn_times.iter().copied().collect();
        times.sort_by(f64::total_cmp);
        let thinking = self.runner.as_ref().and_then(|r| r.table.brain.try_lock().ok().map(|b| b.milliseconds)).unwrap_or(-1.0);
        vdict! { "thinking" => thinking, "median" => times.get(times.len() / 2).copied().unwrap_or(0.0), "worst" => times.last().copied().unwrap_or(0.0), "late_frames" => self.late_frames }
    }
}

/// Everything somebody of the group could do with a target.
fn choices(w: &World, player: u8, ids: &[Id], target: Id) -> Vec<&'static str> {
    let mut list = Vec::new();
    let Some((owner, site, health, max)) = w.object(target).map(|o| (o.owner, o.foundation.is_some(), o.health, o.kind.health.as_ref().map_or(Fixed::ZERO, |h| h.max))) else { return list };
    let any = |check: &dyn Fn(&World, Id) -> bool| ids.iter().any(|i| *i != target && check(w, *i));
    let mut offer = |name: &'static str, possible: bool| if possible { list.push(name) };
    let enemy = w.is_enemy(player, owner);
    offer("collect", any(&|w, i| w.can_collect(i, target)));
    offer("capture", enemy && any(&|w, i| w.can_attack(i, target, Some(sim::arms::Form::Capture))));
    offer("attack", any(&|w, i| w.can_attack(i, target, None)));
    offer("gather", any(&|w, i| w.gather_rate(i, target) > Fixed::ZERO));
    offer("build", site && any(&|w, i| w.can_repair(i, target)));
    offer("return", any(&|w, i| w.object(i).is_some_and(|o| o.carrying.is_some_and(|c| c.1 > Fixed::ZERO)) && w.accepts(i, target)));
    offer("trade", any(&|w, i| w.can_trade(i, target)));
    offer("heal", any(&|w, i| w.can_heal(i, target)));
    offer("occupy", any(&|w, i| w.can_occupy(i, target)));
    offer("repair", !site && health < max && any(&|w, i| w.can_repair(i, target)));
    offer("garrison", any(&|w, i| w.can_garrison(i, target)));
    offer("guard", any(&|w, i| w.can_guard(i, target)));
    list
}
