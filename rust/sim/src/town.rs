//! Towns: placing and constructing buildings, training units.
use crate::TURN_MS;
use crate::commands::Errand;
use crate::fixed::{Long, Fixed, Vec2, power};
use crate::ground::{Rect, Use};
use crate::kind::{Amounts, Kind, Shape, Solid};
use crate::obstacles::Id;
use crate::statistics::Deed;
use crate::work::{Order, Task};
use crate::world::{Event, World};
use std::collections::VecDeque;
use std::sync::Arc;

/// Ten people do not work ten times as fast as one: speed is the number of people to the power of this.
const TEAMWORK: Fixed = Fixed::fraction(7, 10);
const LONGEST_QUEUE: usize = 16;

/// A building site.
#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Foundation {
    /// Work has begun; from then on nobody can walk through it.
    pub begun: bool,
    /// Largest share that was finished so far; the rest is paid back if the site is given up.
    pub progress: Fixed,
    /// What was paid for it. A technology may have changed the price since then.
    pub price: Amounts,
}

#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub enum Job {
    /// Units of a kind; the kind can change to a better one while they wait.
    Units(#[serde(with = "crate::save::kind")] Arc<Kind>, i32),
    Research(Arc<str>),
}

#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Batch {
    pub number: u32,
    pub job: Job,
    /// Price of everything that is still to come.
    pub price: Amounts,
    /// Price of a single unit, not rounded.
    each: Amounts,
    /// Units that were ordered at first; as many come again if the order repeats.
    ordered: i32,
    /// The player knows that there is no room to let them out.
    is_stuck: bool,
    pub started: bool,
    /// Milliseconds.
    pub left: Long,
    pub total: Long,
}

impl Batch {
    pub fn new(job: Job, price: Amounts, total: Long) -> Self {
        let ordered = if let Job::Units(_, count) = &job { *count } else { 1 };
        Self { number: 0, job, price, each: price, ordered, is_stuck: false, started: false, left: total, total }
    }

    /// People that need room when it starts.
    fn people(&self) -> i32 {
        if let Job::Units(kind, count) = &self.job { kind.cost.as_ref().map_or(0, |c| c.population) * count } else { 0 }
    }
}

#[derive(Clone, Debug, PartialEq, serde::Serialize, serde::Deserialize)]
pub struct Rally {
    pub place: Vec2,
    pub target: Option<Id>,
    pub errand: Errand,
}

impl Rally {
    pub fn new(place: Vec2, target: Option<Id>) -> Self {
        Self { place, target, errand: Errand::Any }
    }
}

#[derive(Clone, Debug, Default, serde::Serialize, serde::Deserialize)]
pub struct Production {
    pub queue: VecDeque<Batch>,
    pub repeats: bool,
    pub rally: Vec<Rally>,
    /// Number of the latest order.
    pub last_number: u32,
    /// When the work of the next second is done, 0 while there is nothing to do.
    next_work: u64,
}

/// Whether somebody is in the way of a new building: all corners of the cell below have to be closer than the room that the unit needs. Whoever works at the edge is not in the way.
fn stands_on(rect: &Rect, place: Vec2, radius: Fixed) -> bool {
    let (x, z) = (place.x.floor(), place.z.floor());
    [(0, 0), (1, 0), (0, 1), (1, 1)].iter().all(|(dx, dz)| rect.distance(Vec2::new(Fixed::int(x + dx), Fixed::int(z + dz))) < radius)
}

/// Price of many units in whole numbers. Nothing if it is more than anybody can own; the number would no longer fit.
fn price_of(each: &Amounts, count: i32) -> Option<Amounts> {
    let mut price = [Fixed::ZERO; 4];
    for (p, one) in price.iter_mut().zip(each) {
        let whole = (i64::from(one.0) * i64::from(count)) >> 16;
        *p = Fixed::int(i32::try_from(whole).ok().filter(|w| *w < 32_000)?);
    }
    Some(price)
}

fn teamwork(people: usize) -> Fixed {
    if people < 2 { Fixed::ONE } else { power(people as u32, TEAMWORK) / people as i32 }
}

impl World {
    /// Replace `{civ}` and `{native}` and leave out what does not exist for this people.
    pub fn resolve(&mut self, names: &[String], civ: &str, native: &str) -> Vec<String> {
        let names: Vec<String> = names.iter().map(|n| n.replace("{civ}", civ).replace("{native}", native)).collect();
        names.into_iter().filter(|n| self.kinds.exists(n)).collect()
    }

