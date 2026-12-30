//! What units do: walking, gathering, delivering and building, with the same decisions as in the original game.
use crate::arms::Form;
use crate::behaviour::Route;
use crate::fixed::{Fixed, Vec2};
use crate::kind::Good;
use crate::motion::{Aim, News, Request};
use crate::obstacles::Id;
use crate::world::{Object, Event, GAIA, World};
use std::collections::VecDeque;
use std::sync::Arc;

/// How far workers look around for more work.
pub(crate) const SEARCH_RANGE: Fixed = Fixed::int(64);
/// Close enough to a place where something is expected.
const RELAXED_RANGE: Fixed = Fixed::int(12);
/// Right beside something.
pub(crate) const BESIDE: Fixed = Fixed::int(2);
pub(crate) const SECOND: u64 = 1_000_000;

#[derive(Clone, Debug, PartialEq, serde::Serialize, serde::Deserialize)]
pub enum Task {
    Walk(Vec2),
    /// Walk until something is at most this far away.
    WalkTo(Id, Fixed),
    /// `start` is where the order was given; later sources are searched around it. `last` is where an animal was seen last,
    /// and `lost` whether somebody has already gone there to look for it.
    Gather { target: Id, good: Good, kind: Arc<str>, start: Option<Vec2>, last: Vec2, lost: bool },
    GatherNear { place: Vec2, good: Good, kind: Arc<str> },
    Return(Id),
    /// `go_on`: look for more work afterwards.
    Repair { target: Id, go_on: bool },
    /// `form` is chosen when the attack begins; `last` is where the target was seen last.
    Attack { target: Id, capture: bool, form: Option<Form>, hunting: bool, last: Vec2 },
    WalkAndFight(Route),
    Patrol(Route),
    Flee { target: Id, distance: Fixed },
    Guard(Id),
    Heal(Id),
    Garrison(Id),
    Occupy(Id),
    /// Come closer to somebody who wants to get on board.
    Pickup(Id),
    Pack,
    Unpack,
    /// Go back and forth between two markets; the places are passed on the way.
    Trade { target: Id, route: Option<Arc<[Vec2]>> },
    Treasure(Id),
    TreasureNear(Vec2),
    /// Bring everything one carries to the closest storehouse.
    Drop,
    /// Keep a place in a formation.
    Form { leader: Id, offset: Vec2 },
    /// Leave the formation.
    Leave,
}

impl Task {
    /// What the task is about.
    pub fn target(&self) -> Option<Id> {
        match *self {
            Self::WalkTo(id, _) | Self::Gather { target: id, .. } | Self::Return(id) | Self::Repair { target: id, .. } | Self::Attack { target: id, .. } | Self::Flee { target: id, .. } | Self::Guard(id) | Self::Heal(id) | Self::Garrison(id) | Self::Occupy(id) | Self::Pickup(id) | Self::Trade { target: id, .. } | Self::Treasure(id) => Some(id),
            _ => None,
        }
    }

    /// Something one goes back to after an interruption.
    pub fn is_work(&self) -> bool {
        matches!(self, Self::Gather { .. } | Self::GatherNear { .. } | Self::Return(_) | Self::Repair { .. } | Self::Trade { .. })
    }
}

#[derive(Clone, Debug, PartialEq, serde::Serialize, serde::Deserialize)]
pub struct Order {
    pub task: Task,
    /// Given by the player and not by the unit itself.
    pub forced: bool,
}

#[derive(Clone, Copy, Debug, Default, PartialEq, serde::Serialize, serde::Deserialize)]
pub enum Stage {
    #[default]
    New,
    Going,
    /// At work: time of the next stroke and time between two strokes.
    Working { next: u64, interval: u64 },
    /// On the way to this dropsite, afterwards back to the source.
    Delivering(Id),
    /// On the way to a target that is checked from time to time.
    Tracking { check: u64, chasing: bool },
    /// Fighting or healing: time of the next stroke and of the next look at the distance.
    Striking { next: u64, check: u64 },
    Waiting(u64),
    /// For leaders: everybody works for themselves; time of the next look whether they have finished.
    Dispersed(u64),
    /// For leaders: everybody gets past an obstacle by themselves until this time.
    Scattered(u64),
}

