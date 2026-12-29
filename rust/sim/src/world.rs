//! The whole state of a match: players, objects and the ground they stand on.
use crate::TURN_MS;
use crate::changes::Rebuilding;
use crate::combat::{Fight, Shot};
use crate::commands::Wish;
use crate::arms::Form;
use crate::fixed::{Fixed, Vec2};
use crate::ground::{Ground, Obstacle, Rect, Use};
use crate::kind::{Amounts, Good, Kind, Shape, Solid, Word};
use crate::kinds::Kinds;
use crate::motion::{self, Body, Mover, Outline, distance};
use crate::obstacles::{Id, Obstacles, Standing};
use crate::players::Player;
use crate::random::Random;
use crate::territory::Territories;
use crate::town::{Foundation, Production};
use crate::rules::{Race, Rules};
use crate::scripts::Scripts;
use crate::sight::Sight;
use crate::statistics::Counted;
use crate::formation::Formation;
use crate::gates::Gate;
use crate::trade::Trade;
use crate::work::{Order, Orders, Task};
use std::collections::VecDeque;
use rayon::prelude::*;
use std::sync::Arc;

pub const GAIA: u8 = 0;
/// Side length of the squares in which objects are looked up.
const BUCKET: i32 = 32;

/// What is left of a resource and who works on it.
#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Stock {
    /// Nothing for endless supplies such as fields.
    pub amount: Option<Fixed>,
    /// Everybody who is on the way or at work, and those at work.
    pub gatherers: Vec<Id>,
    pub active: Vec<Id>,
    /// Time of the next growth or decay for every rule of the kind.
    pub changes: Vec<Option<u64>>,
}

impl Stock {
    pub fn new(kind: &Kind) -> Option<Self> {
        kind.supply.as_ref().map(|s| Self { amount: s.max, gatherers: Vec::new(), active: Vec::new(), changes: vec![None; s.changes.len()] })
    }
}

#[derive(serde::Serialize, serde::Deserialize)]
pub struct Object {
    pub id: Id,
    /// Which of the possible looks it has; only for the picture.
    pub looks: u32,
    pub owner: u8,
    #[serde(with = "crate::save::kind")]
    pub kind: Arc<Kind>,
    pub health: Fixed,
    pub stock: Option<Stock>,
    pub carrying: Option<(Good, Fixed)>,
    pub orders: Orders,
    pub production: Production,
    pub foundation: Option<Foundation>,
    /// People repairing or building this object with their speed.
    pub builders: Vec<(Id, Fixed)>,
    /// Auras that work on this object, sorted.
    pub auras: Vec<u16>,
    /// Building or ship the unit is in, and everybody who is in this object.
    pub inside: Option<Id>,
    pub garrison: Vec<Id>,
    pub turrets: Vec<Option<Id>>,
    /// The turret this unit stands on.
    pub turret: Option<(Id, usize)>,
    pub fight: Fight,
    pub rebuilding: Option<Rebuilding>,
    /// Allies may deliver here.
    pub shares: bool,
    /// Players who have bribed this unit and until when.
    pub spies: Vec<(u8, u64)>,
    pub trade: Trade,
    pub gate: Gate,
    /// When it earns the next resources by itself.
    pub next_income: u64,
    /// Work it had before it was called away.
    pub former_work: VecDeque<Order>,
    /// Leader of the formation this unit belongs to.
    pub leader: Option<Id>,
    /// Only for leaders.
    pub formation: Option<Box<Formation>>,
    /// Towers of a wall that this piece is attached to; it may overlap with what belongs to them.
    pub groups: [Id; 2],
    /// Nothing can harm it.
    pub invulnerable: bool,
}