    pub fn trains(&mut self, id: Id) -> Vec<String> {
        let Some(object) = self.object(id).filter(|o| o.foundation.is_none()) else { return Vec::new() };
        let Some(names) = object.kind.trainer.as_ref().map(|t| t.kinds.clone()) else { return Vec::new() };
        let (native, owner) = (object.kind.civ.clone(), object.owner as usize);
        let civ = self.players[owner].civ.clone();
        let mut names = self.resolve(&names, &civ, &native);
        names.retain(|n| !self.players[owner].disabled_kinds.contains(n));
        names
    }

    pub fn builds(&mut self, id: Id) -> Vec<String> {
        let Some(object) = self.object(id) else { return Vec::new() };
        let Some((_, names)) = object.kind.builder.clone() else { return Vec::new() };
        let (native, owner) = (object.kind.civ.clone(), object.owner as usize);
        let civ = self.players[owner].civ.clone();
        let mut names = self.resolve(&names, &civ, &native);
        names.retain(|n| !self.players[owner].disabled_kinds.contains(n));
        names
    }

    // Construction

    fn outline(kind: &Kind, place: Vec2, angle: Fixed) -> Option<Rect> {
        match (&kind.obstruction.as_ref()?.solid, kind.footprint) {
            (Solid::Static(parts), _) if parts.len() == 1 => Some(Rect::new(place, angle, parts[0].1, parts[0].2)),
            (_, Some(Shape::Square(width, depth))) => Some(Rect::new(place, angle, width, depth)),
            (_, Some(Shape::Circle(radius))) => Some(Rect::new(place, angle, radius * 2, radius * 2)),
            _ => None,
        }
    }