#[derive(Clone, Debug, Default, serde::Serialize, serde::Deserialize)]
pub struct Orders {
    pub list: VecDeque<Order>,
    pub stage: Stage,
    /// Where the current patrol began.
    pub patrol_start: Option<Vec2>,
}

/// Whether the unit has to decide again at once.
#[derive(PartialEq)]
pub(crate) enum Next {
    Again,
    Wait,
}

impl World {
    /// Give a unit an order: in place of all others, behind them or in front of them.
    pub fn order(&mut self, id: Id, order: Order, queued: bool, front: bool) {
        if self.body(id).is_none_or(|b| b.mover.is_none()) {
            return;
        }
        let Some(object) = self.object(id) else { return };
        if object.inside.is_some() || object.orders.list.len() >= crate::commands::MOST_QUEUED && (queued || front) {
            return;
        }
        let packing = matches!(object.orders.list.front().map(|o| &o.task), Some(Task::Pack | Task::Unpack)) && matches!(object.orders.stage, Stage::Waiting(_));
        if packing && !matches!(order.task, Task::Pack | Task::Unpack) && (front || !queued) {
            // Finish packing first, except when unpacking is no longer wanted.
            let stops = object.orders.list[0].task == Task::Unpack && matches!(order.task, Task::Walk(_) | Task::WalkTo(..) | Task::WalkAndFight(_) | Task::Patrol(_) | Task::Garrison(_));
            let list = &mut self.object_mut(id).unwrap().orders.list;
            if !front {
                list.truncate(1);
            }
            if !stops {
                list.insert(1, order);
                return;
            }
        }
        if front {
            self.leave_work(id);
        } else if !queued {
            if order.task.is_work() {
                self.object_mut(id).unwrap().former_work.clear();
            } else if order.forced {
                self.remember_work(id);
            }
            if order.forced {
                for member in self.members(id) {
                    if order.task.is_work() {
                        self.object_mut(member).unwrap().former_work.clear();
                    } else {
                        self.remember_work(member);
                    }
                }
            }
            self.leave_work(id);
            let orders = &mut self.object_mut(id).unwrap().orders;
            // Whoever is about to leave a formation still does so.
            let leaves = orders.list.iter().position(|o| o.task == Task::Leave).unwrap_or(orders.list.len());
            orders.list.drain(..leaves);
            orders.patrol_start = None;
            if !orders.list.is_empty() {
                orders.list.push_front(order);
                self.body_mut(id).unwrap().idle = false;
                return;
            }
        }
        let object = self.object_mut(id).unwrap();
        if front {
            object.orders.list.push_front(order);
        } else {
            object.orders.list.push_back(order);
        }
        self.body_mut(id).unwrap().idle = false;
    }

    pub fn halt(&mut self, id: Id) {
        for member in self.members(id) {
            self.halt(member);
        }
        self.leave_work(id);
        let (time, place) = (self.time, self.place_in_world(id));
        if let Some(object) = self.object_mut(id) {
            object.orders = Orders::default();
            object.fight.idle_since = time;
            object.fight.held = place;
            self.body_mut(id).unwrap().idle = true;
            self.has_finished(id);
        }
    }

    /// Let go of everything the current order holds on to.
    pub(crate) fn leave_work(&mut self, id: Id) {
        let Some(object) = self.object_mut(id) else { return };
        object.orders.stage = Stage::New;
        let target = match object.orders.list.front().map(|o| &o.task) {
            Some(Task::Gather { target, .. } | Task::Repair { target, .. }) => Some(*target),
            _ => None,
        };
        if let Some(target) = target.and_then(|t| self.object_mut(t)) {
            target.builders.retain(|(b, _)| *b != id);
            if let Some(stock) = &mut target.stock {
                stock.gatherers.retain(|g| *g != id);
                stock.active.retain(|g| *g != id);
            }
        }
        if let Some(body) = self.body_mut(id) {
            body.stop();
            if let Some(mover) = &mut body.mover {
                mover.multiplier = Fixed::ONE;
                mover.in_formation = false;
            }
        }
    }

