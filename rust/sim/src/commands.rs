//! Everything a player can order. Commands are the only way in which players influence the match, so that sending and
//! storing them is enough for multiplayer and replays.
use crate::arms::Stance;
use crate::behaviour::Route;
use crate::fixed::{Fixed, PI, Vec2};
use crate::kind::{Amounts, Classes, Good, RESOURCES};
use crate::obstacles::Id;
use crate::players::State;
use crate::scripts::Ordered;
use crate::town::Rally;
use crate::work::{BESIDE, Order, Task};
use crate::world::{Event, GAIA, World};
use serde::{Deserialize, Serialize};
use std::collections::BTreeSet;
use std::sync::Arc;

/// What enemies to look for on the way; the lists of classes are written like `Structure Unit+!Animal`.
#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
pub struct Hunt {
    pub capture: bool,
    pub only: Option<String>,
    pub except: Option<String>,
    /// Enemies that are left to others.
    #[serde(default)]
    pub veto: Vec<Id>,
}

/// Orders for units.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub enum Duty {
    Walk(Vec2),
    AttackWalk(Vec2, Hunt),
    Patrol(Vec2, Hunt),
    Attack { target: Id, capture: bool },
    Heal(Id),
    Repair { target: Id, go_on: bool },
    Gather(Id),
    /// `resource` is written like `food.fruit`.
    GatherNear { place: Vec2, resource: String, kind: String },
    Return(Id),
    Garrison(Id),
    Occupy(Id),
    Guard(Id),
    Treasure(Id),
    TreasureNear(Vec2),
    Trade { target: Id, source: Option<Id>, route: Vec<Vec2> },
    CancelTrade(Id),
    Stop,
    /// Drop everything and fight somewhere.
    CallToArms(Vec2, Hunt),
}

