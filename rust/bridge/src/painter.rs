//! Turns a world into frames: a picture of everything the player can see and the news of a turn.
use sim::arms::Form;
use sim::commands::{Command, Duty};
use sim::kind::{Kind, Lean, RESOURCES, Shape};
use sim::obstacles::Id;
use sim::rules::Countdown;
use sim::sight::Seen;
use sim::work::{Stage, Task};
use sim::scripts::ALL;
use sim::world::{Event, GAIA, World};
use std::collections::HashMap;
use std::sync::Arc;

pub const TURN_SECONDS: f64 = sim::TURN_MS as f64 / 1000.0;

/// What somebody is doing, for the animations. The display knows the same names.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
#[repr(u8)]
pub enum Act {
    #[default]
    Idle,
    Walk,
    Run,
    Melee,
    Ranged,
    Capture,
    Slaughter,
    Wood,
    Grain,
    Fruit,
    Meat,
    Fish,
    Mine,
    Ruins,
    Build,
    Heal,
    Cheer,
    Treasure,
    Pack,
    Unpack,
    Feed,
    Ready,
}

pub const ACTS: [&str; 22] = ["idle", "walk", "run", "melee", "ranged", "capture", "slaughter", "wood", "grain", "fruit", "meat", "fish", "mine", "ruins", "build", "heal", "cheer", "treasure", "pack", "unpack", "feed", "ready"];

impl Act {
    pub fn named(name: &str) -> Option<Self> {
        use Act::*;
        let all = [Idle, Walk, Run, Melee, Ranged, Capture, Slaughter, Wood, Grain, Fruit, Meat, Fish, Mine, Ruins, Build, Heal, Cheer, Treasure, Pack, Unpack, Feed, Ready];
        all.into_iter().find(|act| ACTS[*act as usize] == name)
    }
}

/// What somebody carries: nothing, then these in order.
pub const LOADS: [&str; 9] = ["", "wood", "stone", "metal", "grain", "fruit", "meat", "fish", "goods"];

pub mod flags {
    pub const SITE: u16 = 1;
    pub const FOGGED: u16 = 2;
    pub const BURNING: u16 = 4;
    pub const GARRISONED: u16 = 8;
    pub const OPEN: u16 = 16;
    pub const LOCKED: u16 = 32;
    pub const ON_TURRET: u16 = 64;
    pub const SITE_BEGUN: u16 = 128;
    pub const ANIMAL: u16 = 256;
    /// A dead animal that can be butchered.
    pub const CARCASS: u16 = 512;
    /// Digs for metal, not for stone.
    pub const ORE: u16 = 1024;
    /// Somebody is trained or something researched here.
    pub const BUSY: u16 = 2048;
}

/// Everything that is the same for all objects of a kind.
#[derive(Clone, Debug)]
pub struct Sort {
    pub kind: String,
    pub actor: String,
    pub minimap: String,
    pub minimap_sign: String,
    pub footprint: Shape,
    pub height: f32,
    pub bar_width: f32,
    pub bar_height: f32,
    pub lean: Lean,
    pub moves: bool,
    /// One of many pieces that stand side by side.
    pub wall: bool,
    /// Can be selected and seen by the player.
    pub solid: bool,
    /// 0 for common soldiers, 1 advanced, 2 elite, 3 hero.
    pub rank: u8,
    /// Sound for every occasion, as the data names it.
    pub sounds: Vec<(String, String)>,
    pub civ: String,
    pub female: bool,
    /// Colour of the resource that can be fetched here.
    pub supply: Option<[f32; 3]>,
    /// Ranks go up to elite; everybody else has none.
    pub has_rank: bool,
    pub has_health: bool,
    pub auras: Vec<String>,
}

/// The signs above units, as they stand side by side in the picture. The first three are the ranks.
pub const BAR_SIGNS: [&str; 17] = ["Basic", "Advanced", "Elite", "attack_bonus", "broken_sword", "build_bonus", "buildgather_bonus", "damage", "farm_bonus", "fear", "heal", "health_bonus", "laurel", "repair", "speed_bonus", "standground", "xp"];

/// What stands above an object besides its health, for those where there is something to tell.
#[derive(Clone, Debug, Default)]
pub struct Extra {
    /// Share of the capture points of every player who has some, the owner first.
    pub capture: Vec<(u8, f32)>,
    pub experience: f32,
    /// Share of packing or of a change to something else.
    pub packing: Option<f32>,
    pub upgrade: Option<f32>,
    /// Auras with a sign that work here: name and number of the sign.
    pub auras: Vec<(Arc<str>, u8)>,
}