    /// End the current order; false if there is nothing left to do.
    pub(crate) fn finish(&mut self, id: Id) -> bool {
        self.leave_work(id);
        let time = self.time;
        let Some(object) = self.object_mut(id) else { return false };
        object.orders.list.pop_front();
        let busy = !object.orders.list.is_empty();
        if !busy {
            object.fight.idle_since = time;
            object.orders.patrol_start = None;
        }
        self.body_mut(id).unwrap().idle = !busy;
        if !busy {
            self.has_finished(id);
        }
        busy
    }

    pub(crate) fn go(&mut self, id: Id, aim: Aim, max: Fixed) {
        self.body_mut(id).unwrap().go(Request { aim, min: Fixed::ZERO, max: Some(max) });
    }

    pub(crate) fn within(&self, id: Id, target: Id, range: Fixed) -> bool {
        self.apart(id, target).is_some_and(|d| d <= range + Fixed(6))
    }

    /// Whether somebody could walk that close to something, however long the way is.
    pub(crate) fn can_reach(&self, id: Id, target: Id, range: Fixed) -> bool {
        let (Some(body), Some(other)) = (self.body(id), self.body(target)) else { return false };
        let Some(mover) = &body.mover else { return false };
        let regions = &self.ground.layer(mover.usage).regions;
        let Some(region) = regions.nearest(body.position, None).and_then(|(x, z)| regions.of(x, z)) else { return false };
        let middle = |(x, z): (i32, i32)| Vec2::new(Fixed::fraction(2 * x + 1, 2), Fixed::fraction(2 * z + 1, 2));
        regions.nearest(other.position, Some(region)).is_some_and(|c| crate::motion::distance(body.outline, middle(c), other.outline, other.position) <= range)
    }

    pub(crate) fn face(&mut self, id: Id, target: Id) {
        if let Some(place) = self.body(target).map(|b| b.position) {
            self.body_mut(id).unwrap().face(place);
        }
    }

    pub(crate) fn stage(&mut self, id: Id, stage: Stage) {
        self.object_mut(id).unwrap().orders.stage = stage;
    }

    /// Decide what to do this turn.
    pub(crate) fn think(&mut self, id: Id, mut wish: Option<Task>) {
        if self.object(id).is_some_and(|o| o.formation.is_some()) {
            self.lead(id);
            return;
        }
        if self.object(id).is_some_and(|o| o.orders.list.is_empty()) {
            self.idle(id, wish.take());
        }
        // More decisions than this in one turn would mean going round in circles.
        for _ in 0..8 {
            let Some(object) = self.object(id) else { return };
            let Some(order) = object.orders.list.front().cloned() else { return };
            let stage = object.orders.stage;
            let news = self.bodies[id as usize].as_mut().and_then(|b| b.mover.as_mut()).and_then(|m| m.news.take());
            let next = match order.task {
                Task::Walk(to) => self.walk(id, Aim::Place(to), Fixed::ZERO, stage, news),
                Task::WalkTo(target, range) => self.walk(id, Aim::Object(target), range, stage, news),
                Task::Gather { target, good, ref kind, start, .. } => self.gather(id, &order, target, good, kind, start, stage, news),
                Task::GatherNear { place, good, kind } => self.gather_near(id, place, good, &kind, stage, news),
                Task::Return(target) => self.bring_back(id, target, stage, news),
                Task::Repair { target, go_on } => self.repair(id, target, go_on, order.forced, stage, news),
                Task::Attack { .. } => self.attack(id, &order, stage, news),
                Task::WalkAndFight(_) | Task::Patrol(_) => self.march(id, &order, stage, news),
                Task::Flee { target, distance } => self.flee(id, target, distance, stage, news),
                Task::Guard(target) => self.guard(id, target, stage, news, wish.take()),
                Task::Heal(target) => self.heal(id, target, order.forced, stage, news),
                Task::Garrison(target) => self.enter(id, target, false, stage, news),
                Task::Occupy(target) => self.enter(id, target, true, stage, news),
                Task::Pickup(target) => self.pick_up(id, target, stage, news),
                Task::Pack => self.pack(id, true, stage),
                Task::Unpack => self.pack(id, false, stage),
                Task::Trade { target, route } => self.trade(id, target, route, stage, news),
                Task::Treasure(target) => self.collect(id, target, stage, news),
                Task::TreasureNear(place) => self.collect_near(id, place, stage, news),
                Task::Form { leader, offset } => self.keep_place(id, leader, offset, stage, news),
                Task::Leave => {
                    self.finish(id);
                    self.slip_away(id);
                    Next::Again
                }
                Task::Drop => {
                    self.finish(id);
                    if let Some(site) = self.object(id).and_then(|o| o.carrying).and_then(|(good, _)| self.nearest_dropsite(id, good.resource)) {
                        self.order(id, Order { task: Task::Return(site), forced: true }, false, true);
                    }
                    Next::Again
                }
            };
            if next == Next::Wait {
                return;
            }
        }
    }