    /// Why a building cannot stand here, if so.
    pub fn placement_problem(&self, kind: &Kind, player: u8, place: Vec2, angle: Fixed) -> Option<&'static str> {
        self.placement_problem_beside(kind, player, place, angle, [0; 2])
    }

    /// Pieces of walls may overlap with others of their groups.
    pub fn placement_problem_beside(&self, kind: &Kind, player: u8, place: Vec2, angle: Fixed, groups: [Id; 2]) -> Option<&'static str> {
        let Some(placement) = &kind.placement else { return Some("This cannot be built.") };
        let Some(rect) = Self::outline(kind, place, angle) else { return Some("This cannot be built.") };
        // The front of a dock has to be in the water and its back on land.
        let depth = |ahead: Fixed| self.ground.water() - self.ground.height(rect.global(Vec2::new(Fixed::ZERO, ahead)));
        if placement.on_shore && !(self.ground.allows(Use::BuildOnShore, &rect) && depth(rect.half.z) > Fixed::ONE && depth(-rect.half.z) < Fixed::int(2)) {
            return Some("This must be built on the shore.");
        }
        if !placement.on_shore && !self.ground.allows(if placement.in_shallows { Use::Terrain } else { Use::BuildOnLand }, &rect) {
            return Some("The ground is not suitable.");
        }
        if !self.players[player as usize].is_computer && !self.sight.is_explored(player, place) {
            return Some("This cannot be built in unexplored area.");
        }
        if let Some(problem) = self.land_problem(placement, player, place) {
            return Some(problem);
        }
        if self.obstacles.around(rect.cells(Fixed::ONE)).any(|s| s.obstacle.blocks_buildings && !self.object(s.id).is_some_and(|o| o.groups.iter().any(|g| *g != 0 && groups.contains(g))) && s.obstacle.rect.distance_to(&rect) == Fixed::ZERO) {
            return Some("Something is in the way.");
        }
        if let Some((classes, min, max)) = &placement.distance {
            let mut others = self.objects.iter().flatten().filter(|o| o.owner == player && classes.matches(&o.kind.classes)).filter_map(|o| self.body(o.id)).map(|b| (b.position - place).length());
            if *min > Fixed::ZERO && others.any(|d| d < *min) {
                return Some("Too close to a similar building.");
            }
            if let Some(max) = max && !others.any(|d| d <= *max) {
                return Some("Too far away.");
            }
        }
        None
    }

    /// Start a building site and pay for it.
    pub fn found(&mut self, name: &str, player: u8, place: Vec2, angle: Fixed) -> Result<Id, &'static str> {
        self.found_beside(name, player, place, angle, [0; 2])
    }

    pub fn found_beside(&mut self, name: &str, player: u8, place: Vec2, angle: Fixed, groups: [Id; 2]) -> Result<Id, &'static str> {
        let kind = self.kinds.of(name, player, &[]).map_err(|_| "This cannot be built.")?;
        if !self.fulfils(player, &kind.requirement) {
            return Err("This cannot be built yet.");
        }
        if kind.placement.as_ref().is_some_and(|p| !self.players[player as usize].has_room_for(&p.category, 1)) {
            return Err("Build limit reached");
        }
        if let Some(problem) = self.placement_problem_beside(&kind, player, place, angle, groups) {
            return Err(problem);
        }
        let price = kind.cost.as_ref().map_or([Fixed::ZERO; 4], |c| c.resources);
        if !self.players[player as usize].pay(&price) {
            return Err("Insufficient resources.");
        }
        let id = self.objects.len() as Id;
        self.add_as(id, kind, player, place, angle, Some(Foundation { begun: false, progress: Fixed::ZERO, price }));
        self.object_mut(id).unwrap().groups = groups;
        Ok(id)
    }

    /// Give back the part of the price that was not yet built.
    pub(crate) fn refund_foundation(&mut self, id: Id) {
        let Some(object) = self.object(id) else { return };
        let Some(foundation) = &object.foundation else { return };
        let left = Fixed::ONE - foundation.progress;
        let back = foundation.price.map(|r| Fixed::int(-(-(r * left)).floor()));
        let owner = object.owner as usize;
        self.players[owner].refund(&back);
    }

    /// Clear the site: bushes disappear, people walk away. True once nothing is in the way.
    fn clear_site(&mut self, id: Id) -> bool {
        let Some(object) = self.object(id) else { return false };
        if object.foundation.as_ref().is_none_or(|f| f.begun) {
            return true;
        }
        let blocks = object.kind.obstruction.as_ref().is_some_and(|o| o.blocks_movement);
        let Some(rect) = Self::outline(&object.kind, self.body(id).unwrap().position, self.body(id).unwrap().angle) else { return true };
        if blocks {
            let reach = rect.half.length() + Fixed::int(8);
            let inside: Vec<Id> = self.near(rect.center, reach, |o| o.id != id && o.kind.obstruction.is_some()).into_iter().filter(|&other| {
                let body = self.body(other).unwrap();
                match body.outline {
                    crate::motion::Outline::Round(radius) => stands_on(&rect, body.position, radius),
                    outline => crate::motion::distance(outline, body.position, crate::motion::Outline::Square(rect), rect.center) == Fixed::ZERO,
                }
            }).collect();
            let mut waiting = false;
            for other in inside {
                let object = self.object(other).unwrap();
                let obstruction = object.kind.obstruction.as_ref().unwrap();
                if obstruction.removed_by_construction {
                    self.remove(other);
                } else if self.body(other).unwrap().mover.is_some() && obstruction.blocks_construction {
                    waiting = true;
                    // Walk straight out to the closest side, then go on with the former orders.
                    let on_way = matches!(object.orders.list.front(), Some(Order { task: Task::Walk(to), forced: false }) if rect.distance(*to) > Fixed::ZERO);
                    if !on_way {
                        let out = rect.nearest_outside(self.body(other).unwrap().position, Fixed::int(4));
                        self.order(other, Order { task: Task::Walk(out), forced: false }, false, true);
                    }
                }
            }
            if waiting {
                return false;
            }
        }
        self.unstand(id);
        self.object_mut(id).unwrap().foundation.as_mut().unwrap().begun = true;
        self.stand(id);
        true
    }

    /// One stroke of work on a building; true if it is finished.
    pub(crate) fn build(&mut self, builder: Id, id: Id) -> bool {
        if !self.clear_site(id) {
            return false;
        }
        let rate = self.object(builder).and_then(|o| o.kind.builder.as_ref()).map_or(Fixed::ZERO, |b| b.0);
        let Some(object) = self.object_mut(id) else { return true };
        let (Some(health), Some(cost)) = (&object.kind.health, &object.kind.cost) else { return true };
        let seconds = if object.foundation.is_some() { cost.seconds } else { cost.seconds * object.kind.repair_ratio.unwrap_or(Fixed::ONE) };
        let most = health.max;
        let gain = if seconds > Fixed::ZERO { (rate * teamwork(object.builders.len())).mul_div(most, seconds) } else { most };
        object.health = (object.health + gain).min(most);
        let done = object.health == most;
        if let Some(foundation) = &mut object.foundation {
            foundation.progress = foundation.progress.max(object.health / most);
            if done {
                object.foundation = None;
                self.count(id, 1);
                let (owner, kind) = (self.object(id).unwrap().owner, self.object(id).unwrap().kind.clone());
                self.note(owner, Deed::Built, &kind);
                self.events.push(Event::Finished(id));
            }
        }
        if done {
            self.dismiss_builders(id, builder);
        }
        done
    }

    // Training and research

    /// Exact price of one unit at this building.
    fn price_of_one(&self, id: Id, kind: &Kind) -> Option<Amounts> {
        let (trainer, cost) = (self.object(id)?.kind.trainer.as_ref()?, kind.cost.as_ref()?);
        Some(std::array::from_fn(|i| cost.resources[i] * trainer.price[i]))
    }

    /// What `count` units cost a player at this building, and their time in milliseconds.
    pub fn training_price(&self, id: Id, kind: &Kind, count: i32) -> Option<(Amounts, Long)> {
        let price = price_of(&self.price_of_one(id, kind)?, count)?;
        let (trainer, cost) = (self.object(id)?.kind.trainer.as_ref()?, kind.cost.as_ref()?);
        // Many at once are faster than one after the other.
        Some((price, Long::from(cost.seconds * trainer.time * power(count as u32, trainer.batch_exponent)) * 1000))
    }

    /// Order units; false if that is not possible.
    pub fn train(&mut self, id: Id, name: &str, count: i32, front: bool) -> bool {
        if count <= 0 || !self.trains(id).iter().any(|n| n == name) {
            return false;
        }
        let owner = self.object(id).unwrap().owner;
        let Ok(kind) = self.kinds.of(name, owner, &[]) else { return false };
        if !self.fulfils(owner, &kind.requirement) {
            return false;
        }
        let player = &self.players[owner as usize];
        let sort = kind.training_category.clone();
        let too_many = kind.match_limit.is_some_and(|most| player.match_counts.get(name).copied().unwrap_or(0) + count > most);
        if too_many || sort.as_ref().is_some_and(|s| !player.has_room_for(s, count)) {
            self.events.push(Event::Message(owner, "Training limit reached"));
            return false;
        }
        let Some((price, total)) = self.training_price(id, &kind, count) else {
            self.events.push(Event::Message(owner, "Insufficient resources."));
            return false;
        };
        let limited = kind.match_limit.is_some();
        let each = self.price_of_one(id, &kind).unwrap_or(price);
        if !self.enqueue(id, Batch { each, ..Batch::new(Job::Units(kind, count), price, total) }, front) {
            return false;
        }
        let player = &mut self.players[owner as usize];
        if let Some(sort) = sort {
            player.count_sort(&sort, count);
        }
        if limited {
            *player.match_counts.entry(name.to_owned()).or_default() += count;
        }
        true
    }

    /// Pay for an order and put it into the queue.
    pub(crate) fn enqueue(&mut self, id: Id, mut batch: Batch, front: bool) -> bool {
        let object = self.object(id).unwrap();
        let owner = object.owner;
        if object.rebuilding.is_some() && object.production.queue.is_empty() {
            self.events.push(Event::Message(owner, "Entity is being upgraded. Cannot start production."));
            return false;
        }
        if object.production.queue.len() >= LONGEST_QUEUE {
            self.events.push(Event::Message(owner, "The production queue is full."));
            return false;
        }
        if !self.players[owner as usize].pay(&batch.price) {
            self.events.push(Event::Message(owner, "Insufficient resources."));
            return false;
        }
        let production = &mut self.object_mut(id).unwrap().production;
        production.last_number += 1;
        batch.number = production.last_number;
        let (units, technology) = match &batch.job {
            Job::Units(kind, count) => (Some((kind.clone(), *count)), None),
            Job::Research(name) => (None, Some(name.clone())),
        };
        if front {
            production.queue.push_front(batch);
        } else {
            production.queue.push_back(batch);
        }
        self.events.push(Event::Queued { building: id, player: owner, units, technology });
        true
    }

    /// Take an order out of the queue and give back its price.
    pub fn cancel(&mut self, id: Id, number: u32) {
        let Some(object) = self.object_mut(id) else { return };
        let owner = object.owner as usize;
        let Some(at) = object.production.queue.iter().position(|b| b.number == number) else { return };
        let batch = object.production.queue.remove(at).unwrap();
        if object.production.queue.is_empty() {
            object.production.next_work = 0;
        }
        let player = &mut self.players[owner];
        player.refund(&batch.price);
        player.training_blocked = false;
        if batch.started {
            player.reserved -= batch.people();
        }
        match &batch.job {
            Job::Units(kind, count) => {
                if let Some(sort) = &kind.training_category {
                    player.count_sort(sort, -count);
                }
                if kind.match_limit.is_some() {
                    *player.match_counts.entry(kind.name.clone()).or_default() -= count;
                }
            }
            Job::Research(name) => {
                player.in_progress.remove(&**name);
            }
        }
    }

    pub(crate) fn clear_production(&mut self, id: Id) {
        while let Some(number) = self.object(id).and_then(|o| o.production.queue.front()).map(|b| b.number) {
            self.cancel(id, number);
        }
    }

    /// Go on with the orders in the queue. All work of a second is done at its end.
    pub(crate) fn produce(&mut self, id: Id) {
        const SECOND: u64 = 1_000_000;
        let now = self.time;
        let Some(object) = self.object_mut(id) else { return };
        let works = object.inside.is_none() && !object.production.queue.is_empty();
        let next = &mut object.production.next_work;
        if !works {
            *next = 0;
        } else if *next == 0 {
            *next = now + SECOND - u64::from(TURN_MS) * 1000;
        } else if now >= *next {
            *next += SECOND;
            self.produce_for_a_second(id);
        }
    }

    fn produce_for_a_second(&mut self, id: Id) {
        let mut time = Long::int(1000);
        loop {
            let Some(object) = self.object(id) else { return };
            let owner = object.owner;
            let Some(batch) = object.production.queue.front() else { return };
            let (people, started) = (batch.people(), batch.started);
            if !started {
                let player = &mut self.players[owner as usize];
                if people > 0 && player.population + player.reserved + people > player.population_limit() {
                    player.training_blocked = true;
                    return;
                }
                player.training_blocked = false;
                player.reserved += people;
            }
            let batch = self.object_mut(id).unwrap().production.queue.front_mut().unwrap();
            batch.started = true;
            let used = time.min(batch.left);
            batch.left -= used;
            if batch.left > Long::ZERO {
                return;
            }
            // The next order does not get the rest of the second but as much as this one has used. That makes orders that
            // follow each other up to a second faster, and all prices and times of the game were tried out like that.
            time = used;
            match batch.job.clone() {
                Job::Research(name) => {
                    self.object_mut(id).unwrap().production.queue.pop_front();
                    self.learn(owner, &name);
                }
                Job::Units(kind, wanted) => {
                    let made = self.release(id, &kind, wanted);
                    self.players[owner as usize].reserved -= people / wanted * made;
                    self.players[owner as usize].training_blocked = made < wanted;
                    let production = &mut self.object_mut(id).unwrap().production;
                    if made < wanted {
                        let batch = production.queue.front_mut().unwrap();
                        let left = wanted - made;
                        batch.price = price_of(&batch.each, left).unwrap_or(batch.price);
                        batch.job = Job::Units(kind, left);
                        if !std::mem::replace(&mut batch.is_stuck, true) {
                            self.events.push(Event::Message(owner, "Can't find free space to spawn trained units."));
                        }
                        return;
                    }
                    let ordered = production.queue.pop_front().map_or(wanted, |b| b.ordered);
                    if production.repeats {
                        if !self.train(id, &kind.name, ordered, false) {
                            self.object_mut(id).unwrap().production.repeats = false;
                            self.events.push(Event::Message(owner, "Could not auto-queue unit, de-activating."));
                        }
                        return;
                    }
                }
            }
        }
    }

    /// Put trained units next to the building and send them to the rally point.
    fn release(&mut self, id: Id, kind: &Arc<Kind>, count: i32) -> i32 {
        let (owner, rally, number) = {
            let object = self.object(id).unwrap();
            (object.owner, object.production.rally.clone(), object.production.queue.front().map_or(0, |b| b.number))
        };
        let middle = self.body(id).unwrap().position;
        // With the building itself as rally point, people stay inside.
        let inside = rally.first().is_some_and(|r| r.target == Some(id));
        let mut new = Vec::new();
        let mut made = 0;
        while made < count {
            let free = self.free_place_beside(id, kind, rally.first().map(|r| r.place));
            let Some(place) = free.or(Some(middle).filter(|_| inside)) else { break };
            let unit = self.objects.len() as Id;
            // From now on the unit itself counts instead of the order.
            if let Some(sort) = &kind.training_category {
                self.players[owner as usize].count_sort(sort, -1);
            }
            let kind = self.kinds.of(&kind.name, owner, &[]).unwrap_or_else(|_| kind.clone());
            let kind = self.promoted(kind, owner);
            self.add_as(unit, kind.clone(), owner, place, (place - middle).angle(), None);
            self.hold(unit, place);
            self.note(owner, Deed::Trained, &kind);
            self.events.push(Event::Trained(unit));
            self.events.push(Event::Released { building: id, number, unit });
            made += 1;
            if inside && self.garrison(unit, id) {
                continue;
            }
            if free.is_none() {
                self.remove(unit);
                made -= 1;
                break;
            }
            new.push(unit);
        }
        if !inside {
            self.follow_rally(&new, &rally);
        }
        made
    }

    /// Free places in rows around the building, the one closest to the rally point or the entrance first.
    pub(crate) fn free_place_beside(&self, id: Id, kind: &Kind, rally: Option<Vec2>) -> Option<Vec2> {
        let body = self.body(id)?;
        self.free_place_around(body.position, body.angle, self.footprint(id)?, kind, rally)
    }

    pub(crate) fn free_place_around(&self, middle: Vec2, angle: Fixed, footprint: Shape, kind: &Kind, rally: Option<Vec2>) -> Option<Vec2> {
        let motion = kind.motion.as_ref()?;
        let clearance = Use::Walk(motion.passability).clearance();
        let gap = clearance * 3;
        let (width, depth) = match footprint {
            Shape::Circle(radius) => (radius * 2, radius * 2),
            Shape::Square(width, depth) => (width, depth),
        };
        let front = middle + Vec2::new(Fixed::ZERO, depth / 2).rotated(angle);
        let wish = rally.unwrap_or(front);
        let natural = self.ground.layer(Use::Walk(motion.passability)).natural();
        for row in 0..(10 / gap.floor().max(1)).max(1) {
            let (w, d) = ((width + gap) / 2 + gap * row, (depth + gap) / 2 + gap * row);
            let (nx, nz) = ((w * 2 / gap).floor().max(1), (d * 2 / gap).floor().max(1));
            let along = |i: i32, n: i32, half: Fixed| Fixed(-half.0 + (i64::from(half.0) * 2 * i64::from(i) / i64::from(n)) as i32);
            let sides = (0..=nx).flat_map(|i| [Vec2::new(along(i, nx, w), d), Vec2::new(along(i, nx, w), -d)]).chain((1..nz).flat_map(|i| [Vec2::new(w, along(i, nz, d)), Vec2::new(-w, along(i, nz, d))]));
            let mut places: Vec<Vec2> = sides.map(|p| middle + p.rotated(angle)).collect();
            places.sort_by_key(|p| ((*p - wish).square(), p.x, p.z));
            let free = places.into_iter().find(|&p| {
                let nobody = || self.near(p, clearance * 2, |o| o.kind.motion.is_some() && o.kind.obstruction.is_some()).iter().all(|&o| {
                    let other = self.body(o).unwrap();
                    (other.position - p).length() >= clearance * 2 || !other.blocks
                });
                let square = Rect::new(p, Fixed::ZERO, clearance * 2, clearance * 2);
                !natural.get(p.x.floor(), p.z.floor()) && !self.obstacles.around(square.cells(Fixed::ZERO)).any(|s| s.blocks_movement && s.obstacle.rect.distance_to(&square) == Fixed::ZERO) && nobody()
            });
            if free.is_some() {
                return free;
            }
        }
        None
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn whoever_stands_at_the_edge_is_not_in_the_way() {
        let site = Rect::new(Vec2::new(Fixed::int(50), Fixed::int(50)), Fixed::ZERO, Fixed::int(10), Fixed::int(10));
        let stands = |x: f64| stands_on(&site, Vec2::new(Fixed::from_f64(x), Fixed::from_f64(50.5)), Fixed::from_f64(0.8));
        assert!(stands(50.0) && stands(54.9));
        assert!(!stands(55.1) && !stands(57.0));
    }
}