/// Things that happened, for sounds and messages.
#[derive(Clone, Debug)]
pub enum Event {
    Added(Id),
    Removed(Id, Vec2),
    Finished(Id),
    Trained(Id),
    /// A unit that was ordered with this number leaves its building.
    Released { building: Id, number: u32, unit: Id },
    Delivered(Id, Good, Fixed),
    Message(u8, &'static str),
    Researched(u8, Arc<str>),
    /// Somebody strikes or shoots.
    Struck(Id, Form),
    Landed { from: Id, place: Vec2, struck: bool },
    Attacked { target: Id, attacker: Id, by: u8, damage: Fixed, captured: Fixed },
    Died { id: Id, kind: Arc<Kind>, owner: u8, place: Vec2, angle: Fixed, by: Option<u8>, site: bool },
    Captured { id: Id, kind: Arc<Kind>, from: u8, to: u8 },
    Owned { id: Id, from: u8, to: u8 },
    Changed { id: Id, from: Arc<Kind> },
    Promoted(Id),
    Upgraded(Id),
    Packed(Id, bool),
    Healed(Id, Id),
    Panics(Id),
    Garrisoned(Id, Id),
    Ungarrisoned(Id, Id),
    /// A trader has reached a market: who, where, the resource and how much it brought.
    Traded(Id, Id, u8, Fixed),
    Bartered { player: u8, sold: u8, bought: u8, given: Fixed, got: Fixed },
    Treasure(Id, u8),
    Gate(Id, bool),
    Alarm(Id, bool),
    Tribute { from: u8, to: u8, amounts: Amounts },
    Diplomacy { player: u8, other: u8, stance: i8 },
    Defeated(u8, &'static str),
    Won(Vec<u8>, &'static str),
    Spied { player: u8, target: u8, unit: Option<Id> },
    /// Units or a technology have been paid for and wait in the queue of a building.
    Queued { building: Id, player: u8, units: Option<(Arc<Kind>, i32)>, technology: Option<Arc<str>> },
    /// Something that a map has to say, with a number that belongs to it; player zero stands for everybody.
    Told(u8, &'static str, i32),
    /// The camera shall fly along this path of the map.
    Flight(String),
    /// Only told while a script listens.
    Ordered(u8, crate::scripts::Ordered),
}

/// Classes with a meaning for the rules.
pub struct WellKnown {
    pub domestic: Word,
    pub support: Word,
}

/// Finds objects near a place.
#[derive(serde::Serialize, serde::Deserialize)]
pub struct Lookup {
    per_side: i32,
    buckets: Vec<Vec<Id>>,
    /// Players with something worth attacking in the bucket, one bit each.
    owners: Vec<u32>,
}

impl Lookup {
    fn new(side: i32) -> Self {
        let per_side = side / BUCKET + 1;
        Self { per_side, buckets: vec![Vec::new(); (per_side * per_side) as usize], owners: vec![0; (per_side * per_side) as usize] }
    }

    fn cell(&self, p: Vec2) -> (i32, i32) {
        let limit = |v: Fixed| (v.floor() / BUCKET).clamp(0, self.per_side - 1);
        (limit(p.x), limit(p.z))
    }

    fn index(&self, p: Vec2) -> usize {
        let (x, z) = self.cell(p);
        (z * self.per_side + x) as usize
    }

    fn put(&mut self, p: Vec2, id: Id, owners: u32) {
        let index = self.index(p);
        self.buckets[index].push(id);
        self.owners[index] |= owners;
    }

    fn take(&mut self, p: Vec2, id: Id) {
        let index = self.index(p);
        self.buckets[index].retain(|i| *i != id);
    }

    fn cells(&self, p: Vec2, radius: Fixed) -> impl Iterator<Item = usize> + use<> {
        let reach = Vec2::new(radius, radius);
        let ((x0, z0), (x1, z1), per_side) = (self.cell(p - reach), self.cell(p + reach), self.per_side);
        (z0..=z1).flat_map(move |z| (x0..=x1).map(move |x| (z * per_side + x) as usize))
    }

    fn near(&self, p: Vec2, radius: Fixed) -> impl Iterator<Item = Id> {
        self.cells(p, radius).flat_map(|b| self.buckets[b].iter().copied())
    }
}

pub struct World {
    pub scripts: Scripts,
    pub kinds: Kinds,
    pub ground: Ground,
    pub obstacles: Obstacles,
    pub bodies: Vec<Option<Body>>,
    pub objects: Vec<Option<Object>>,
    pub players: Vec<Player>,
    /// Time since the start of the match in microseconds.
    pub time: u64,
    pub events: Vec<Event>,
    /// Technologies that nobody has to order.
    pub(crate) automatic: Vec<String>,
    pub(crate) resting: Lookup,
    pub(crate) moving: Lookup,
    pub shots: Vec<Shot>,
    pub random: Random,
    pub words: WellKnown,
    pub territories: Territories,
    pub sight: Sight,
    pub(crate) counted: Counted,
    /// How much the prices of the resources differ from the normal ones.
    pub barter: [Fixed; 4],
    pub rules: Rules,
    pub race: Race,
    /// Requests to players controlled by the computer that they have not answered yet.
    pub wishes: Vec<Wish>,
}

impl World {
    pub fn new(mut kinds: Kinds, ground: Ground, mut players: Vec<Player>) -> Self {
        let side = ground.side();
        let teams: Vec<Option<u8>> = players.iter().map(|p| p.team).collect();
        for (number, player) in players.iter_mut().enumerate() {
            if player.stances.len() != teams.len() {
                player.stances = (0..teams.len()).map(|other| if other == number || player.team.is_some() && player.team == teams[other] { 1 } else { -1 }).collect();
            }
            if let Some(node) = kinds.node(&format!("special/players/{}", player.civ)) {
                player.read_people(&node, &mut kinds.words);
            }
        }
        let automatic = kinds.technologies.values().filter(|t| t.automatic || t.choice.is_some()).map(|t| t.name.clone()).collect();
        let territories = Territories::new(&ground);
        let sight = Sight::new(side, ground.is_circular(), players.len());
        let counted = Counted::new(&mut kinds.words);
        let words = WellKnown { domestic: kinds.words.number("Domestic"), support: kinds.words.number("Support") };
        // Number 0 is never used, so that it can stand for nothing.
        Self { kinds, obstacles: Obstacles::new(side), ground, bodies: vec![None], objects: vec![None], players, time: 0, events: Vec::new(), automatic, resting: Lookup::new(side), moving: Lookup::new(side), shots: Vec::new(), random: Random::new(0), words, territories, sight, counted, barter: [Fixed::ZERO; 4], rules: Rules::default(), race: Race::default(), wishes: Vec::new(), scripts: Scripts::default() }
    }

    pub fn object(&self, id: Id) -> Option<&Object> {
        self.objects.get(id as usize)?.as_ref()
    }

    pub fn object_mut(&mut self, id: Id) -> Option<&mut Object> {
        self.objects.get_mut(id as usize)?.as_mut()
    }

    pub fn body(&self, id: Id) -> Option<&Body> {
        self.bodies.get(id as usize)?.as_ref()
    }

    pub fn body_mut(&mut self, id: Id) -> Option<&mut Body> {
        self.bodies.get_mut(id as usize)?.as_mut()
    }

    pub fn ids(&self) -> impl Iterator<Item = Id> + use<> {
        1..self.objects.len() as Id
    }

    /// Put a new object on the map.
    pub fn add(&mut self, name: &str, owner: u8, place: Vec2, angle: Fixed) -> Result<Id, String> {
        let kind = self.kinds.of(name, owner, &[])?;
        let id = self.objects.len() as Id;
        self.add_as(id, kind, owner, place, angle, None);
        Ok(id)
    }

    pub(crate) fn add_as(&mut self, id: Id, kind: Arc<Kind>, owner: u8, place: Vec2, angle: Fixed, foundation: Option<Foundation>) {
        let outline = outline_of(&kind, place, angle);
        let blocks = kind.obstruction.as_ref().is_some_and(|o| o.blocks_movement);
        let stock = Stock::new(&kind);
        let fight = Fight::new(&kind, owner, self.players.len(), self.time);
        let health = if foundation.is_some() { Fixed::ONE } else { kind.health.as_ref().map_or(Fixed::ZERO, |h| h.max) };
        let object = Object { id, looks: id, owner, health, stock, carrying: None, orders: Orders::default(), production: Production::default(), foundation, builders: Vec::new(), auras: Vec::new(), inside: None, garrison: Vec::new(), turrets: vec![None; kind.arms.turrets.len()], turret: None, fight, rebuilding: None, shares: kind.dropsite.as_ref().is_some_and(|d| d.sharable), spies: Vec::new(), trade: Trade::default(), gate: Gate::default(), next_income: 0, former_work: VecDeque::new(), leader: None, formation: kind.formation.as_ref().map(|_| Box::default()), groups: [0; 2], invulnerable: false, kind: kind.clone() };
        let body = Body { position: place, previous: place, angle, previous_angle: angle, outline, blocks, owner, idle: true, away: false, fixed: false, mover: kind.motion.as_ref().map(Mover::new) };
        while self.objects.len() <= id as usize {
            self.objects.push(None);
            self.bodies.push(None);
        }
        self.objects[id as usize] = Some(object);
        self.bodies[id as usize] = Some(body);
        self.enter_place(id);
        self.stand(id);
        self.count_sort(id, 1);
        self.count(id, 1);
        self.events.push(Event::Added(id));
    }

    /// Enter the outline of something that does not move into the list of obstacles.
    pub(crate) fn stand(&mut self, id: Id) {
        let (Some(object), Some(body)) = (self.object(id), self.body(id)) else { return };
        let Some(obstruction) = object.kind.obstruction.clone().filter(|_| body.mover.is_none()) else { return };
        let Solid::Static(parts) = obstruction.solid else { return };
        // People walk over building sites until the work has begun.
        let begun = object.foundation.as_ref().is_none_or(|f| f.begun);
        let gate = object.gate;
        // Paths lead through gates that are not locked; if they stay shut, one has to wait in front of them.
        let closed = object.kind.arms.gate_range.is_none() || gate.locked && !gate.open;
        let (position, angle) = (body.position, body.angle);
        for (offset, width, depth) in parts {
            let rect = Rect::new(position + offset.rotated(angle), angle, width, depth);
            self.obstacles.add(Standing { id, obstacle: Obstacle { rect, blocks_paths: obstruction.blocks_pathfinding && begun && closed, blocks_buildings: obstruction.blocks_foundation }, blocks_movement: obstruction.blocks_movement && begun && !gate.open });
        }
    }

    pub(crate) fn unstand(&mut self, id: Id) {
        if let Some(Outline::Square(rect)) = self.body(id).map(|b| b.outline) {
            self.obstacles.remove(id, &rect);
        }
    }

    /// Count population and housing of an object for its owner.
    pub(crate) fn count(&mut self, id: Id, sign: i32) {
        let Some(object) = self.object(id) else { return };
        if object.foundation.is_some() {
            return;
        }
        let (kind, owner) = (object.kind.clone(), object.owner as usize);
        let player = &mut self.players[owner];
        let (people, housing) = (kind.cost.as_ref().map_or(0, |c| c.population), kind.population_bonus);
        player.count_classes(&kind.classes, &kind.name, sign);
        player.population += people * sign;
        player.housing += housing * sign;
    }

    /// Count an object for the limit of its sort; building sites count, too.
    fn count_sort(&mut self, id: Id, sign: i32) {
        let Some(object) = self.object(id) else { return };
        let (kind, owner) = (object.kind.clone(), object.owner as usize);
        if let Some(sort) = kind.sort() {
            self.players[owner].count_sort(sort, sign);
        }
    }

    pub(crate) fn recount(&mut self, id: Id, sign: i32) {
        self.count(id, sign);
        self.count_sort(id, sign);
    }

    // Finding objects by their place

    fn owner_bit(&self, id: Id) -> u32 {
        self.object(id).filter(|o| o.is_threat()).map_or(0, |o| 1 << o.owner)
    }

    pub(crate) fn enter_place(&mut self, id: Id) {
        // Leaders of formations are only thought of.
        if self.object(id).is_some_and(|o| o.formation.is_some()) {
            return;
        }
        let (Some(body), bit) = (self.body(id), self.owner_bit(id)) else { return };
        let (place, moves) = (body.position, body.mover.is_some());
        if moves { &mut self.moving } else { &mut self.resting }.put(place, id, bit);
    }

    pub(crate) fn forget_place(&mut self, id: Id) {
        let Some(place) = self.body(id).map(|b| b.position) else { return };
        self.resting.take(place, id);
        self.moving.take(place, id);
        self.bucket_changed(id);
    }

    /// The owner of something has changed.
    pub(crate) fn bucket_changed(&mut self, id: Id) {
        let Some(place) = self.body(id).map(|b| b.position) else { return };
        let index = self.resting.index(place);
        self.resting.owners[index] = self.resting.buckets[index].iter().fold(0, |all, i| all | self.owner_bit(*i));
        let index = self.moving.index(place);
        self.moving.owners[index] |= self.owner_bit(id);
    }

    /// A unit was put somewhere else during the turn.
    pub(crate) fn moved(&mut self, id: Id) {
        self.moving.buckets.iter_mut().for_each(|b| b.retain(|i| *i != id));
        self.enter_place(id);
    }

    /// Quick check whether it is worth looking for enemies.
    pub(crate) fn enemies_around(&self, player: u8, place: Vec2, radius: Fixed) -> bool {
        let found = [&self.resting, &self.moving].into_iter().flat_map(|l| l.cells(place, radius).map(|c| l.owners[c])).fold(0, |all, o| all | o);
        self.players[player as usize].stances.iter().enumerate().any(|(p, stance)| *stance < 0 && found & (1 << p) != 0)
    }

    /// Call `action` for all objects in the radius with the square of their distance, in no particular order.
    pub(crate) fn each_near(&self, place: Vec2, radius: Fixed, mut action: impl FnMut(&Object, i64)) {
        let limit = i64::from(radius.0) * i64::from(radius.0);
        for id in self.resting.near(place, radius).chain(self.moving.near(place, radius)) {
            let (Some(body), Some(object)) = (self.body(id), self.object(id)) else { continue };
            let square = (body.position - place).square();
            if square <= limit && object.inside.is_none() {
                action(object, square);
            }
        }
    }

    /// Replace the values of an object; health and similar things keep their share of the maximum.
    pub(crate) fn change_kind(&mut self, id: Id, new: Arc<Kind>) {
        self.count(id, -1);
        self.count_sort(id, -1);
        let object = self.objects[id as usize].as_mut().unwrap();
        let old = std::mem::replace(&mut object.kind, new.clone());
        if let (Some(before), Some(now)) = (&old.health, &new.health) && before.max != now.max {
            object.health = if object.health == before.max { now.max } else { object.health.mul_div(now.max, before.max).max(Fixed::ONE) };
        }
        if let (Some(before), Some(now)) = (&old.capture, &new.capture) && before.points != now.points && before.points > Fixed::ZERO {
            object.fight.points.iter_mut().for_each(|p| *p = p.mul_div(now.points, before.points));
        }
        if let Some(stock) = &mut object.stock && let Some(most) = new.supply.as_ref().and_then(|s| s.max) {
            stock.amount = stock.amount.map(|a| a.min(most));
        }
        let unseated: Vec<Id> = object.turrets.iter().skip(new.arms.turrets.len()).flatten().copied().collect();
        if let Some(body) = self.bodies[id as usize].as_mut() && let (Some(mover), Some(motion)) = (&mut body.mover, &new.motion) {
            mover.change(motion);
        }
        for unit in unseated {
            self.leave_turret(unit, true);
        }
        self.object_mut(id).unwrap().turrets.resize(new.arms.turrets.len(), None);
        self.count_sort(id, 1);
        self.count(id, 1);
    }

    /// Place of an object that is not inside another one.
    pub fn place_in_world(&self, id: Id) -> Option<Vec2> {
        self.object(id).filter(|o| o.inside.is_none())?;
        self.body(id).map(|b| b.position)
    }

    pub fn remove(&mut self, id: Id) {
        if self.object(id).is_some_and(|o| o.formation.as_ref().is_some_and(|f| !f.members.is_empty())) {
            self.disband(id);
            return;
        }
        self.leave_formation(id);
        let Some(place) = self.body(id).map(|b| b.position) else { return };
        // Whoever is inside gets out if possible.
        self.evict(id, |_, _| true);
        for unit in self.object(id).map(|o| o.turrets.iter().flatten().copied().collect::<Vec<_>>()).unwrap_or_default() {
            self.leave_turret(unit, true);
        }
        let object = self.object(id).unwrap();
        let (inside, turret) = (object.inside, object.turret);
        if let Some(holder) = inside.and_then(|h| self.object_mut(h)) {
            holder.garrison.retain(|g| *g != id);
        }
        if let Some((holder, point)) = turret && let Some(holder) = self.object_mut(holder) {
            holder.turrets[point] = None;
        }
        self.stop_guarding(id);
        for guard in self.object(id).unwrap().fight.guarded_by.clone() {
            self.stop_guarding(guard);
        }
        self.stop_rebuilding(id);
        self.clear_production(id);
        self.refund_foundation(id);
        self.leave_work(id);
        self.unstand(id);
        self.count(id, -1);
        self.count_sort(id, -1);
        self.forget_place(id);
        self.objects[id as usize] = None;
        self.bodies[id as usize] = None;
        self.events.push(Event::Removed(id, place));
    }

    /// Objects whose middle is within the radius, closest first.
    pub fn near(&self, place: Vec2, radius: Fixed, mut wanted: impl FnMut(&Object) -> bool) -> Vec<Id> {
        let limit = i64::from(radius.0) * i64::from(radius.0);
        let mut found: Vec<(i64, Id)> = self.resting.near(place, radius).chain(self.moving.near(place, radius)).filter_map(|id| Some((self.body(id)?.position - place, id))).map(|(way, id)| (way.square(), id)).filter(|&(d, id)| d <= limit && self.object(id).is_some_and(|o| o.inside.is_none() && wanted(o))).collect();
        found.sort_unstable();
        found.into_iter().map(|(_, id)| id).collect()
    }

    /// Like `near`, but around the outline of an object, closest middle first.
    pub fn near_object(&self, id: Id, radius: Fixed, wanted: impl Fn(&Object) -> bool) -> Vec<Id> {
        let size = |id: Id| self.body(id).map_or(Fixed::ZERO, |b| match b.outline {
            Outline::Round(radius) => radius,
            Outline::Square(rect) => rect.half.length(),
        });
        let Some(place) = self.place_in_world(id) else { return Vec::new() };
        let reach = radius + size(id);
        self.near(place, reach + Fixed::int(40), |o| o.id != id && wanted(o)).into_iter().filter(|o| (self.body(*o).unwrap().position - place).length() <= reach + size(*o)).collect()
    }

    /// Distance between the outlines of two objects.
    pub fn apart(&self, a: Id, b: Id) -> Option<Fixed> {
        let (a, b) = (self.body(a)?, self.body(b)?);
        Some(distance(a.outline, a.position, b.outline, b.position))
    }

    pub fn is_ally(&self, a: u8, b: u8) -> bool {
        self.players[a as usize].stances[b as usize] > 0
    }

    pub fn is_mutual_ally(&self, a: u8, b: u8) -> bool {
        self.is_ally(a, b) && self.is_ally(b, a)
    }

    pub fn is_neutral(&self, a: u8, b: u8) -> bool {
        self.players[a as usize].stances[b as usize] == 0
    }

    pub fn is_enemy(&self, a: u8, b: u8) -> bool {
        self.players[a as usize].stances[b as usize] < 0
    }

    /// Change how a player stands to another one. Who is declared war upon answers in kind.
    pub fn set_stance(&mut self, player: u8, other: u8, stance: i8) {
        if player == other || self.players[player as usize].team_locked || self.race.ceasefire_ends.is_some() {
            return;
        }
        self.players[player as usize].stances[other as usize] = stance;
        let back = &mut self.players[other as usize].stances[player as usize];
        *back = (*back).min(stance);
        self.events.push(Event::Diplomacy { player, other, stance });
        // Guests who are no longer welcome have to leave.
        for id in self.ids() {
            if self.object(id).is_some_and(|o| o.owner == player || o.owner == other) {
                self.check_guests(id);
            }
        }
        self.check_last();
    }

    /// Everything that happens before the first turn, when all objects of the map are there.
    pub fn begin(&mut self) {
        for player in 1..self.players.len() as u8 {
            if self.players[player as usize].difficulty.is_some() {
                let civ = self.players[player as usize].civ.clone();
                self.kinds.prepare(&civ);
                self.renew_player(player);
            }
        }
        self.learn_automatically();
        self.update_auras();
        self.update_territories();
        self.update_ground();
        self.update_sight();
        self.start_race();
    }

    /// Advance the match by one turn.
    pub fn step(&mut self) {
        self.time += u64::from(TURN_MS) * 1000;
        self.learn_automatically();
        self.pay_players();
        self.update_barter();
        self.update_auras();
        self.update_territories();
        self.update_ground();
        motion::announce(&mut self.bodies, &self.ground, &self.obstacles);
        self.land_shots();
        // Looking around is the most work, but changes nothing: everybody can do it at the same time.
        let count = self.objects.len();
        let mut wishes: Vec<Option<Task>> = (0..count as Id).into_par_iter().with_min_len(64).map(|id| self.wish(id)).collect();
        let turn = self.time / (u64::from(TURN_MS) * 1000);
        for id in self.ids() {
            if self.object(id).is_none() {
                continue;
            }
            self.suffer(id);
            if (turn + u64::from(id)).is_multiple_of(1000 / u64::from(TURN_MS)) {
                self.every_second(id);
            }
            self.produce(id);
            self.earn(id);
            self.operate_gate(id);
            self.rebuild(id);
            self.shoot(id);
            self.think(id, wishes.get_mut(id as usize).and_then(Option::take));
            self.grow(id);
        }
        self.update_ground();
        motion::step(&mut self.bodies, &self.ground, &self.obstacles);
        for id in self.ids() {
            self.carry_turrets(id);
        }
        self.moving.buckets.iter_mut().for_each(Vec::clear);
        self.moving.owners.fill(0);
        for id in self.ids() {
            if let Some(body) = &self.bodies[id as usize] && body.mover.is_some() && !body.away {
                self.enter_place(id);
            }
        }
        let time = self.time;
        self.objects.iter_mut().flatten().filter(|o| !o.spies.is_empty()).for_each(|o| o.spies.retain(|s| s.1 > time));
        self.update_sight();
        self.update_race();
        self.run_scripts();
        self.write_history();
    }

    pub fn update_ground(&mut self) {
        if !self.obstacles.changed.is_empty() {
            let changed = std::mem::take(&mut self.obstacles.changed);
            self.ground.update(&changed, self.obstacles.all());
        }
    }

    /// Resources that grow back or spoil.
    fn grow(&mut self, id: Id) {
        let time = self.time;
        let Some(object) = self.object_mut(id) else { return };
        let (Some(supply), Some(stock)) = (&object.kind.supply, &mut object.stock) else { return };
        let Some(amount) = stock.amount else { return };
        let most = supply.max.unwrap_or(Fixed::ZERO);
        let (mut now, alive, at_work) = (amount, object.kind.health.is_some(), !stock.active.is_empty());
        for (rule, due) in supply.changes.iter().zip(&mut stock.changes) {
            let asks = |a: &str| rule.state.iter().any(|s| s == a);
            let fits = |yes: &str, no: &str, is: bool| asks(yes) == asks(no) || asks(if is { yes } else { no });
            let active = fits("alive", "dead", alive) && fits("gathered", "notGathered", at_work) && rule.lower.is_none_or(|l| now >= l) && now <= rule.upper.unwrap_or(most) && !(rule.value > Fixed::ZERO && now >= most);
            if !active {
                *due = None;
                continue;
            }
            let interval = u64::from(rule.interval.max(1)) * 1000;
            let mut next = due.unwrap_or(time + interval);
            while next <= time {
                now = (now + rule.value).clamp(Fixed::ZERO, most);
                next += interval;
            }
            *due = Some(next);
        }
        stock.amount = Some(now);
        if now == Fixed::ZERO {
            self.remove(id);
        }
    }

    /// Radius of the footprint, used to find room around an object.
    pub(crate) fn footprint(&self, id: Id) -> Option<Shape> {
        self.object(id)?.kind.footprint
    }

    /// Number that differs as soon as anything in the match differs.
    pub fn checksum(&self) -> u64 {
        let mut hash = 0xcbf2_9ce4_8422_2325u64;
        let mut mix = |value: i64| hash = (hash ^ value as u64).wrapping_mul(0x100_0000_01b3);
        for (body, object) in self.bodies.iter().flatten().zip(self.objects.iter().flatten()) {
            for value in [body.position.x.0, body.position.z.0, body.angle.0, object.health.0, object.id as i32, i32::from(object.owner), object.carrying.map_or(0, |c| c.1.0), object.stock.as_ref().and_then(|s| s.amount).map_or(0, |a| a.0), object.fight.experience.0] {
                mix(i64::from(value));
            }
        }
        for player in &self.players {
            player.resources.iter().for_each(|r| mix(r.0));
            mix(i64::from(player.population));
        }
        hash
    }
}

/// The area an object occupies.
pub(crate) fn outline_of(kind: &Kind, place: Vec2, angle: Fixed) -> Outline {
    match kind.obstruction.as_ref().map(|o| &o.solid) {
        Some(Solid::Unit) => Outline::Round(kind.motion.as_ref().map_or(Fixed::ZERO, |m| Use::Walk(m.passability).clearance())),
        Some(Solid::Static(parts)) if parts.len() == 1 => Outline::Square(Rect::new(place, angle, parts[0].1, parts[0].2)),
        Some(Solid::Static(parts)) => {
            let reach = |f: &dyn Fn(&(Vec2, Fixed, Fixed)) -> Fixed| parts.iter().map(f).max().unwrap_or(Fixed::ZERO) * 2;
            let abs = |v: Fixed| Fixed(v.0.abs());
            Outline::Square(Rect::new(place, angle, reach(&|p| abs(p.0.x) + p.1 / 2), reach(&|p| abs(p.0.z) + p.2 / 2)))
        }
        None => Outline::Round(Fixed::ZERO),
    }
}