    fn walk(&mut self, id: Id, aim: Aim, max: Fixed, stage: Stage, news: Option<News>) -> Next {
        match (stage, news) {
            (Stage::New, _) => {
                let hidden = matches!(aim, Aim::Object(target) if self.is_hidden(self.object(id).unwrap().owner, target));
                if hidden || !self.can_move(id) {
                    self.finish(id);
                    return Next::Again;
                }
                if self.object(id).unwrap().kind.arms.pack.as_ref().is_some_and(|p| !p.is_packed) {
                    self.order(id, Order { task: Task::Pack, forced: true }, false, true);
                    return Next::Again;
                }
                if let Aim::Place(place) = aim {
                    self.hold(id, place);
                }
                self.go(id, aim, max);
                self.stage(id, Stage::Going);
                Next::Wait
            }
            (_, Some(News::Arrived | News::Failed)) => {
                self.finish(id);
                Next::Again
            }
            _ => Next::Wait,
        }
    }

    // Gathering

    /// Units of the resource per second, zero if the unit cannot gather it.
    pub fn gather_rate(&self, id: Id, target: Id) -> Fixed {
        let (Some(object), Some(source)) = (self.object(id), self.object(target)) else { return Fixed::ZERO };
        let (Some(gatherer), Some(supply), Some(stock)) = (&object.kind.gatherer, &source.kind.supply, &source.stock) else { return Fixed::ZERO };
        if stock.amount == Some(Fixed::ZERO) || source.foundation.is_some() || source.owner != GAIA && source.owner != object.owner {
            return Fixed::ZERO;
        }
        let rate = gatherer.rates.iter().find(|(good, _)| *good == supply.good).map_or(Fixed::ZERO, |r| r.1);
        // Every further person on a field is a bit less useful than the one before.
        match supply.diminishing_returns {
            Some(share) if stock.gatherers.len() > 1 => {
                let people = stock.gatherers.len() as i32;
                let useful = (0..people).fold((Fixed::ZERO, Fixed::ONE), |(sum, part), _| (sum + part, part * share)).0;
                rate * useful / people
            }
            _ => rate,
        }
    }

    fn has_room(&self, target: Id, gatherer: Id) -> bool {
        self.object(target).is_some_and(|o| o.stock.as_ref().zip(o.kind.supply.as_ref()).is_some_and(|(stock, supply)| stock.gatherers.contains(&gatherer) || stock.gatherers.len() < supply.max_gatherers))
    }

    fn capacity(&self, id: Id, resource: u8) -> Fixed {
        self.object(id).and_then(|o| o.kind.gatherer.as_ref()).map_or(Fixed::ZERO, |g| g.capacities[resource as usize])
    }

    fn carried(&self, id: Id, resource: u8) -> Fixed {
        self.object(id).and_then(|o| o.carrying).filter(|c| c.0.resource == resource).map_or(Fixed::ZERO, |c| c.1)
    }

    fn gather_range(&self, id: Id) -> Fixed {
        self.object(id).and_then(|o| o.kind.gatherer.as_ref()).map_or(Fixed::ZERO, |g| g.range)
    }

    /// The order to gather from a source, if the unit can do that.
    pub fn gather_order(&self, id: Id, target: Id, forced: bool) -> Option<Order> {
        if self.gather_rate(id, target) == Fixed::ZERO {
            return None;
        }
        let source = self.object(target)?;
        let last = self.body(target)?.position;
        Some(Order { task: Task::Gather { target, good: source.kind.supply.as_ref()?.good, kind: source.kind.name.as_str().into(), start: forced.then_some(last), last, lost: false }, forced })
    }