impl Sort {
    /// Men and women of the same kind look and sound different; the number decides who is what.
    pub fn new(kind: &Kind, looks: u32) -> Self {
        let body = looks as usize % kind.phenotypes.len().max(1);
        let body = kind.phenotypes.get(body).map_or("male", String::as_str);
        Self {
            kind: kind.name.clone(),
            actor: kind.look.actor.trim_end_matches(".xml").replace("{phenotype}", body),
            sounds: kind.look.sounds.iter().map(|(occasion, sound)| (occasion.clone(), sound.replace("{phenotype}", body))).collect(),
            civ: kind.civ.clone(),
            female: body == "female",
            minimap: kind.look.minimap.clone(),
            minimap_sign: kind.look.minimap_sign.clone(),
            footprint: kind.footprint.unwrap_or(Shape::Circle(sim::fixed::Fixed::ONE)),
            height: kind.height.to_f32(),
            bar_width: kind.look.bar_width.to_f32(),
            bar_height: kind.look.bar_height.to_f32(),
            lean: kind.look.lean,
            moves: kind.motion.is_some(),
            wall: ["wall", "palisade", "fence"].iter().any(|w| kind.name.contains(w)),
            solid: !kind.look.is_corpse && kind.footprint.is_some(),
            supply: kind.supply.as_ref().map(|s| match RESOURCES[s.good.resource as usize] {
                "food" => [0.86, 0.35, 0.22],
                "wood" => [0.62, 0.42, 0.20],
                "stone" => [0.66, 0.66, 0.64],
                _ => [0.95, 0.78, 0.30],
            }),
            has_rank: kind.arms.promotion.is_some() || kind.name.ends_with("_e") || kind.name.ends_with("_a"),
            auras: kind.arms.auras.clone(),
            has_health: kind.health.is_some(),
            rank: if kind.name.ends_with("_e") { 2 } else if kind.name.ends_with("_a") { 1 } else { u8::from(kind.training_category.as_deref() == Some("Hero")) * 3 },
        }
    }
}

#[derive(Clone, Copy, Debug)]
pub struct Shown {
    pub id: Id,
    /// Decides which of the possible looks it has.
    pub looks: u32,
    pub sort: u16,
    pub owner: u8,
    pub act: Act,
    pub flags: u16,
    pub load: u8,
    /// 0 for none, otherwise number in the list of postures plus one.
    pub posture: u8,
    /// x to the east, height, z to the north.
    pub from: [f32; 3],
    pub to: [f32; 3],
    pub turn_from: f32,
    pub turn_to: f32,
    /// Seconds of the match when the act began.
    pub since: f64,
    /// When the next stroke falls and the time between two; zero if there are none.
    pub beat: f64,
    pub interval: f32,
    /// Speed over ground in this turn.
    pub speed: f32,
    pub health: f32,
    /// Finished share of a site, or of a change to something else.
    pub progress: f32,
    /// Share of what is left in a source.
    pub fill: f32,
}

#[derive(Clone, Debug)]
pub struct Flight {
    pub actor: Arc<str>,
    pub from: [f32; 3],
    pub to: [f32; 3],
    pub fired: f64,
    pub hits: f64,
    pub gravity: f32,
}

/// Something that happened, for sounds, messages and effects.
#[derive(Clone, Debug, Default)]
pub struct News {
    pub what: &'static str,
    pub id: Id,
    pub other: Id,
    pub player: u8,
    pub to: u8,
    pub place: Option<[f32; 3]>,
    pub turn: f32,
    pub text: String,
    pub amount: f32,
    pub amounts: Option<[f32; 4]>,
    pub ids: Vec<Id>,
}

/// What a building leaves behind.
#[derive(Clone, Debug)]
pub struct Ruin {
    pub id: Id,
    pub actor: String,
    pub place: [f32; 3],
    pub turn: f32,
    pub owner: u8,
    /// Seconds until it sinks into the ground.
    pub wait: f32,
}

#[derive(Clone, Debug, Default)]
pub struct Frame {
    pub number: u64,
    /// Seconds.
    pub time: f64,
    pub shown: Vec<Shown>,
    pub extras: HashMap<Id, Extra>,
    pub sorts: Arc<Vec<Sort>>,
    pub postures: Arc<Vec<String>>,
    pub flights: Vec<Flight>,
    pub news: Vec<News>,
    pub ruins: Vec<Ruin>,
    /// What the player sees: 0 unknown, 1 explored, 2 visible.
    pub sight: Vec<u8>,
    pub land_version: u32,
    pub milliseconds: f64,
    /// Time did not simply pass: somebody has moved to another moment of a recording.
    pub jumped: bool,
    /// There are more pictures to come before the wanted moment is reached.
    pub on_the_way: bool,
    /// Of the world, only now and then in a network.
    pub checksum: Option<u64>,
    /// The viewer fights a battle.
    pub battle: bool,
}