/// What new units do at a rally point.
#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
pub enum Errand {
    /// Whatever makes sense with the target.
    #[default]
    Any,
    Walk,
    AttackWalk(Hunt),
    Patrol(Hunt),
    Attack { capture: bool },
    Gather,
    GatherNear { resource: String, kind: String },
    Repair,
    Garrison,
    Occupy,
    Trade { source: Option<Id> },
    Treasure,
    TreasureNear,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Piece {
    pub kind: String,
    pub place: Vec2,
    pub angle: Fixed,
    pub is_tower: bool,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub enum Cheat {
    Resource(u8, i32),
    RevealMap,
    Housing,
    MostPopulation,
    Convert { ids: Vec<Id>, player: Option<u8> },
    Kill(Vec<Id>),
    Defeat(u8),
    Create { building: Option<Id>, kinds: Vec<String>, count: i32 },
    FastActions,
    NextPhase,
    /// A name, or the number of the technology in the building with `true` for the upper one of a pair.
    Research(String),
    ResearchNumber { building: Id, number: usize, upper: bool },
    Everything(i32),
    Promote(Vec<Id>),
    ControlAll(bool),
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub enum Command {
    Units { ids: Vec<Id>, duty: Duty, queued: bool, front: bool, formation: Option<String> },
    /// Everybody walks to their own place. With `hunt` they fight on the way.
    Spread { places: Vec<(Id, Vec2)>, hunt: Option<Hunt>, queued: bool, front: bool },
    Formation { ids: Vec<Id>, name: String },
    BackToWork(Vec<Id>),
    RemoveGuard(Vec<Id>),
    Stance { ids: Vec<Id>, stance: Stance },
    Pack { ids: Vec<Id>, pack: bool, queued: bool, front: bool },
    CancelPack(Vec<Id>),
    LeaveTurret(Vec<Id>),
    Train { ids: Vec<Id>, kind: String, count: i32, front: bool },
    Research { id: Id, name: String, front: bool },
    StopProduction { id: Id, number: u32 },
    AutoQueue { ids: Vec<Id>, on: bool },
    Construct { ids: Vec<Id>, kind: String, place: Vec2, angle: Fixed, go_on: bool, queued: bool, front: bool, formation: Option<String> },
    /// Put up a building site without sending anybody there; `by` must be able to build it.
    Site { by: Id, kind: String, place: Vec2, angle: Fixed },
    /// `start` and `end` are existing towers that the wall is attached to.
    Wall { ids: Vec<Id>, pieces: Vec<Piece>, start: Option<Id>, end: Option<Id>, go_on: bool, queued: bool },
    Delete(Vec<Id>),
    FocusFire { ids: Vec<Id>, target: Id, queued: bool, front: bool },
    /// No points remove the rally point.
    Rally { ids: Vec<Id>, points: Vec<Rally>, queued: bool },
    Unload { holder: Id, ids: Vec<Id> },
    /// All units of a kind or only one of them.
    UnloadKind { holders: Vec<Id>, group: String, owner: u8, all: bool },
    UnloadAll(Vec<Id>),
    UnloadOwn(Vec<Id>),
    UnloadTurrets(Vec<Id>),
    Alarm { ids: Vec<Id>, raise: bool },
    LockGate { ids: Vec<Id>, lock: bool },
    Upgrade { ids: Vec<Id>, kind: String },
    CancelUpgrade(Vec<Id>),
    ShareDropsites { ids: Vec<Id>, shared: bool },
    TradingGoods([u8; 4]),
    Barter { sell: u8, buy: u8, amount: i32 },
    Tribute { to: u8, amounts: Amounts },
    Diplomacy { to: u8, stance: i8 },
    Spy(u8),
    /// Ask allies played by the computer for something.
    AskAttack(u8),
    AskTribute { from: u8, resource: u8 },
    AskDiplomacy { to: u8, stance: i8 },
    Resign,
    Cheat(Cheat),
    /// A lesson of a tutorial has been read.
    Ready,
}

/// So many things one can have in mind for later.
pub(crate) const MOST_QUEUED: usize = 500;
/// How far outside of the map a place may be. Clicks just beside it are fine.
const BESIDE_THE_MAP: i32 = 100;

impl Command {
    /// Orders come from other computers, and those may send anything. Bring what makes no sense into the range that the
    /// rules can deal with; false if there is nothing to save. `side` is the length of the map.
    pub fn tidy(&mut self, side: i32) -> bool {
        const MOST_IDS: usize = 5000;
        const MOST_TEXT: usize = 500;
        let on_map = |place: &mut Vec2| {
            let (from, to) = (Fixed::int(-BESIDE_THE_MAP), Fixed::int(side + BESIDE_THE_MAP));
            *place = Vec2::new(place.x.clamp(from, to), place.z.clamp(from, to));
        };
        let turned = |angle: &mut Fixed| *angle = (*angle).clamp(PI * -8, PI * 8);
        let short = |text: &str| text.len() <= MOST_TEXT;
        let hunts = |hunt: &Hunt| hunt.veto.len() <= MOST_IDS && hunt.only.as_deref().is_none_or(short) && hunt.except.as_deref().is_none_or(short);
        match self {
            Self::Units { ids, duty, formation, .. } => {
                let fine = match duty {
                    Duty::Walk(place) | Duty::TreasureNear(place) => {
                        on_map(place);
                        true
                    }
                    Duty::AttackWalk(place, hunt) | Duty::Patrol(place, hunt) | Duty::CallToArms(place, hunt) => {
                        on_map(place);
                        hunts(hunt)
                    }
                    Duty::GatherNear { place, resource, kind } => {
                        on_map(place);
                        short(resource) && short(kind)
                    }
                    Duty::Trade { route, .. } => {
                        route.iter_mut().for_each(on_map);
                        route.len() <= MOST_QUEUED
                    }
                    _ => true,
                };
                fine && ids.len() <= MOST_IDS && formation.as_deref().is_none_or(short)
            }
            Self::Spread { places, hunt, .. } => {
                places.iter_mut().for_each(|p| on_map(&mut p.1));
                places.len() <= MOST_IDS && hunt.as_ref().is_none_or(hunts)
            }
            Self::Formation { ids, name } => ids.len() <= MOST_IDS && short(name),
            Self::Train { ids, kind, count, .. } => {
                *count = (*count).min(10_000);
                ids.len() <= MOST_IDS && short(kind)
            }
            Self::Research { name, .. } => short(name),
            Self::Construct { ids, kind, place, angle, formation, .. } => {
                on_map(place);
                turned(angle);
                ids.len() <= MOST_IDS && short(kind) && formation.as_deref().is_none_or(short)
            }
            Self::Site { kind, place, angle, .. } => {
                on_map(place);
                turned(angle);
                short(kind)
            }
            Self::Wall { ids, pieces, .. } => {
                for piece in pieces.iter_mut() {
                    on_map(&mut piece.place);
                    turned(&mut piece.angle);
                }
                ids.len() <= MOST_IDS && pieces.len() <= MOST_QUEUED && pieces.iter().all(|p| short(&p.kind))
            }
            Self::Rally { ids, points, .. } => {
                let fine = points.iter_mut().all(|p| {
                    on_map(&mut p.place);
                    match &p.errand {
                        Errand::AttackWalk(hunt) | Errand::Patrol(hunt) => hunts(hunt),
                        Errand::GatherNear { resource, kind } => short(resource) && short(kind),
                        _ => true,
                    }
                });
                fine && ids.len() <= MOST_IDS && points.len() <= MOST_QUEUED
            }
            Self::UnloadKind { holders: ids, group, .. } => ids.len() <= MOST_IDS && short(group),
            Self::Upgrade { ids, kind } => ids.len() <= MOST_IDS && short(kind),
            Self::BackToWork(ids)
            | Self::RemoveGuard(ids)
            | Self::CancelPack(ids)
            | Self::LeaveTurret(ids)
            | Self::Delete(ids)
            | Self::UnloadAll(ids)
            | Self::UnloadOwn(ids)
            | Self::UnloadTurrets(ids)
            | Self::CancelUpgrade(ids)
            | Self::Stance { ids, .. }
            | Self::Pack { ids, .. }
            | Self::AutoQueue { ids, .. }
            | Self::FocusFire { ids, .. }
            | Self::Unload { ids, .. }
            | Self::Alarm { ids, .. }
            | Self::LockGate { ids, .. }
            | Self::ShareDropsites { ids, .. }
            | Self::Cheat(Cheat::Convert { ids, .. } | Cheat::Kill(ids) | Cheat::Promote(ids)) => ids.len() <= MOST_IDS,
            Self::Cheat(Cheat::Create { kinds, count, .. }) => {
                *count = (*count).min(1000);
                kinds.len() <= 20 && kinds.iter().all(|k| short(k))
            }
            Self::Cheat(Cheat::Research(name)) => short(name),
            _ => true,
        }
    }
}

/// Requests to players controlled by the computer.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub enum Wish {
    Attack { from: u8, against: u8 },
    Tribute { from: u8, to: u8, resource: u8 },
    Diplomacy { from: u8, to: u8, stance: i8 },
}

impl World {
    pub fn controls(&self, player: u8, id: Id) -> bool {
        self.object(id).is_some_and(|o| o.owner == player && o.kind.controllable || self.players[player as usize].controls_all)
    }

    fn controls_with_allies(&self, player: u8, id: Id) -> bool {
        self.controls(player, id) || self.object(id).is_some_and(|o| self.is_mutual_ally(player, o.owner) && o.kind.controllable)
    }

    fn complain(&mut self, player: u8, text: &'static str) {
        self.events.push(Event::Message(player, text));
    }

    fn route(&mut self, place: Vec2, hunt: &Hunt) -> Route {
        let mut classes = |text: &Option<String>| text.as_ref().filter(|t| !t.is_empty()).map(|t| Arc::new(Classes::read(t, &mut self.kinds.words)));
        Route { place, capture: hunt.capture, only: classes(&hunt.only), except: classes(&hunt.except), veto: hunt.veto.as_slice().into() }
    }

    pub fn good(&mut self, text: &str) -> Good {
        let (resource, detail) = text.split_once('.').unwrap_or((text, text));
        Good { resource: RESOURCES.iter().position(|r| *r == resource).unwrap_or(0) as u8, detail: self.kinds.words.number(detail) }
    }

    /// Give a unit a task, or something close to it if it cannot do that.
    pub(crate) fn give(&mut self, id: Id, task: Task, forced: bool, queued: bool, front: bool) {
        let Some(object) = self.object(id) else { return };
        let group = object.formation.is_some();
        let able = |world: &Self, check: &dyn Fn(&Self, Id) -> bool| if group { world.members(id).into_iter().any(|m| check(world, m)) } else { check(world, id) };
        let possible = match &task {
            Task::Attack { target, .. } => able(self, &|w, i| w.can_attack(i, *target, None)),
            Task::Gather { target, .. } => able(self, &|w, i| w.gather_rate(i, *target) > Fixed::ZERO),
            Task::Heal(target) => able(self, &|w, i| w.can_heal(i, *target)),
            Task::Repair { target, .. } => able(self, &|w, i| w.can_repair(i, *target)),
            Task::Return(target) => able(self, &|w, i| w.accepts(i, *target)),
            Task::Garrison(target) => able(self, &|w, i| w.can_garrison(i, *target)),
            Task::Occupy(target) => able(self, &|w, i| w.can_occupy(i, *target)),
            Task::Guard(target) => able(self, &|w, i| w.can_guard(i, *target)),
            _ => true,
        };
        if task.target() == Some(id) || matches!(task, Task::Garrison(_)) && object.turret.is_some() {
            return;
        }
        if !possible {
            let target = task.target().unwrap();
            if self.object(target).is_some() {
                // Healers do not walk right into the arms of an enemy.
                let healer = self.object(id).unwrap().kind.arms.healer.as_ref().filter(|_| matches!(task, Task::Attack { .. }));
                let range = healer.map_or(BESIDE, |h| h.range);
                self.order(id, Order { task: Task::WalkTo(target, range), forced: true }, queued, front);
            }
            return;
        }
        // The same order once more does not make anybody start from the beginning.
        let same = match (object.orders.list.front().map(|o| &o.task), &task) {
            (Some(Task::Attack { target: a, capture: c, .. }), Task::Attack { target: b, capture: d, .. }) => a == b && c == d,
            (Some(Task::Attack { target: a, .. } | Task::Gather { target: a, .. }), Task::Gather { target: b, .. }) => a == b,
            (Some(Task::Heal(a)), Task::Heal(b)) | (Some(Task::Guard(a)), Task::Guard(b)) => a == b,
            (Some(Task::Repair { target: a, go_on: c }), Task::Repair { target: b, go_on: d }) => a == b && c == d,
            _ => false,
        };
        if same {
            if forced {
                let list = &mut self.object_mut(id).unwrap().orders.list;
                let hunts = matches!(list.get(1).map(|o| &o.task), Some(Task::Gather { .. })) && matches!(task, Task::Gather { .. });
                list.truncate(if hunts { 2 } else { 1 });
                list[0].forced = true;
            }
            return;
        }
        let forced = forced && !matches!(task, Task::Guard(_) | Task::GatherNear { .. });
        self.order(id, Order { task, forced }, queued, front);
    }

    /// Places around a point where everybody has enough room, with short ways to them.
    fn spread(&self, ids: &[Id], center: Vec2) -> Vec<Vec2> {
        let step = |radius: Fixed| Fixed::int(9) / (PI * radius);
        let (mut angle, mut radius) = (Fixed::ZERO, Fixed::ONE);
        let mut turn = step(radius);
        let mut places: Vec<Vec2> = ids.iter().map(|_| {
            let place = center + Vec2::new(radius, Fixed::ZERO).rotated(angle);
            angle += turn;
            // The circle is full as soon as nobody fits between the last and the first.
            if angle + turn > PI * 2 {
                angle = Fixed::ZERO;
                radius += Fixed::fraction(7, 4);
                turn = step(radius);
            }
            place
        }).collect();
        let here: Vec<Vec2> = ids.iter().filter_map(|i| self.place_in_world(*i)).collect();
        if here.len() != ids.len() {
            return places;
        }
        let square = |a: Vec2, b: Vec2| {
            let (x, z) = (i64::from((a.x - b.x).floor() + 1), i64::from((a.z - b.z).floor() + 1));
            x * x + z * z
        };
        // Every exchange makes the ways shorter, so this comes to an end; the limit is for very large groups.
        for _ in 0..12 {
            let mut better = false;
            for i in 0..places.len() {
                for j in i + 1..places.len() {
                    if square(places[j], here[i]) + square(places[i], here[j]) < square(places[i], here[i]) + square(places[j], here[j]) {
                        places.swap(i, j);
                        better = true;
                    }
                }
            }
            if !better {
                break;
            }
        }
        places
    }

    pub(crate) fn command_units(&mut self, player: u8, ids: &[Id], duty: &Duty, queued: bool, front: bool, formation: Option<&str>) {
        if let Duty::CallToArms(place, hunt) = duty {
            let fits = |world: &Self, id: Id| ["Soldier", "Warship", "Siege", "Healer"].iter().any(|c| world.kinds.words.find(c).is_some_and(|c| world.object(id).is_some_and(|o| o.kind.is(c))));
            let ids: Vec<Id> = ids.iter().copied().filter(|i| fits(self, *i)).collect();
            let route = self.route(*place, hunt);
            for id in self.addressees(&ids, player, queued, formation, false) {
                let (fight, drop) = (Order { task: Task::WalkAndFight(route.clone()), forced: true }, Order { task: Task::Drop, forced: true });
                if front {
                    self.order(id, fight, false, true);
                    self.order(id, drop, false, true);
                } else {
                    self.order(id, drop, queued, false);
                    self.order(id, fight, true, false);
                }
            }
            return;
        }
        let units = self.addressees(ids, player, queued, formation, false);
        // Without a formation everybody gets a place of their own.
        let place = match duty {
            Duty::Walk(place) | Duty::AttackWalk(place, _) | Duty::Patrol(place, _) => Some(*place),
            _ => None,
        };
        let places = place.map(|p| if units.len() == ids.len() && units.len() > 1 { self.spread(&units, p) } else { vec![p; units.len()] }).unwrap_or_default();
        let task = match duty {
            Duty::Walk(place) => Task::Walk(*place),
            Duty::AttackWalk(place, hunt) => Task::WalkAndFight(self.route(*place, hunt)),
            Duty::Patrol(place, hunt) => Task::Patrol(self.route(*place, hunt)),
            Duty::Attack { target, capture } => Task::Attack { target: *target, capture: *capture, form: None, hunting: false, last: self.body(*target).map_or(Vec2::ZERO, |b| b.position) },
            Duty::Heal(target) => Task::Heal(*target),
            Duty::Repair { target, go_on } => Task::Repair { target: *target, go_on: *go_on },
            Duty::Gather(target) => {
                let Some(source) = self.object(*target) else { return };
                let Some(supply) = &source.kind.supply else { return };
                let kind = source.kind.name.trim_start_matches("resource|").into();
                let last = self.body(*target).map(|b| b.position).unwrap_or_default();
                Task::Gather { target: *target, good: supply.good, kind, start: Some(last), last, lost: false }
            }
            Duty::GatherNear { place, resource, kind } => Task::GatherNear { place: *place, good: self.good(resource), kind: kind.as_str().into() },
            Duty::Return(target) => Task::Return(*target),
            Duty::Garrison(target) => {
                if !self.controls_with_allies(player, *target) {
                    return;
                }
                Task::Garrison(*target)
            }
            Duty::Occupy(target) => Task::Occupy(*target),
            Duty::Guard(target) => {
                if !self.object(*target).is_some_and(|o| o.owner == player || self.is_mutual_ally(player, o.owner)) {
                    return;
                }
                Task::Guard(*target)
            }
            Duty::Treasure(target) => Task::Treasure(*target),
            Duty::TreasureNear(place) => Task::TreasureNear(*place),
            Duty::Trade { target, source, route } => {
                let route: Option<Arc<[Vec2]>> = (!route.is_empty()).then(|| route.as_slice().into());
                for id in units {
                    let members = self.members(id);
                    let all = if members.is_empty() { vec![id] } else { members };
                    for unit in all {
                        self.set_up_trade(unit, *target, *source, route.clone(), queued, front);
                        if self.object(unit).is_some_and(|o| o.trade.markets.len() == 2) {
                            self.slip_away(unit);
                        }
                    }
                }
                return;
            }
            Duty::CancelTrade(target) => {
                for id in ids {
                    self.cancel_trade(*id, *target);
                }
                return;
            }
            Duty::Stop => {
                for id in units {
                    if !queued {
                        self.remember_work(id);
                        self.halt(id);
                    }
                }
                return;
            }
            Duty::CallToArms(..) => return,
        };
        for (number, id) in units.into_iter().enumerate() {
            let mut task = task.clone();
            if let (Some(own), Task::Walk(place) | Task::WalkAndFight(Route { place, .. }) | Task::Patrol(Route { place, .. })) = (places.get(number), &mut task) {
                *place = *own;
            }
            self.give(id, task, true, queued, front);
        }
    }

    /// Send new units where the player wants to have them.
    pub(crate) fn follow_rally(&mut self, units: &[Id], points: &[Rally]) {
        let Some(player) = units.first().and_then(|u| self.object(*u)).map(|o| o.owner) else { return };
        let mut duties: Vec<Duty> = Vec::new();
        for (number, point) in points.iter().enumerate() {
            let target = point.target.filter(|t| self.place_in_world(*t).is_some());
            let place = point.place;
            let duty = match (&point.errand, target) {
                (Errand::Any, Some(target)) => {
                    let unit = units[0];
                    if self.gather_rate(unit, target) > Fixed::ZERO {
                        Duty::Gather(target)
                    } else if self.can_repair(unit, target) {
                        Duty::Repair { target, go_on: true }
                    } else if self.can_garrison(unit, target) {
                        Duty::Garrison(target)
                    } else if self.can_attack(unit, target, None) {
                        Duty::Attack { target, capture: true }
                    } else {
                        Duty::Walk(place)
                    }
                }
                (Errand::Gather, Some(target)) => Duty::Gather(target),
                (Errand::GatherNear { resource, kind }, _) => Duty::GatherNear { place, resource: resource.clone(), kind: kind.clone() },
                (Errand::Repair, Some(target)) => Duty::Repair { target, go_on: number + 1 == points.len() },
                (Errand::Garrison, Some(target)) => Duty::Garrison(target),
                (Errand::Occupy, Some(target)) => Duty::Occupy(target),
                (Errand::AttackWalk(hunt), _) => Duty::AttackWalk(place, hunt.clone()),
                (Errand::Patrol(hunt), _) => Duty::Patrol(place, hunt.clone()),
                (Errand::Attack { capture }, Some(target)) => Duty::Attack { target, capture: *capture },
                (Errand::Attack { capture }, None) => Duty::AttackWalk(place, Hunt { capture: *capture, ..Hunt::default() }),
                (Errand::Trade { source }, Some(target)) => Duty::Trade { target, source: *source, route: Vec::new() },
                (Errand::Treasure, Some(target)) => Duty::Treasure(target),
                (Errand::Treasure | Errand::TreasureNear, _) => Duty::TreasureNear(place),
                _ => Duty::Walk(place),
            };
            duties.push(duty);
        }
        // Points on the way to a market become the trade route.
        if duties.len() > 1 && matches!(duties.last(), Some(Duty::Trade { .. })) {
            let stops: Option<Vec<Vec2>> = duties[..duties.len() - 1].iter().map(|d| if let Duty::Walk(p) = d { Some(*p) } else { None }).collect();
            if let Some(stops) = stops && let Some(Duty::Trade { target, source, .. }) = duties.pop() {
                duties = vec![Duty::Trade { target, source, route: stops }];
            }
        }
        for duty in &duties {
            self.command_units(player, units, duty, true, false, None);
        }
    }

    // Building

    /// Put up a building site and send people there.
    fn construct(&mut self, player: u8, ids: &[Id], piece: &Piece, groups: [Id; 2], go_on: bool, queued: bool, front: bool, formation: Option<&str>) -> Option<Id> {
        match self.found_beside(&piece.kind, player, piece.place, piece.angle, groups) {
            Ok(site) => {
                self.note_order(player, Ordered::Construct(piece.kind.clone()));
                if !ids.is_empty() {
                    self.note_order(player, Ordered::Repair(site));
                    self.command_units(player, ids, &Duty::Repair { target: site, go_on }, queued, front, formation);
                }
                Some(site)
            }
            Err(problem) => {
                self.complain(player, problem);
                None
            }
        }
    }

    #[allow(clippy::too_many_arguments)]
    fn construct_wall(&mut self, player: u8, ids: &[Id], pieces: &[Piece], start: Option<Id>, end: Option<Id>, go_on: bool, queued: bool) {
        // Neighbouring pieces overlap a little. They belong to the same group as the tower between them.
        let mut tower = start;
        let mut before: Option<Id> = None;
        for (number, piece) in pieces.iter().enumerate() {
            let last = number + 1 == pieces.len();
            let groups = [tower.unwrap_or(0), if last { end.unwrap_or(0) } else { 0 }];
            let Some(site) = self.construct(player, ids, piece, groups, go_on, queued || number > 0, false, None) else { return };
            if piece.is_tower {
                self.object_mut(site).unwrap().groups = [site, 0];
                if let Some(previous) = before.and_then(|b| self.object_mut(b)) {
                    previous.groups[1] = site;
                }
                tower = Some(site);
            }
            before = Some(site);
        }
    }

    // All commands

    pub fn command(&mut self, player: u8, command: &Command) {
        if player == GAIA || self.players.get(player as usize).is_none_or(|p| p.state != State::Active) {
            return;
        }
        self.note_order(player, match command {
            Command::Units { duty: Duty::Gather(from), .. } => Ordered::Gather(*from),
            Command::Units { duty: Duty::Repair { target, .. }, .. } => Ordered::Repair(*target),
            Command::Rally { points, .. } => match points.last() {
                None => Ordered::NoRally,
                Some(Rally { target: Some(target), errand, .. }) => match errand {
                    Errand::Repair => Ordered::RallyToRepair(*target),
                    Errand::Any if self.object(*target).is_some_and(|o| o.foundation.is_some()) => Ordered::RallyToRepair(*target),
                    _ => Ordered::RallyToGather(*target),
                },
                Some(_) => Ordered::Other,
            },
            Command::Ready => Ordered::Ready,
            _ => Ordered::Other,
        });
        // Nobody is meant twice, whatever has been sent.
        let own = |world: &Self, ids: &[Id]| {
            let mut found: Vec<Id> = Vec::with_capacity(ids.len());
            let mut seen = BTreeSet::new();
            found.extend(ids.iter().copied().filter(|i| world.controls(player, *i) && seen.insert(*i)));
            found
        };
        match command {
            Command::Ready => {}
            Command::Units { ids, duty, queued, front, formation } => {
                let ids: Vec<Id> = own(self, ids).into_iter().filter(|i| self.object(*i).is_some_and(|o| o.kind.arms.behaviour.is_some())).collect();
                // Later orders do not change the formation of a group on its way.
                let formation = formation.as_deref().filter(|f| !queued || *f == crate::formation::NO_FORMATION);
                self.command_units(player, &ids, duty, *queued, *front, formation);
            }
            Command::Spread { places, hunt, queued, front } => {
                for (id, place) in places {
                    if !self.controls(player, *id) {
                        continue;
                    }
                    self.leave_formation(*id);
                    let task = match hunt {
                        Some(hunt) => Task::WalkAndFight(self.route(*place, hunt)),
                        None => Task::Walk(*place),
                    };
                    self.order(*id, Order { task, forced: true }, *queued, *front);
                }
            }
            Command::Formation { ids, name } => {
                let ids: Vec<Id> = own(self, ids).into_iter().filter(|i| self.can_move(*i)).collect();
                for id in self.addressees(&ids, player, false, Some(name), true) {
                    if self.object(id).is_some_and(|o| o.formation.is_some()) && let Some(body) = self.body(id).filter(|b| !b.away) {
                        let place = body.position;
                        self.order(id, Order { task: Task::Walk(place), forced: true }, false, true);
                    }
                }
            }
            Command::BackToWork(ids) => {
                for id in own(self, ids) {
                    if !self.back_to_work(id) {
                        self.complain(player, "Some unit(s) can't go back to work");
                    }
                }
            }
            Command::RemoveGuard(ids) => {
                for id in own(self, ids) {
                    self.stop_guarding(id);
                    if self.object(id).and_then(|o| o.orders.list.front()).is_some_and(|o| matches!(o.task, Task::Guard(_))) {
                        self.finish(id);
                    }
                    let list = &mut self.object_mut(id).unwrap().orders.list;
                    list.retain(|o| !matches!(o.task, Task::Guard(_)));
                }
            }
            Command::Stance { ids, stance } => own(self, ids).into_iter().for_each(|i| self.set_stance_of(i, *stance)),
            Command::Pack { ids, pack, queued, front } => own(self, ids).into_iter().for_each(|i| self.order_pack(i, *pack, *queued, *front)),
            Command::CancelPack(ids) => {
                for id in own(self, ids) {
                    if self.object(id).and_then(|o| o.orders.list.front()).is_some_and(|o| matches!(o.task, Task::Pack | Task::Unpack)) {
                        self.finish(id);
                    }
                }
            }
            Command::LeaveTurret(ids) => {
                let failed = own(self, ids).into_iter().filter(|i| !self.leave_turret(*i, false)).count();
                self.report_unload(player, failed);
            }
            Command::Train { ids, kind, count, front } if *count > 0 => {
                for id in own(self, ids) {
                    self.train(id, kind, *count, *front);
                }
            }
            Command::Train { .. } => {}
            Command::Research { id, name, front } => {
                if self.controls(player, *id) {
                    self.research(*id, name, *front);
                }
            }
            Command::StopProduction { id, number } => {
                if self.controls(player, *id) {
                    self.cancel(*id, *number);
                }
            }
            Command::AutoQueue { ids, on } => {
                for id in own(self, ids) {
                    self.object_mut(id).unwrap().production.repeats = *on;
                }
            }
            Command::Construct { ids, kind, place, angle, go_on, queued, front, formation } => {
                let builders: Vec<Id> = own(self, ids).into_iter().filter(|i| self.object(*i).is_some_and(|o| o.kind.builder.is_some())).collect();
                // Only somebody who can build this may order it.
                if builders.iter().any(|b| self.builds(*b).contains(kind)) {
                    let piece = Piece { kind: kind.clone(), place: *place, angle: *angle, is_tower: false };
                    self.construct(player, &builders, &piece, [0; 2], *go_on, *queued, *front, formation.as_deref());
                }
            }
            Command::Site { by, kind, place, angle } => {
                if self.controls(player, *by) && self.builds(*by).contains(kind) {
                    let piece = Piece { kind: kind.clone(), place: *place, angle: *angle, is_tower: false };
                    self.construct(player, &[], &piece, [0; 2], false, false, false, None);
                }
            }
            Command::Wall { ids, pieces, start, end, go_on, queued } => {
                let builders: Vec<Id> = own(self, ids).into_iter().filter(|i| self.object(*i).is_some_and(|o| o.kind.builder.is_some())).collect();
                if !builders.is_empty() {
                    let group = |world: &Self, id: &Option<Id>| id.and_then(|i| world.object(i)).filter(|o| o.owner == player).map(|o| o.id);
                    let (start, end) = (group(self, start), group(self, end));
                    self.construct_wall(player, &builders, pieces, start, end, *go_on, *queued);
                }
            }
            Command::Delete(ids) => {
                for id in own(self, ids) {
                    let Some(object) = self.object(id) else { continue };
                    let kind = &object.kind;
                    let lost = kind.capture.as_ref().is_some_and(|c| object.fight.points[player as usize] < c.points / 2);
                    let game = kind.supply.as_ref().is_some_and(|s| s.kill_first);
                    if !self.players[player as usize].controls_all && (kind.undeletable || lost || game) {
                        continue;
                    }
                    self.die(id, None);
                }
            }
            Command::FocusFire { ids, target, queued, front } => {
                for id in own(self, ids) {
                    if !self.arrow_targets(id).contains(target) {
                        continue;
                    }
                    let focus = &mut self.object_mut(id).unwrap().fight.volley.focus;
                    if focus.len() >= MOST_QUEUED {
                        continue;
                    }
                    match (queued, front) {
                        (true, _) => focus.push(*target),
                        (_, true) => focus.insert(0, *target),
                        _ => *focus = vec![*target],
                    }
                }
            }
            Command::Rally { ids, points, queued } => {
                for id in own(self, ids) {
                    let rally = &mut self.object_mut(id).unwrap().production.rally;
                    if !queued {
                        rally.clear();
                    }
                    rally.extend(points.iter().take(MOST_QUEUED.saturating_sub(rally.len())).cloned());
                }
            }
            Command::Unload { holder, ids } => {
                if !self.controls_with_allies(player, *holder) {
                    return;
                }
                let house = self.object(*holder).unwrap();
                let ids: Vec<Id> = ids.iter().copied().filter(|i| house.garrison.contains(i) && (house.owner == player || self.controls(player, *i))).collect();
                let failed = self.let_out(*holder, &ids);
                self.report_unload(player, failed);
            }
            Command::UnloadKind { holders, group, owner, all } => {
                for holder in holders {
                    if !self.controls_with_allies(player, *holder) || !self.controls(player, *holder) && *owner != player {
                        continue;
                    }
                    let mut ids: Vec<Id> = self.object(*holder).unwrap().garrison.iter().copied().filter(|g| self.object(*g).is_some_and(|o| o.owner == *owner && o.kind.group == *group)).collect();
                    if !all {
                        ids.truncate(1);
                    }
                    let failed = self.let_out(*holder, &ids);
                    self.report_unload(player, failed);
                }
            }
            Command::UnloadAll(holders) | Command::UnloadOwn(holders) => {
                let only_own = matches!(command, Command::UnloadOwn(_));
                for holder in holders {
                    if !self.controls(player, *holder) && !(only_own && self.controls_with_allies(player, *holder)) {
                        continue;
                    }
                    let ids: Vec<Id> = self.object(*holder).unwrap().garrison.iter().copied().filter(|g| !only_own || self.object(*g).is_some_and(|o| o.owner == player)).collect();
                    let failed = self.let_out(*holder, &ids);
                    self.report_unload(player, failed);
                }
            }
            Command::UnloadTurrets(ids) => {
                let units: Vec<Id> = own(self, ids).into_iter().flat_map(|i| self.object(i).unwrap().turrets.iter().flatten().copied().collect::<Vec<_>>()).collect();
                let failed = units.into_iter().filter(|u| !self.leave_turret(*u, false)).count();
                self.report_unload(player, failed);
            }
            Command::Alarm { ids, raise } => own(self, ids).into_iter().for_each(|i| if *raise { self.raise_alarm(i) } else { self.end_alarm(i) }),
            Command::LockGate { ids, lock } => own(self, ids).into_iter().for_each(|i| self.lock_gate(i, *lock)),
            Command::Upgrade { ids, kind } => {
                for id in own(self, ids) {
                    self.upgrade(id, kind);
                }
            }
            Command::CancelUpgrade(ids) => own(self, ids).into_iter().for_each(|i| self.stop_rebuilding(i)),
            Command::ShareDropsites { ids, shared } => {
                for id in own(self, ids) {
                    let object = self.object_mut(id).unwrap();
                    object.shares = *shared && object.kind.dropsite.as_ref().is_some_and(|d| d.sharable);
                }
            }
            Command::TradingGoods(goods) => {
                if goods.iter().map(|g| u32::from(*g)).sum::<u32>() == 100 {
                    self.players[player as usize].trading_goods = *goods;
                }
            }
            Command::Barter { sell, buy, amount } => self.exchange_resources(player, *sell, *buy, *amount),
            Command::Tribute { to, amounts } => self.tribute(player, *to, *amounts),
            Command::Diplomacy { to, stance } if (*to as usize) < self.players.len() && *to != GAIA => self.set_stance(player, *to, (*stance).clamp(-1, 1)),
            Command::Diplomacy { .. } => {}
            Command::Spy(target) => self.bribe(player, *target),
            Command::AskAttack(against) => self.wishes.push(Wish::Attack { from: player, against: *against }),
            Command::AskTribute { from, resource } => self.wishes.push(Wish::Tribute { from: player, to: *from, resource: *resource }),
            Command::AskDiplomacy { to, stance } => self.wishes.push(Wish::Diplomacy { from: player, to: *to, stance: *stance }),
            Command::Resign => self.defeat(player, "has resigned"),
            Command::Cheat(cheat) => {
                if self.rules.cheats {
                    self.cheat(player, cheat);
                }
            }
        }
    }

    fn report_unload(&mut self, player: u8, failed: usize) {
        if failed > 0 {
            self.complain(player, "Unable to unload unit(s).");
        }
    }

    // Cheats

    fn cheat(&mut self, player: u8, cheat: &Cheat) {
        let p = player as usize;
        match cheat {
            Cheat::Resource(resource, amount) => {
                if let Some(stock) = self.players[p].resources.get_mut(*resource as usize) {
                    stock.0 = (stock.0 + (i64::from(*amount) << 16)).max(0);
                }
            }
            Cheat::RevealMap => self.sight.eyes.iter_mut().for_each(|e| e.all = true),
            Cheat::Housing => self.players[p].housing += self.players[p].most_population + 500,
            Cheat::MostPopulation => {
                self.players[p].extra_population += 500;
                self.renew_player(player);
            }
            Cheat::Convert { ids, player: other } => {
                let owner = other.filter(|o| (*o as usize) < self.players.len()).unwrap_or(player);
                ids.iter().for_each(|i| self.set_owner(*i, owner));
            }
            Cheat::Kill(ids) => ids.iter().for_each(|i| self.die(*i, None)),
            Cheat::Defeat(other) => {
                if *other != GAIA && (*other as usize) < self.players.len() {
                    self.defeat(*other, "has been defeated (cheat)");
                }
            }
            Cheat::Create { building, kinds, count } => {
                let Some(building) = building.filter(|b| self.object(*b).is_some_and(|o| o.kind.trainer.is_some())) else {
                    self.complain(player, "You need to select a building that trains units.");
                    return;
                };
                let owner = self.object(building).unwrap().owner;
                let room = self.players[p].most_population - self.players[p].population;
                let rally = self.object(building).unwrap().production.rally.clone();
                let new: Vec<Id> = (0..(*count).min(room).max(0) as usize).filter_map(|i| self.spawn_beside(building, kinds.get(i % kinds.len().max(1))?, owner)).collect();
                self.follow_rally(&new, &rally);
            }
            Cheat::FastActions => {
                let cheats = &mut self.players[p].cheats;
                if !cheats.remove("fastactions") {
                    cheats.insert("fastactions".to_owned());
                }
                self.renew_player(player);
            }
            Cheat::NextPhase => {
                let researched = &self.players[p].researched;
                let Some(phase) = ["phase_town", "phase_city"].into_iter().find(|t| !researched.contains(*t)) else { return };
                let own = format!("{phase}_{}", self.players[p].civ);
                let name = if self.kinds.technologies.contains_key(&own) { own } else { format!("{phase}_generic") };
                self.learn(player, &Arc::from(name.as_str()));
            }
            Cheat::Research(name) => {
                if self.kinds.technologies.contains_key(name) {
                    self.learn(player, &Arc::from(name.as_str()));
                }
            }
            Cheat::ResearchNumber { building, number, upper } => {
                let name = match self.offers(*building).get(number.wrapping_sub(1)) {
                    Some(crate::research::Offer::One(name)) => name.clone(),
                    Some(crate::research::Offer::Either(a, b)) => if *upper { a.clone() } else { b.clone() },
                    _ => return,
                };
                self.learn(player, &Arc::from(name.as_str()));
            }
            Cheat::Everything(amount) => {
                for resource in 0..4 {
                    self.cheat(player, &Cheat::Resource(resource, *amount));
                }
                for cheat in [Cheat::Housing, Cheat::MostPopulation, Cheat::FastActions, Cheat::NextPhase, Cheat::NextPhase] {
                    self.cheat(player, &cheat);
                }
            }
            Cheat::Promote(ids) => {
                for id in ids {
                    if let Some(needed) = self.object(*id).and_then(|o| o.kind.arms.promotion.as_ref()).map(|p| p.experience) {
                        self.learn_from(*id, needed);
                    }
                }
            }
            Cheat::ControlAll(on) => self.players[p].controls_all = *on,
        }
    }
}