    /// Kill an animal first. If it is out of sight look once where it was last, then other animals there have to do.
    pub(crate) fn hunt(&mut self, id: Id, order: &Order) {
        let &Task::Gather { target, good, ref kind, last, lost, .. } = &order.task else { return };
        if !self.is_hidden(self.object(id).unwrap().owner, target) {
            let last = self.body(target).unwrap().position;
            self.order(id, Order { task: Task::Attack { target, capture: false, form: None, hunting: true, last }, forced: order.forced }, false, true);
        } else if !lost {
            if let Some(Task::Gather { lost, .. }) = self.object_mut(id).unwrap().orders.list.front_mut().map(|o| &mut o.task) {
                *lost = true;
            }
            self.order(id, Order { task: Task::Walk(last), forced: false }, false, true);
        } else if !self.finish(id) {
            self.order(id, Order { task: Task::GatherNear { place: last, good, kind: kind.clone() }, forced: false }, false, true);
        }
    }

    #[allow(clippy::too_many_arguments)]
    fn gather(&mut self, id: Id, order: &Order, target: Id, good: Good, kind: &Arc<str>, start: Option<Vec2>, stage: Stage, news: Option<News>) -> Next {
        let (range, forced) = (self.gather_range(id), order.forced);
        let full = self.carried(id, good.resource) >= self.capacity(id, good.resource);
        match stage {
            Stage::New if self.gather_rate(id, target) == Fixed::ZERO => self.find_source(id, target, good, kind, start, forced),
            Stage::New if self.must_kill(target) => {
                if self.best_form(id, target, false).is_none() {
                    self.finish(id);
                } else {
                    self.hunt(id, order);
                }
                Next::Again
            }
            Stage::New if full => self.deliver(id, good.resource),
            Stage::New => {
                if !self.has_room(target, id) {
                    return self.find_source(id, target, good, kind, start, forced);
                }
                let stock = self.object_mut(target).unwrap().stock.as_mut().unwrap();
                if !stock.gatherers.contains(&id) {
                    stock.gatherers.push(id);
                }
                if self.within(id, target, range) {
                    return self.start_gathering(id, target);
                }
                self.go(id, Aim::Object(target), range);
                self.stage(id, Stage::Going);
                Next::Wait
            }
            Stage::Going => match news {
                Some(News::Failed) => self.find_source(id, target, good, kind, start, forced),
                Some(News::Arrived) => self.start_gathering(id, target),
                _ if self.gather_rate(id, target) == Fixed::ZERO => self.find_source(id, target, good, kind, start, forced),
                _ => Next::Wait,
            },
            Stage::Working { mut next, interval } => {
                while next <= self.time {
                    let left = self.object(target).and_then(|o| o.stock.as_ref()).map(|s| s.amount);
                    let Some(left) = left else { return self.find_source(id, target, good, kind, start, forced) };
                    if !self.within(id, target, range) {
                        self.leave_work(id);
                        return Next::Again;
                    }
                    self.face(id, target);
                    let carried = self.carried(id, good.resource);
                    let room = self.capacity(id, good.resource) - carried;
                    let taken = Fixed::ONE.min(room).min(left.unwrap_or(Fixed::ONE));
                    let object = self.object_mut(id).unwrap();
                    object.carrying = Some((good, carried + taken));
                    let owner = object.owner;
                    self.note_gathered(owner, good, taken);
                    let exhausted = left == Some(taken);
                    if left.is_some() {
                        self.object_mut(target).unwrap().stock.as_mut().unwrap().amount = left.map(|l| l - taken);
                    }
                    if exhausted {
                        self.remove(target);
                    }
                    if taken == room {
                        return self.deliver(id, good.resource);
                    }
                    if exhausted {
                        return self.find_source(id, target, good, kind, start, forced);
                    }
                    next += interval;
                }
                self.stage(id, Stage::Working { next, interval });
                Next::Wait
            }
            Stage::Delivering(dropsite) => {
                let arrived = self.within(id, dropsite, range);
                if !arrived && self.object(dropsite).is_some() && news != Some(News::Failed) {
                    return Next::Wait;
                }
                if arrived && self.accepts(id, dropsite) {
                    self.hand_over(id, dropsite);
                    self.leave_work(id);
                    return Next::Again;
                }
                self.deliver(id, good.resource)
            }
            _ => Next::Wait,
        }
    }