/// Notices when the viewer is in a battle, by the damage that their people do. The numbers are those of the original.
#[derive(Default)]
struct Battle {
    record: std::collections::VecDeque<f32>,
    control: usize,
    alertness: i32,
    on: bool,
}

impl Battle {
    const RECORD: usize = 12;
    /// Damage per millisecond at which people become alert.
    const RATE: f32 = 0.04;

    fn turn(&mut self, damage: f32) {
        self.record.push_front(damage);
        self.record.truncate(Self::RECORD);
        self.control += 1;
        if self.alertness > 0 && self.control < Self::RECORD {
            return;
        }
        self.control = 0;
        let rate = self.record.iter().sum::<f32>() / (Self::RECORD as f32 * sim::TURN_MS as f32);
        self.alertness = if rate > Self::RATE { (self.alertness + 1).min(8) } else { (self.alertness - 1).max(0) };
        if self.alertness >= 4 {
            self.on = true;
        } else if self.alertness == 0 {
            self.on = false;
        }
    }
}

/// Turns a world into frames and remembers what it needs for that.
#[derive(Default)]
pub struct Painter {
    pub viewer: Option<u8>,
    sorts: Arc<Vec<Sort>>,
    numbers: HashMap<(String, bool, usize), u16>,
    /// What has fallen since the last picture, and what is known about the ruins of every kind.
    ruins: Vec<Ruin>,
    leftovers: HashMap<String, Option<(String, f32)>>,
    postures: Arc<Vec<String>>,
    /// Act of every object and when it began.
    acts: Vec<(Act, f64)>,
    projectiles: HashMap<String, Arc<str>>,
    /// News of turns that nobody has seen, because time passes too quickly for that.
    missed: Vec<News>,
    /// The phase that every player is working on.
    phases: Vec<Option<String>>,
    battle: Battle,
}

pub fn seconds(time: u64) -> f64 {
    time as f64 / 1e6
}

impl Painter {
    fn sort(&mut self, kind: &Kind, site: bool, looks: u32) -> u16 {
        let body = looks as usize % kind.phenotypes.len().max(1);
        if let Some(&number) = self.numbers.get(&(kind.name.clone(), site, body)) {
            return number;
        }
        let sort = Sort::new(kind, looks);
        let number = self.sorts.len() as u16;
        Arc::make_mut(&mut self.sorts).push(sort);
        self.numbers.insert((kind.name.clone(), site, body), number);
        number
    }

    fn act(world: &World, id: Id) -> (Act, u64, u64) {
        let (Some(object), Some(body)) = (world.object(id), world.body(id)) else { return (Act::Idle, 0, 0) };
        if let Some(mover) = body.mover.as_ref().filter(|_| body.position != body.previous && !body.fixed) {
            let runs = mover.mean_speed > mover.walk_speed * sim::fixed::Fixed::fraction(12, 10);
            return (if runs { Act::Run } else { Act::Walk }, 0, 0);
        }
        let strokes = |act: Act| match object.orders.stage {
            Stage::Working { next, interval } => (act, next, interval),
            _ => (act, 0, 0),
        };
        let Some(order) = object.orders.list.front() else {
            if object.kind.arms.behaviour.as_ref().is_some_and(|b| b.roaming.is_some()) {
                return (if object.fight.roams { Act::Idle } else { Act::Feed }, 0, 0);
            }
            if world.scripts.rites.contains(&id) {
                // Everybody has an own rhythm.
                let turn = (world.time / 6_000_000 + u64::from(id)) % 3;
                let act = if world.has_class(id, "Healer") {
                    [Act::Capture, Act::Cheer, Act::Heal][turn as usize]
                } else if world.has_class(id, "Civilian") {
                    Act::Slaughter
                } else {
                    [Act::Capture, Act::Cheer, Act::Slaughter][turn as usize]
                };
                return (act, 0, 0);
            }
            return (if world.time < object.fight.cheers_until { Act::Cheer } else { Act::Idle }, 0, 0);
        };
        match (&order.task, object.orders.stage) {
            (Task::Gather { good, .. }, Stage::Working { .. }) => strokes(match world.kinds.words.text(good.detail) {
                "tree" => Act::Wood,
                "grain" => Act::Grain,
                "fruit" => Act::Fruit,
                "meat" => Act::Meat,
                "fish" => Act::Fish,
                "ruins" => Act::Ruins,
                _ if good.resource == 1 => Act::Wood,
                _ => Act::Mine,
            }),
            (Task::Repair { .. }, Stage::Working { .. }) => strokes(Act::Build),
            (Task::Attack { form: Some(form), .. }, Stage::Striking { next, .. }) => {
                let repeat = object.kind.arms.attack(*form).map_or(1000, |a| a.repeat);
                let act = match form {
                    Form::Slaughter => Act::Slaughter,
                    Form::Capture => Act::Capture,
                    Form::Melee => Act::Melee,
                    Form::Ranged => Act::Ranged,
                };
                (act, next, u64::from(repeat) * 1000)
            }
            (Task::Heal(_), Stage::Striking { next, .. }) => (Act::Heal, next, u64::from(object.kind.arms.healer.as_ref().map_or(2000, |h| h.interval)) * 1000),
            (Task::Treasure(_), Stage::Waiting(_) | Stage::Working { .. }) => (Act::Treasure, 0, 0),
            (Task::Pack, _) => (Act::Pack, 0, 0),
            (Task::Unpack, _) => (Act::Unpack, 0, 0),
            (Task::Attack { .. }, _) => (Act::Ready, 0, 0),
            _ => (Act::Idle, 0, 0),
        }
    }

