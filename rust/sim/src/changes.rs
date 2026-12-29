//! Objects that become something else: promotion, packing, upgrades and new owners.
use crate::fixed::Fixed;
use crate::kind::Kind;
use crate::motion::Mover;
use crate::obstacles::Id;
use crate::work::{Next, Order, Stage, Task};
use crate::world::{Event, World};
use std::sync::Arc;

/// A building that is being turned into another one.
#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Rebuilding {
    pub kind: String,
    pub price: crate::kind::Amounts,
    /// Microseconds.
    pub began: u64,
    pub ends: u64,
    /// Sort that already counts for the limits while the work goes on, if it becomes another one.
    sort: Option<String>,
}

impl World {
    /// Turn an object into one of another kind. It keeps its number, so everybody who has something to do with it goes on.
    pub(crate) fn transform(&mut self, id: Id, name: &str) {
        let Some(object) = self.object(id) else { return };
        let (owner, auras) = (object.owner, object.auras.clone());
        let Ok(kind) = self.kinds.of(name, owner, &auras) else { return };
        let before = object_kind(self, id);
        self.change_kind(id, kind.clone());
        let time = self.time;
        let players = self.players.len();
        let object = self.objects[id as usize].as_mut().unwrap();
        if before.supply.is_none() && kind.supply.is_some() {
            object.stock = crate::world::Stock::new(&kind);
        }
        if kind.health.is_none() {
            // Nothing alive any more.
            object.orders = Default::default();
            object.fight = crate::combat::Fight::new(&kind, owner, players, time);
            object.stock = object.stock.take().or_else(|| crate::world::Stock::new(&kind));
        }
        let same_form = before.obstruction.as_ref().map(|o| format!("{:?}", o.solid)) == kind.obstruction.as_ref().map(|o| format!("{:?}", o.solid)) && before.motion.is_some() == kind.motion.is_some();
        if !same_form {
            self.unstand(id);
            self.forget_place(id);
            let body = self.bodies[id as usize].as_mut().unwrap();
            body.outline = crate::world::outline_of(&kind, body.position, body.angle);
            body.blocks = kind.obstruction.as_ref().is_some_and(|o| o.blocks_movement);
            body.mover = kind.motion.as_ref().map(Mover::new);
            self.enter_place(id);
            self.stand(id);
        } else if let Some(body) = self.bodies[id as usize].as_mut() && let (Some(mover), Some(motion)) = (&mut body.mover, &kind.motion) {
            mover.change(motion);
        }
        self.events.push(Event::Changed { id, from: before });
        self.check_guests(id);
    }

    /// Give an object to another player.
    pub fn set_owner(&mut self, id: Id, owner: u8) {
        let Some(object) = self.object(id) else { return };
        let (old, name) = (object.owner, object.kind.name.clone());
        if old == owner {
            return;
        }
        self.leave_formation(id);
        self.clear_production(id);
        self.stop_rebuilding(id);
        self.stop_guarding(id);
        if self.object(id).unwrap().kind.motion.is_some() {
            self.halt(id);
        }
        self.recount(id, -1);
        let object = self.object_mut(id).unwrap();
        object.owner = owner;
        object.production.rally.clear();
        object.production.repeats = false;
        object.auras.clear();
        if let Some(points) = object.fight.points.get(old as usize).copied() {
            object.fight.points[owner as usize] += points;
            object.fight.points[old as usize] = Fixed::ZERO;
        }
        if let Some(behaviour) = &object.kind.arms.behaviour {
            if object.turret.is_none() {
                object.fight.stance = behaviour.stance;
            } else {
                object.fight.former_stance = Some(behaviour.stance);
            }
        }
        self.body_mut(id).unwrap().owner = owner;
        self.recount(id, 1);
        if let Ok(kind) = self.kinds.of(&name, owner, &[]) {
            self.change_kind(id, kind);
        }
        self.events.push(Event::Owned { id, from: old, to: owner });
        self.check_guests(id);
        self.bucket_changed(id);
        if let Some(holder) = self.object(id).and_then(|o| o.inside) {
            self.check_guests(holder);
        }
        for guard in self.object(id).map(|o| o.fight.guarded_by.clone()).unwrap_or_default() {
            if !self.can_guard(guard, id) {
                self.stop_guarding(guard);
            }
        }
    }

    // Packing