    /// Animals have to be killed before anything can be gathered.
    pub fn must_kill(&self, target: Id) -> bool {
        self.object(target).is_some_and(|o| o.kind.health.is_some() && o.health > Fixed::ZERO && o.kind.supply.as_ref().is_some_and(|s| s.kill_first))
    }

    fn start_gathering(&mut self, id: Id, target: Id) -> Next {
        let rate = self.gather_rate(id, target);
        if rate == Fixed::ZERO {
            self.stage(id, Stage::New);
            return Next::Again;
        }
        let good = self.object(target).unwrap().kind.supply.as_ref().unwrap().good;
        let stock = self.object_mut(target).unwrap().stock.as_mut().unwrap();
        if !stock.active.contains(&id) {
            stock.active.push(id);
        }
        // Only one resource can be carried at a time.
        let object = self.object_mut(id).unwrap();
        if object.carrying.is_some_and(|c| c.0.resource != good.resource) {
            object.carrying = None;
        }
        // From now on this is work and may be interrupted by an attack.
        if let Some(order) = object.orders.list.front_mut() {
            order.forced = false;
        }
        self.body_mut(id).unwrap().stop();
        self.face(id, target);
        // The rate decides how often something is picked up, not how much.
        let interval = SECOND * 65536 / rate.0 as u64;
        self.stage(id, Stage::Working { next: self.time + interval, interval });
        Next::Wait
    }

    /// The source is used up or cannot be reached: find another one of the same type.
    fn find_source(&mut self, id: Id, old: Id, good: Good, kind: &Arc<str>, start: Option<Vec2>, forced: bool) -> Next {
        // With other plans ahead, first bring back what is carried.
        let following = self.object(id).and_then(|o| o.orders.list.get(1)).map(|o| o.task.clone());
        let same = matches!(&following, Some(Task::Return(_))) || matches!(&following, Some(Task::Gather { good: g, .. }) if g.resource == good.resource);
        if following.is_some() && !same && self.carried(id, good.resource) > Fixed::ZERO && let Some(dropsite) = self.nearest_dropsite(id, good.resource) {
            self.object_mut(id).unwrap().orders.list.insert(1, Order { task: Task::Return(dropsite), forced: false });
        }
        if self.finish(id) {
            return Next::Again;
        }
        let here = self.body(id).unwrap().position;
        let is_meat = self.kinds.words.text(good.detail) == "meat";
        let search = |world: &World, place: Vec2| {
            world.near(place, SEARCH_RANGE, |o| o.id != old && o.kind.supply.as_ref().is_some_and(|s| s.good == good) && (!is_meat || o.kind.name == **kind)).into_iter().find(|&t| world.gather_rate(id, t) > Fixed::ZERO && world.has_room(t, id))
        };
        let mut found = if forced { None } else { search(self, here) };
        if found.is_none() && let Some(start) = start {
            found = search(self, start);
        }
        let start = start.unwrap_or(here);
        if let Some(target) = found {
            let kind = self.object(target).unwrap().kind.name.as_str().into();
            let last = self.body(target).unwrap().position;
            self.order(id, Order { task: Task::Gather { target, good, kind, start: Some(start), last, lost: false }, forced: false }, false, false);
            return Next::Again;
        }
        if (here - start).length() > RELAXED_RANGE {
            self.order(id, Order { task: Task::GatherNear { place: start, good, kind: kind.clone() }, forced: false }, false, false);
            return Next::Again;
        }
        // Nothing left: bring back the rest, the dropsite is also a good place to wait.
        if let Some(dropsite) = self.nearest_dropsite(id, good.resource) {
            self.order(id, Order { task: Task::Return(dropsite), forced: false }, false, true);
            return Next::Again;
        }
        Next::Wait
    }

    fn gather_near(&mut self, id: Id, place: Vec2, good: Good, kind: &Arc<str>, stage: Stage, news: Option<News>) -> Next {
        if stage == Stage::New {
            self.go(id, Aim::Place(place), Fixed::ZERO);
            self.stage(id, Stage::Going);
            return Next::Wait;
        }
        let close = (self.body(id).unwrap().position - place).length() <= RELAXED_RANGE;
        match news {
            Some(News::Arrived | News::Failed) => self.find_source(id, 0, good, kind, Some(place), false),
            Some(_) if close => self.find_source(id, 0, good, kind, Some(place), false),
            _ => Next::Wait,
        }
    }