    fn load(world: &World, id: Id) -> u8 {
        let Some(object) = world.object(id) else { return 0 };
        if object.trade.goods.is_some() {
            return 8;
        }
        let Some((good, amount)) = object.carrying else { return 0 };
        if amount.floor() < 1 {
            return 0;
        }
        match (RESOURCES[good.resource as usize], world.kinds.words.text(good.detail)) {
            ("wood", _) => 1,
            ("stone", _) => 2,
            ("metal", _) => 3,
            (_, "grain") => 4,
            (_, "meat") => 6,
            (_, "fish") => 7,
            _ => 5,
        }
    }

    /// All peoples share a few kinds of ruins; every family of them leaves its own.
    fn family(kind: &Kind) -> &'static str {
        let name = kind.name.as_str();
        if name.contains("palisade") {
            return "|palisade";
        }
        if ["outpost", "sentry", "kennel", "wooden_tower"].iter().any(|w| name.contains(w)) {
            return "|wood";
        }
        match kind.civ.as_str() {
            "rome" => "|rome",
            "cart" => "|kart",
            "iber" => "|iber",
            "pers" | "ptol" | "kush" | "sele" => "|clay",
            "maur" => "|maur",
            "gaul" | "brit" | "germ" | "celt" => "|celt",
            "han" => "|han",
            _ => "",
        }
    }

    /// Buildings that have fallen in this turn leave ruins. They only belong to the picture, not to the match.
    fn watch_ruins(&mut self, world: &World) {
        for event in &world.events {
            let Event::Died { id, kind, place, angle, owner, site: false, .. } = event else { continue };
            let Some(name) = kind.health.as_ref().and_then(|h| h.remains.as_ref()) else { continue };
            let left = self.leftovers.entry(name.clone()).or_insert_with(|| world.kinds.leftovers(name));
            let Some((actor, wait)) = left else { continue };
            let family = Self::family(kind);
            // The large ones exist for few families only.
            let exists = if actor.contains("destruct_stone_") {
                family != "|palisade" || actor.contains("2x2")
            } else {
                actor.contains("destruct_hele_") && (family == "|clay" || family == "|han" || family == "|maur" && actor.contains("dock"))
            };
            let actor = if exists { format!("{actor}{family}") } else { actor.clone() };
            self.ruins.push(Ruin { id: *id, actor, place: [place.x.to_f32(), world.ground.height(*place).to_f32(), place.z.to_f32()], turn: angle.to_f32(), owner: *owner, wait: *wait });
        }
    }

    pub fn paint(&mut self, world: &World, number: u64) -> Frame {
        let time = seconds(world.time);
        self.watch_ruins(world);
        let mut shown = Vec::new();
        let mut extras = HashMap::new();
        self.acts.resize(world.objects.len(), (Act::Idle, 0.0));
        let water = world.ground.water().max(sim::fixed::Fixed::ZERO);
        for id in world.ids() {
            let seen = self.viewer.map_or(Seen::Visible, |v| world.seen(v, id));
            if seen == Seen::Hidden && self.viewer.is_some() {
                continue;
            }
            if seen == Seen::Fogged {
                let memory = world.memory(self.viewer.unwrap(), id).unwrap().clone();
                if memory.kind.look.only_in_editor {
                    continue;
                }
                let looks = world.object(id).map_or(id, |o| o.looks);
                let sort = self.sort(&memory.kind, memory.site, looks);
                let place = [memory.place.x.to_f32(), world.ground.height(memory.place).to_f32(), memory.place.z.to_f32()];
                let turn = memory.angle.to_f32();
                let site = if memory.site { flags::SITE } else { 0 };
                let most = memory.kind.health.as_ref().map_or(1.0, |h| h.max.to_f32());
                shown.push(Shown { id, looks, sort, owner: memory.owner, act: Act::Idle, flags: flags::FOGGED | site, load: 0, posture: 0, from: place, to: place, turn_from: turn, turn_to: turn, since: 0.0, beat: 0.0, interval: 0.0, speed: 0.0, health: memory.health.to_f32() / most, progress: if memory.site { memory.health.to_f32() / most } else { 1.0 }, fill: 1.0 });
                continue;
            }
            let (Some(object), Some(body)) = (world.object(id), world.body(id)) else { continue };
            if object.inside.is_some() || object.formation.is_some() {
                continue;
            }
            let kind = object.kind.clone();
            if kind.look.actor.is_empty() || kind.look.only_in_editor {
                continue;
            }
            let site = object.foundation.as_ref();
            let (act, beat, interval) = Self::act(world, id);
            if self.acts[id as usize].0 != act {
                self.acts[id as usize] = (act, time - TURN_SECONDS);
            }
            let lifted = world.lifted(id).to_f32();
            let height = |place| {
                let ground = world.ground.height(place);
                let ground = if kind.look.floats { ground.max(water) - kind.look.float_depth } else { ground };
                (ground + kind.look.altitude).to_f32() + lifted
            };
            let posture = world.posture(id).map(str::to_owned);
            let load = Self::load(world, id);
            let mark = |on: bool, flag: u16| if on { flag } else { 0 };
            let flags = mark(site.is_some(), flags::SITE)
                | mark(site.is_some_and(|s| s.begun), flags::SITE_BEGUN)
                | mark(object.fight.burning.iter().any(|b| world.kinds.words.text(b.name) == "Burning"), flags::BURNING)
                | mark(!object.garrison.is_empty(), flags::GARRISONED)
                | mark(object.gate.open, flags::OPEN)
                | mark(object.gate.locked, flags::LOCKED)
                | mark(object.turret.is_some(), flags::ON_TURRET)
                | mark(object.is_animal(), flags::ANIMAL)
                | mark(kind.name.starts_with("resource|"), flags::CARCASS)
                | mark(!object.production.queue.is_empty(), flags::BUSY)
                | mark(act == Act::Mine && object.orders.list.front().is_some_and(|o| matches!(&o.task, Task::Gather { good, .. } if RESOURCES[good.resource as usize] == "metal")), flags::ORE);
            let progress = match (site, &object.rebuilding) {
                (Some(_), _) => object.kind.health.as_ref().map_or(1.0, |h| object.health.to_f32() / h.max.to_f32()),
                (_, Some(change)) if change.ends > change.began => ((world.time - change.began) as f32 / (change.ends - change.began) as f32).clamp(0.0, 1.0),
                _ => 1.0,
            };
            let entry = Shown {
                id,
                looks: object.looks,
                sort: 0,
                owner: object.owner,
                act,
                flags,
                load,
                posture: 0,
                from: [body.previous.x.to_f32(), height(body.previous), body.previous.z.to_f32()],
                to: [body.position.x.to_f32(), height(body.position), body.position.z.to_f32()],
                turn_from: body.previous_angle.to_f32(),
                turn_to: body.angle.to_f32(),
                since: self.acts[id as usize].1,
                beat: seconds(beat),
                interval: interval as f32 / 1e6,
                speed: (body.position - body.previous).length().to_f32() / TURN_SECONDS as f32,
                health: kind.health.as_ref().map_or(1.0, |h| object.health.to_f32() / h.max.to_f32().max(0.001)),
                progress,
                fill: object.stock.as_ref().and_then(|s| Some(s.amount?.to_f32() / kind.supply.as_ref()?.max?.to_f32().max(1.0))).unwrap_or(1.0),
            };
            if let Some(extra) = Self::extra(world, object, progress) {
                extras.insert(id, extra);
            }
            let posture = posture.map_or(0, |name| self.posture(&name));
            let sort = self.sort(&kind, site.is_some(), entry.looks);
            shown.push(Shown { sort, posture, ..entry });
        }
        let flights = world.shots.iter().filter(|s| self.viewer.is_none_or(|v| world.sight.is_visible(v, s.from) || world.sight.is_visible(v, s.to))).filter_map(|shot| {
            let projectile = shot.attack().projectile.as_ref()?;
            // Mostly the figure of the shooter knows what it shoots with.
            let actor = if projectile.actor.is_empty() {
                self.projectiles.entry(shot.kind.look.actor.clone()).or_insert_with(|| format!("shot|{}", shot.kind.look.actor.trim_end_matches(".xml").replace("{phenotype}", "male")).into()).clone()
            } else {
                self.projectiles.entry(projectile.actor.clone()).or_insert_with(|| projectile.actor.trim_end_matches(".xml").into()).clone()
            };
            Some(Flight { actor, from: [shot.from.x.to_f32(), shot.from_height.to_f32(), shot.from.z.to_f32()], to: [shot.to.x.to_f32(), shot.to_height.to_f32(), shot.to.z.to_f32()], fired: seconds(shot.fired), hits: seconds(shot.hits), gravity: projectile.gravity.to_f32() })
        }).collect();
        self.watch_battle(world);
        self.watch_phases(world);
        let mut news = std::mem::take(&mut self.missed);
        news.extend(world.events.iter().filter_map(|e| self.tell(world, e)));
        let sight = self.viewer.map_or_else(Vec::new, |v| world.sight.picture(v));
        Frame { number, time, shown, extras, sorts: self.sorts.clone(), postures: self.postures.clone(), flights, news, ruins: std::mem::take(&mut self.ruins), sight, land_version: world.territories.version, milliseconds: 0.0, jumped: false, on_the_way: false, checksum: None, battle: self.battle.on }
    }

    fn extra(world: &World, object: &sim::world::Object, progress: f32) -> Option<Extra> {
        let kind = &object.kind;
        let mut extra = Extra::default();
        if let Some(capture) = &kind.capture && object.owner != GAIA {
            let whole = capture.points.to_f32().max(1.0);
            let share = |p: usize| object.fight.points.get(p).map_or(0.0, |v| v.to_f32() / whole);
            extra.capture.push((object.owner, share(object.owner as usize)));
            extra.capture.extend((0..object.fight.points.len()).filter(|p| *p != object.owner as usize && share(*p) > 0.0).map(|p| (p as u8, share(p))));
        }
        if let Some(promotion) = &kind.arms.promotion {
            extra.experience = (object.fight.experience.to_f32() / promotion.experience.to_f32().max(1.0)).min(1.0);
        }
        if object.foundation.is_none() && object.rebuilding.is_some() {
            if kind.arms.pack.is_some() { extra.packing = Some(progress) } else { extra.upgrade = Some(progress) }
        }
        extra.auras = object.auras.iter().filter_map(|a| {
            let aura = &world.kinds.auras[*a as usize].aura;
            let sign = aura.icon.rsplit('/').next()?.trim_end_matches(".png");
            Some((Arc::from(aura.name.as_str()), BAR_SIGNS.iter().position(|s| *s == sign)? as u8))
        }).collect();
        (!extra.capture.is_empty() || extra.experience > 0.0 || extra.packing.is_some() || extra.upgrade.is_some() || !extra.auras.is_empty()).then_some(extra)
    }

    fn watch_battle(&mut self, world: &World) {
        let Some(viewer) = self.viewer else { return };
        let done = world.events.iter().filter_map(|e| match e {
            Event::Attacked { target, by, damage, .. } if *by == viewer && world.object(*target).is_some_and(|t| t.owner != GAIA && t.owner != viewer) => Some(damage.to_f32()),
            _ => None,
        });
        self.battle.turn(done.sum());
    }

    /// Only remember the news of this turn for the next picture.
    pub fn skip(&mut self, world: &World) {
        self.watch_battle(world);
        self.watch_ruins(world);
        self.missed.extend(world.events.iter().filter_map(|e| self.tell(world, e)).collect::<Vec<_>>());
    }

    /// Forget what everybody was doing, after a jump to another moment.
    pub fn forget(&mut self) {
        self.acts.clear();
    }

    fn posture(&mut self, name: &str) -> u8 {
        if let Some(at) = self.postures.iter().position(|p| p == name) {
            return at as u8 + 1;
        }
        Arc::make_mut(&mut self.postures).push(name.to_owned());
        self.postures.len() as u8
    }

    /// Put an event into the form for the display, if the player may know about it.
    /// Tell when somebody begins to advance to the next phase or gives up on it.
    fn watch_phases(&mut self, world: &World) {
        self.phases.resize(world.players.len(), None);
        for (number, player) in world.players.iter().enumerate().skip(1) {
            let now = player.in_progress.iter().find(|t| t.starts_with("phase_")).map(|t| t.to_string());
            let before = &mut self.phases[number];
            if *before == now {
                continue;
            }
            let mut tell = |what: &'static str, text: &str| self.missed.push(News { what, player: number as u8, text: text.to_owned(), ..News::default() });
            if let Some(before) = before.as_ref().filter(|b| !player.researched.iter().any(|r| **r == ***b)) {
                tell("phase_aborted", before);
            }
            if let Some(now) = &now {
                tell("phase_started", now);
            }
            *before = now;
        }
    }

    /// Tell those who watch over the shoulder of a player whom that player commands.
    pub fn hear(&mut self, world: &World, player: u8, order: &Command) {
        if self.viewer != Some(player) {
            return;
        }
        let (ids, target, what): (&[Id], Option<Id>, &str) = match order {
            Command::Units { ids, duty, .. } => match duty {
                Duty::Repair { target, .. } => (ids, Some(*target), "repair"),
                Duty::Gather(target) => (ids, Some(*target), "gather"),
                Duty::Attack { target, .. } | Duty::Heal(target) | Duty::Return(target) | Duty::Garrison(target) | Duty::Occupy(target) | Duty::Guard(target) | Duty::Treasure(target) | Duty::Trade { target, .. } | Duty::CancelTrade(target) => (ids, Some(*target), ""),
                _ => (ids, None, ""),
            },
            Command::FocusFire { ids, target, .. } => (ids, Some(*target), ""),
            Command::Construct { ids, .. } | Command::Wall { ids, .. } | Command::Formation { ids, .. } | Command::Stance { ids, .. } | Command::Pack { ids, .. } | Command::Alarm { ids, .. } | Command::LockGate { ids, .. } | Command::Upgrade { ids, .. } => (ids, None, ""),
            Command::Rally { ids, .. } => (ids, None, "rally"),
            Command::BackToWork(ids) | Command::RemoveGuard(ids) | Command::LeaveTurret(ids) | Command::UnloadAll(ids) | Command::UnloadTurrets(ids) => (ids, None, ""),
            Command::Unload { holder, .. } => (std::slice::from_ref(holder), None, ""),
            Command::Train { ids, .. } => (ids, None, "train"),
            Command::Research { id, .. } => (std::slice::from_ref(id), None, "train"),
            Command::Delete(ids) => (ids, None, "delete"),
            _ => return,
        };
        let spot = |id: Id| world.body(id).map(|b| [b.position.x.to_f32(), world.height(id).to_f32(), b.position.z.to_f32()]);
        let place = if what == "repair" { target.and_then(spot) } else { ids.first().and_then(|i| spot(*i)) };
        self.missed.push(News { what: "ordered", player, id: ids.first().copied().unwrap_or(0), other: target.unwrap_or(0), text: what.to_owned(), place, ids: ids.to_vec(), ..News::default() });
    }

    fn tell(&self, world: &World, event: &Event) -> Option<News> {
        let spot = |id: Id| world.body(id).map(|b| [b.position.x.to_f32(), world.height(id).to_f32(), b.position.z.to_f32()]);
        let owner = |id: Id| world.object(id).map_or(GAIA, |o| o.owner);
        let sees = |id: Id| self.viewer.is_none_or(|v| world.sees(v, id) || owner(id) == v);
        let concerns = |player: u8| self.viewer.is_none_or(|v| v == player);
        let at = |what: &'static str, id: Id| News { what, id, player: owner(id), place: spot(id), ..News::default() };
        let flat = |place: sim::fixed::Vec2| [place.x.to_f32(), world.ground.height(place).max(world.ground.water()).to_f32(), place.z.to_f32()];
        let known = |place: sim::fixed::Vec2| self.viewer.is_none_or(|v| world.sight.is_visible(v, place));
        let news = match event.clone() {
            Event::Finished(id) if concerns(owner(id)) => at("finished", id),
            Event::Trained(id) if concerns(owner(id)) => at("trained", id),
            Event::Delivered(id, good, amount) if concerns(owner(id)) => News { amount: amount.to_f32(), to: good.resource, ..at("delivered", id) },
            Event::Message(player, text) if concerns(player) => News { what: "message", player, text: text.to_owned(), ..News::default() },
            Event::Told(player, text, number) if player == ALL || concerns(player) => News { what: "told", player, text: text.to_owned(), amount: number as f32, ..News::default() },
            Event::Flight(name) => News { what: "flight", text: name, ..News::default() },
            Event::Researched(player, name) if concerns(player) => News { what: "researched", player, text: name.to_string(), ..News::default() },
            Event::Struck(id, form) if sees(id) => News { text: format!("{form:?}").to_lowercase(), ..at("struck", id) },
            Event::Landed { from, place, struck } if known(place) => News { what: "landed", text: world.object(from).map_or_else(String::new, |o| o.kind.name.clone()), id: from, place: Some(flat(place)), amount: f32::from(u8::from(struck)), ..News::default() },
            Event::Attacked { target, attacker, by, damage, captured } if concerns(owner(target)) => News { other: attacker, to: by, amount: damage.to_f32(), text: if captured > damage { "capture" } else { "" }.to_owned(), ..at("attacked", target) },
            Event::Died { id, kind, owner, place, angle, by, site } if known(place) || concerns(owner) => {
                News { what: "died", id, player: owner, to: by.unwrap_or(255), other: u32::from(kind.supply.as_ref().is_some_and(|s| s.kill_first)), place: Some(flat(place)), turn: angle.to_f32(), text: kind.name.clone(), amount: f32::from(u8::from(site)), ..News::default() }
            }
            Event::Captured { id, from, to, .. } if sees(id) || concerns(from) || concerns(to) => News { player: from, to, ..at("captured", id) },
            Event::Owned { id, from, to } if sees(id) => News { player: from, to, ..at("owned", id) },
            Event::Changed { id, .. } if sees(id) => at("changed", id),
            Event::Promoted(id) if sees(id) => at("promoted", id),
            Event::Upgraded(id) if sees(id) => at("upgraded", id),
            Event::Packed(id, packed) if sees(id) => News { amount: f32::from(u8::from(packed)), ..at("packed", id) },
            Event::Healed(id, target) if sees(id) => News { other: target, ..at("healed", id) },
            Event::Panics(id) if sees(id) => at("panics", id),
            Event::Garrisoned(id, holder) if concerns(owner(holder)) => News { other: holder, place: spot(holder), ..at("garrisoned", id) },
            Event::Ungarrisoned(id, holder) if concerns(owner(id)) => News { other: holder, ..at("ungarrisoned", id) },
            Event::Traded(id, market, resource, amount) if concerns(owner(id)) => News { other: market, to: resource, amount: amount.to_f32(), ..at("traded", id) },
            Event::Bartered { player, sold, bought, given, got } if concerns(player) => {
                let mut amounts = [0.0; 4];
                amounts[sold as usize] = -given.to_f32();
                amounts[bought as usize] = got.to_f32();
                News { what: "bartered", player, amounts: Some(amounts), ..News::default() }
            }
            Event::Treasure(id, player) if concerns(player) => News { player, ..at("treasure", id) },
            Event::Gate(id, open) if sees(id) => News { amount: f32::from(u8::from(open)), ..at("gate", id) },
            Event::Alarm(id, on) if sees(id) => News { amount: f32::from(u8::from(on)), ..at("alarm", id) },
            Event::Tribute { from, to, amounts } if concerns(from) || concerns(to) => News { what: "tribute", player: from, to, amounts: Some(amounts.map(|a| a.to_f32())), ..News::default() },
            Event::Diplomacy { player, other, stance } => News { what: "diplomacy", player, to: other, amount: f32::from(stance), ..News::default() },
            Event::Defeated(player, text) => News { what: "defeated", player, text: text.to_owned(), ..News::default() },
            Event::Won(players, text) => News { what: "won", player: players.first().copied().unwrap_or(0), other: players.iter().fold(0, |all, p| all | 1 << p), text: text.to_owned(), ..News::default() },
            Event::Spied { player, target, unit } if concerns(player) => News { what: "spied", player, to: target, id: unit.unwrap_or(0), place: unit.and_then(spot), ..News::default() },
            _ => return None,
        };
        Some(news)
    }
}

pub fn countdown(world: &World, countdown: &Countdown) -> f64 {
    seconds(countdown.ends.saturating_sub(world.time))
}