    pub(crate) fn pack(&mut self, id: Id, packs: bool, stage: Stage) -> Next {
        let Some(pack) = self.object(id).and_then(|o| o.kind.arms.pack.clone()).filter(|p| p.is_packed != packs) else {
            self.finish(id);
            return Next::Again;
        };
        match stage {
            Stage::Waiting(until) if self.time >= until => {
                self.transform(id, &pack.kind);
                self.events.push(Event::Packed(id, packs));
                self.finish(id);
                Next::Again
            }
            Stage::Waiting(_) => Next::Wait,
            _ => {
                self.body_mut(id).unwrap().stop();
                self.stage(id, Stage::Waiting(self.time + u64::from(pack.milliseconds) * 1000));
                Next::Wait
            }
        }
    }

    /// Orders of the player to pack or unpack; again while it is at work stops it.
    pub fn order_pack(&mut self, id: Id, packs: bool, queued: bool, front: bool) {
        let possible = self.object(id).is_some_and(|o| o.kind.arms.pack.as_ref().is_some_and(|p| p.is_packed != packs));
        if possible {
            self.order(id, Order { task: if packs { Task::Pack } else { Task::Unpack }, forced: true }, queued, front);
        }
    }

    // Upgrades

    /// Kinds a building can be turned into, with the number of the upgrade.
    pub fn upgrades(&mut self, id: Id) -> Vec<(usize, String)> {
        let Some(object) = self.object(id).filter(|o| o.foundation.is_none()) else { return Vec::new() };
        let (kind, civ) = (object.kind.clone(), self.players[object.owner as usize].civ.clone());
        kind.arms.upgrades.iter().enumerate().map(|(i, u)| (i, u.kind.replace("{civ}", &civ).replace("{native}", &kind.civ))).filter(|(_, n)| self.kinds.exists(n)).collect()
    }

    pub fn upgrade(&mut self, id: Id, name: &str) -> bool {
        let Some((number, _)) = self.upgrades(id).into_iter().find(|(_, n)| n == name) else { return false };
        let object = self.object(id).unwrap();
        let (owner, upgrade) = (object.owner, object.kind.arms.upgrades[number].clone());
        if object.rebuilding.is_some() || !self.fulfils(owner, &upgrade.requirement) {
            return false;
        }
        let object = self.object(id).unwrap();
        if !object.production.queue.is_empty() {
            self.events.push(Event::Message(owner, "Entity is producing. Cannot start upgrading."));
            return false;
        }
        let Ok(new) = self.kinds.of(name, owner, &[]) else { return false };
        let sort = new.sort().filter(|s| Some(*s) != object_kind(self, id).sort()).map(str::to_owned);
        if sort.as_ref().is_some_and(|s| !self.players[owner as usize].has_room_for(s, 1)) {
            self.events.push(Event::Message(owner, "Build limit reached"));
            return false;
        }
        if !self.players[owner as usize].pay(&upgrade.cost) {
            self.events.push(Event::Message(owner, "Insufficient resources."));
            return false;
        }
        if let Some(sort) = &sort {
            self.players[owner as usize].count_sort(sort, 1);
        }
        let ends = self.time + ((i64::from(upgrade.seconds.0) * 1_000_000) >> 16) as u64;
        let began = self.time;
        self.object_mut(id).unwrap().rebuilding = Some(Rebuilding { kind: name.to_owned(), price: upgrade.cost, began, ends, sort });
        true
    }

    /// Give up an upgrade and get back what it cost.
    pub fn stop_rebuilding(&mut self, id: Id) {
        let Some(rebuilding) = self.object_mut(id).and_then(|o| o.rebuilding.take()) else { return };
        let owner = self.object(id).unwrap().owner;
        self.players[owner as usize].refund(&rebuilding.price);
        self.release_limit(owner, &rebuilding);
    }

    fn release_limit(&mut self, owner: u8, rebuilding: &Rebuilding) {
        if let Some(sort) = &rebuilding.sort {
            self.players[owner as usize].count_sort(sort, -1);
        }
    }

    pub(crate) fn rebuild(&mut self, id: Id) {
        let time = self.time;
        if let Some(done) = self.object_mut(id).and_then(|o| o.rebuilding.take_if(|r| r.ends <= time)) {
            self.release_limit(self.object(id).unwrap().owner, &done);
            self.transform(id, &done.kind);
            self.events.push(Event::Upgraded(id));
        }
    }
}

fn object_kind(world: &World, id: Id) -> Arc<Kind> {
    world.object(id).unwrap().kind.clone()
}