    // Delivering

    /// Whether the unit may leave what it carries at a dropsite.
    pub fn accepts(&self, id: Id, dropsite: Id) -> bool {
        let (Some(object), Some(site)) = (self.object(id), self.object(dropsite)) else { return false };
        let Some((good, _)) = object.carrying else { return false };
        site.foundation.is_none() && self.may_deliver(object, site) && site.kind.dropsite.as_ref().is_some_and(|d| d.accepts[good.resource as usize])
    }

    /// Allies can agree to use each other's storehouses.
    fn may_deliver(&self, object: &Object, site: &Object) -> bool {
        site.owner == object.owner || site.shares && self.players[object.owner as usize].researched.contains("unlock_shared_dropsites") && self.is_mutual_ally(object.owner, site.owner)
    }

    pub fn nearest_dropsite(&self, id: Id, resource: u8) -> Option<Id> {
        let (object, here) = (self.object(id)?, self.body(id)?.position);
        let mut best: Option<(Fixed, Id)> = None;
        for site in self.objects.iter().flatten() {
            if self.may_deliver(object, site) && site.foundation.is_none() && site.id != id && site.kind.dropsite.as_ref().is_some_and(|d| d.accepts[resource as usize]) {
                let body = self.body(site.id)?;
                let away = crate::motion::distance(body.outline, body.position, crate::motion::Outline::Round(Fixed::ZERO), here);
                if best.is_none_or(|(d, _)| away < d) {
                    best = Some((away, site.id));
                }
            }
        }
        best.map(|(_, id)| id)
    }

    fn deliver(&mut self, id: Id, resource: u8) -> Next {
        let source = match self.object(id).and_then(|o| o.orders.list.front()).map(|o| &o.task) {
            Some(Task::Gather { target, .. }) => *target,
            _ => 0,
        };
        self.leave_work(id);
        let Some(dropsite) = self.nearest_dropsite(id, resource) else {
            if !self.finish(id) && self.object(source).is_some() {
                self.order(id, Order { task: Task::WalkTo(source, BESIDE), forced: false }, false, false);
                return Next::Again;
            }
            return Next::Wait;
        };
        self.stage(id, Stage::Delivering(dropsite));
        let range = self.gather_range(id);
        if self.within(id, dropsite, range) {
            return Next::Again;
        }
        self.go(id, Aim::Object(dropsite), range);
        Next::Wait
    }

    pub(crate) fn hand_over(&mut self, id: Id, _dropsite: Id) {
        let object = self.object_mut(id).unwrap();
        let owner = object.owner as usize;
        if let Some((good, amount)) = object.carrying.take() {
            self.players[owner].resources[good.resource as usize] += amount;
            self.events.push(Event::Delivered(id, good, amount));
        }
    }

    fn bring_back(&mut self, id: Id, target: Id, stage: Stage, news: Option<News>) -> Next {
        let range = self.gather_range(id);
        if stage == Stage::New && !self.within(id, target, range) && self.object(target).is_some() {
            self.go(id, Aim::Object(target), range);
            self.stage(id, Stage::Going);
            return Next::Wait;
        }
        if stage == Stage::Going && !matches!(news, Some(News::Arrived | News::Failed)) {
            return Next::Wait;
        }
        if self.accepts(id, target) && self.within(id, target, range) {
            self.hand_over(id, target);
            self.finish(id);
            return Next::Again;
        }
        let other = self.object(id).and_then(|o| o.carrying).and_then(|c| self.nearest_dropsite(id, c.0.resource)).filter(|d| *d != target || self.object(target).is_none());
        self.finish(id);
        if let Some(other) = other {
            self.order(id, Order { task: Task::Return(other), forced: false }, false, true);
        }
        Next::Again
    }

    // Building

    fn builder_range(&self, id: Id) -> Fixed {
        Fixed::int(2) + self.body(id).map_or(Fixed::ZERO, |b| if let crate::motion::Outline::Round(r) = b.outline { r } else { Fixed::ZERO })
    }

    pub fn can_repair(&self, id: Id, target: Id) -> bool {
        let (Some(object), Some(site)) = (self.object(id), self.object(target)) else { return false };
        object.kind.builder.is_some() && (site.foundation.is_some() || site.kind.repair_ratio.is_some()) && self.is_ally(object.owner, site.owner)
    }

    fn repair(&mut self, id: Id, target: Id, go_on: bool, forced: bool, stage: Stage, news: Option<News>) -> Next {
        let range = self.builder_range(id);
        if !self.can_repair(id, target) {
            self.finish(id);
            return Next::Again;
        }
        let arrived = self.within(id, target, range);
        match stage {
            Stage::New | Stage::Going | Stage::Delivering(_) if arrived => {
                let Some(site) = self.object(target) else { return Next::Wait };
                if site.foundation.is_none() && site.kind.health.as_ref().is_none_or(|h| site.health >= h.max) {
                    return self.after_building(id, target, go_on, true);
                }
                let rate = self.object(id).and_then(|o| o.kind.builder.as_ref()).map_or(Fixed::ZERO, |b| b.0);
                let builders = &mut self.object_mut(target).unwrap().builders;
                if !builders.iter().any(|(b, _)| *b == id) {
                    builders.push((id, rate));
                }
                // From now on this is work and may be interrupted by an attack.
                self.object_mut(id).unwrap().orders.list[0].forced = false;
                self.body_mut(id).unwrap().stop();
                self.face(id, target);
                self.stage(id, Stage::Working { next: self.time + SECOND, interval: SECOND });
                Next::Wait
            }
            Stage::New => {
                self.go(id, Aim::Object(target), range);
                self.stage(id, Stage::Going);
                Next::Wait
            }
            Stage::Going | Stage::Delivering(_) => {
                if news == Some(News::Failed) {
                    self.finish(id);
                    return Next::Again;
                }
                Next::Wait
            }
            Stage::Working { mut next, interval } => {
                if !arrived {
                    self.leave_work(id);
                    return Next::Again;
                }
                while next <= self.time {
                    self.face(id, target);
                    if self.build(id, target) {
                        return self.after_building(id, target, go_on, forced);
                    }
                    next += interval;
                }
                self.stage(id, Stage::Working { next, interval });
                Next::Wait
            }
            _ => Next::Wait,
        }
    }

    /// Tell everybody who worked on a building that it is finished.
    pub(crate) fn dismiss_builders(&mut self, target: Id, except: Id) {
        let others: Vec<Id> = self.object(target).map(|o| o.builders.iter().map(|b| b.0).filter(|b| *b != except).collect()).unwrap_or_default();
        for id in others {
            let task = self.object(id).and_then(|o| o.orders.list.front()).map(|o| o.task.clone());
            if let Some(Task::Repair { target: t, go_on }) = task && t == target {
                self.after_building(id, target, go_on, true);
            }
        }
    }

    /// A building is finished: use it or find the next work nearby.
    fn after_building(&mut self, id: Id, building: Id, go_on: bool, _forced: bool) -> Next {
        let delivers = self.accepts(id, building);
        if delivers && self.within(id, building, self.builder_range(id)) {
            self.hand_over(id, building);
        }
        if self.finish(id) || !go_on {
            return Next::Again;
        }
        if let Some(order) = self.gather_order(id, building, false).filter(|_| self.has_room(building, id)) {
            self.order(id, order, false, false);
            return Next::Again;
        }
        let place = self.body(building).unwrap().position;
        let accepts = self.object(building).and_then(|o| o.kind.dropsite.as_ref()).map(|d| d.accepts);
        if let Some(accepts) = accepts {
            let source = self.near(place, SEARCH_RANGE, |o| o.kind.supply.as_ref().is_some_and(|s| accepts[s.good.resource as usize] && !s.kill_first)).into_iter().find(|&t| self.gather_rate(id, t) > Fixed::ZERO && self.has_room(t, id));
            if let Some(order) = source.and_then(|s| self.gather_order(id, s, true)) {
                self.order(id, order, false, false);
                return Next::Again;
            }
        }
        let owner = self.object(id).unwrap().owner;
        if let Some(&site) = self.near(place, SEARCH_RANGE, |o| o.owner == owner && o.foundation.is_some()).first() {
            self.order(id, Order { task: Task::Repair { target: site, go_on }, forced: false }, true, false);
        }
        Next::Again
    }
}
