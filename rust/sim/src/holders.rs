//! Units inside of buildings and ships and on top of walls.
use crate::fixed::{Fixed, Vec2};
use crate::kind::Kind;
use crate::motion::{Aim, News};
use crate::obstacles::Id;
use crate::work::{Next, Order, Stage, Task};
use crate::world::{Event, World};
use std::sync::Arc;

/// Ships wait for passengers who are closer than this and can walk to them.
const WAIT_FOR: Fixed = Fixed::int(200);

impl World {
    /// Places taken by a unit, including those who are inside of it.
    fn size(&self, id: Id) -> Fixed {
        self.object(id).map_or(Fixed::ZERO, |o| o.kind.garrison_size.unwrap_or(Fixed::ZERO) + self.occupied(id))
    }

    pub fn occupied(&self, id: Id) -> Fixed {
        self.object(id).map_or(Fixed::ZERO, |o| o.garrison.iter().fold(Fixed::ZERO, |sum, g| sum + self.size(*g)))
    }

    fn may_stay(&self, id: Id, holder: Id) -> bool {
        let (Some(object), Some(house)) = (self.object(id), self.object(holder)) else { return false };
        self.is_mutual_ally(object.owner, house.owner) && house.kind.garrison.as_ref().is_some_and(|g| g.accepts.matches(&object.kind.classes))
    }

    fn is_too_damaged(&self, holder: Id) -> bool {
        self.object(holder).is_some_and(|o| o.kind.garrison.as_ref().zip(o.kind.health.as_ref()).is_some_and(|(g, h)| g.eject_health > Fixed::ZERO && o.health <= Fixed::int((g.eject_health * h.max).floor())))
    }

    pub fn can_garrison(&self, id: Id, holder: Id) -> bool {
        let (Some(object), Some(house)) = (self.object(id), self.object(holder)) else { return false };
        id != holder && object.inside.is_none() && object.turret.is_none() && object.kind.garrison_size.is_some() && house.foundation.is_none() && self.may_stay(id, holder) && house.kind.garrison.as_ref().is_some_and(|g| self.occupied(holder) + self.size(id) <= g.max) && !self.is_too_damaged(holder)
    }

    /// Put a unit into a building or ship at once.
    pub fn garrison(&mut self, id: Id, holder: Id) -> bool {
        if !self.can_garrison(id, holder) {
            return false;
        }
        self.slip_away(id);
        self.leave_work(id);
        // Whatever it carries is delivered.
        if self.accepts(id, holder) {
            self.hand_over(id, holder);
        }
        let object = self.object_mut(id).unwrap();
        object.inside = Some(holder);
        object.orders.list.clear();
        let body = self.body_mut(id).unwrap();
        body.away = true;
        self.object_mut(holder).unwrap().garrison.push(id);
        self.events.push(Event::Garrisoned(id, holder));
        true
    }

    /// Let a unit out; without a free place it stays inside unless it is forced.
    pub fn ungarrison(&mut self, id: Id, forced: bool) -> bool {
        let Some(object) = self.object(id) else { return false };
        let Some(holder) = object.inside else { return true };
        let kind = object.kind.clone();
        let Some(place) = self.way_out(holder, &kind, forced) else { return false };
        self.object_mut(holder).unwrap().garrison.retain(|g| *g != id);
        self.step_out(id, holder, place);
        true
    }

    fn way_out(&self, holder: Id, kind: &Arc<Kind>, forced: bool) -> Option<Vec2> {
        // Nobody gets out of something that is itself inside of something else.
        self.place_in_world(holder)?;
        let rally = self.object(holder)?.production.rally.first().map(|r| r.place);
        self.free_place_beside(holder, kind, rally).or_else(|| self.body(holder).filter(|_| forced).map(|b| b.position))
    }

    fn step_out(&mut self, id: Id, holder: Id, place: Vec2) {
        let middle = self.body(holder).unwrap().position;
        let time = self.time;
        let object = self.object_mut(id).unwrap();
        (object.inside, object.turret) = (None, None);
        object.fight.idle_since = time;
        object.fight.held = Some(place);
        if let Some(stance) = object.fight.former_stance.take() {
            object.fight.stance = stance;
        }
        let body = self.body_mut(id).unwrap();
        (body.away, body.fixed) = (false, false);
        body.place(place);
        if place != middle {
            body.angle = (place - middle).angle();
        }
        body.idle = true;
        self.moved(id);
        self.events.push(Event::Ungarrisoned(id, holder));
    }

    /// Let people out of a building together; returns how many had to stay inside.
    pub(crate) fn let_out(&mut self, holder: Id, ids: &[Id]) -> usize {
        let out: Vec<Id> = ids.iter().copied().filter(|i| self.ungarrison(*i, false)).collect();
        self.send_away(holder, &out);
        ids.len() - out.len()
    }

    /// Whoever comes out of a building of the same player goes to its rally point.
    fn send_away(&mut self, holder: Id, ids: &[Id]) {
        let Some(house) = self.object(holder) else { return };
        let (owner, rally) = (house.owner, house.production.rally.clone());
        // With the building itself as its rally point they would go inside again at once.
        if rally.first().is_some_and(|r| r.target != Some(holder)) {
            let ids: Vec<Id> = ids.iter().copied().filter(|i| self.object(*i).is_some_and(|o| o.owner == owner)).collect();
            self.follow_rally(&ids, &rally);
        }
    }

    pub fn ungarrison_all(&mut self, holder: Id) {
        let ids = self.object(holder).map(|o| o.garrison.clone()).unwrap_or_default();
        self.let_out(holder, &ids);
        for id in self.object(holder).map(|o| o.turrets.iter().flatten().copied().collect::<Vec<_>>()).unwrap_or_default() {
            self.leave_turret(id, false);
        }
    }

    /// Everybody has to leave; who cannot dies. Returns those who got out.
    pub(crate) fn evict(&mut self, holder: Id, who: impl Fn(&World, Id) -> bool) -> Vec<Id> {
        let Some(object) = self.object(holder) else { return Vec::new() };
        let ejects = object.kind.garrison.as_ref().map(|g| g.ejects_on_destroy.clone());
        let mut ids = object.garrison.clone();
        ids.retain(|g| who(self, *g));
        ids.retain(|&id| {
            let saved = ejects.as_ref().zip(self.object(id)).is_some_and(|(e, o)| e.matches(&o.kind.classes)) && self.ungarrison(id, true);
            if !saved {
                self.object_mut(holder).unwrap().garrison.retain(|g| *g != id);
                self.die(id, None);
            }
            saved
        });
        ids
    }

    /// Nobody stays in a building that is about to collapse.
    pub(crate) fn check_shelter(&mut self, holder: Id) {
        if self.is_too_damaged(holder) && self.object(holder).is_some_and(|o| !o.garrison.is_empty()) {
            let out = self.evict(holder, |_, _| true);
            self.send_away(holder, &out);
        }
    }

    /// Who is no longer a friend has to leave.
    pub(crate) fn check_guests(&mut self, holder: Id) {
        if self.object(holder).is_some_and(|o| !o.garrison.is_empty()) {
            self.evict(holder, |world, id| !world.may_stay(id, holder));
        }
        for id in self.object(holder).map(|o| o.turrets.iter().flatten().copied().collect::<Vec<_>>()).unwrap_or_default() {
            if !self.object(id).zip(self.object(holder)).is_some_and(|(a, b)| self.is_mutual_ally(a.owner, b.owner)) {
                self.leave_turret(id, true);
            }
        }
    }

    // Turrets: places on walls and towers from which units can shoot

    fn free_turret(&self, id: Id, holder: Id) -> Option<usize> {
        let (object, wall) = (self.object(id)?, self.object(holder)?);
        if wall.foundation.is_some() || !self.is_mutual_ally(object.owner, wall.owner) {
            return None;
        }
        wall.kind.arms.turrets.iter().zip(&wall.turrets).position(|(point, taken)| taken.is_none() && point.kind.is_none() && point.accepts.as_ref().is_none_or(|a| a.matches(&object.kind.classes)))
    }

    pub fn can_occupy(&self, id: Id, holder: Id) -> bool {
        id != holder && self.object(id).is_some_and(|o| o.inside.is_none() && o.turret.is_none() && o.kind.turretable && o.kind.motion.is_some()) && self.free_turret(id, holder).is_some()
    }

    pub fn occupy(&mut self, id: Id, holder: Id) -> bool {
        if !self.can_occupy(id, holder) {
            return false;
        }
        let point = self.free_turret(id, holder).unwrap();
        self.take_turret(id, holder, point);
        true
    }

    pub(crate) fn take_turret(&mut self, id: Id, holder: Id, point: usize) {
        self.slip_away(id);
        self.leave_work(id);
        self.object_mut(holder).unwrap().turrets[point] = Some(id);
        let object = self.object_mut(id).unwrap();
        object.turret = Some((holder, point));
        object.orders.list.clear();
        object.fight.former_stance = Some(std::mem::replace(&mut object.fight.stance, crate::arms::Stance::Standground));
        self.body_mut(id).unwrap().fixed = true;
        self.place_on_turret(id);
        self.moved(id);
        self.events.push(Event::Garrisoned(id, holder));
    }

    fn place_on_turret(&mut self, id: Id) {
        let Some((holder, point)) = self.object(id).and_then(|o| o.turret) else { return };
        let (Some(wall), Some(body)) = (self.object(holder), self.body(holder)) else { return };
        let Some(turret) = wall.kind.arms.turrets.get(point) else { return };
        let place = body.position + Vec2::new(turret.place[0], turret.place[2]).rotated(body.angle);
        let angle = body.angle + turret.angle.unwrap_or(Fixed::ZERO);
        let body = self.body_mut(id).unwrap();
        if body.position != place {
            body.place(place);
            body.angle = angle;
        }
    }

    pub fn leave_turret(&mut self, id: Id, forced: bool) -> bool {
        let Some(object) = self.object(id) else { return false };
        let Some((holder, point)) = object.turret else { return true };
        let kind = object.kind.clone();
        if !forced && !self.object(holder).is_some_and(|h| h.kind.arms.turrets.get(point).is_none_or(|t| t.ejectable)) {
            return false;
        }
        let Some(place) = self.way_out(holder, &kind, forced) else { return false };
        self.object_mut(holder).unwrap().turrets[point] = None;
        self.leave_work(id);
        self.step_out(id, holder, place);
        if !forced {
            self.send_away(holder, &[id]);
        }
        true
    }

    /// Ships and wagons take the people on their turrets along.
    pub(crate) fn carry_turrets(&mut self, id: Id) {
        let Some(object) = self.object(id).filter(|o| o.kind.motion.is_some() && o.turrets.iter().any(Option::is_some)) else { return };
        for unit in object.turrets.iter().flatten().copied().collect::<Vec<_>>() {
            self.place_on_turret(unit);
        }
    }

    // Orders

    /// Walk to a building or ship and go inside or on top.
    pub(crate) fn enter(&mut self, id: Id, holder: Id, on_top: bool, stage: Stage, news: Option<News>) -> Next {
        let possible = if on_top { self.can_occupy(id, holder) } else { self.can_garrison(id, holder) };
        if !possible || !self.can_move(id) {
            self.finish(id);
            return Next::Again;
        }
        let house = self.object(holder).unwrap();
        let range = house.kind.garrison.as_ref().filter(|_| !on_top).map_or(Fixed::int(2), |g| g.loading_range);
        if self.within(id, holder, range) {
            let rest = self.object(id).unwrap().orders.list.clone();
            let entered = if on_top { self.occupy(id, holder) } else { self.garrison(id, holder) };
            if !entered {
                self.object_mut(id).unwrap().orders.list = rest;
                self.finish(id);
            }
            return Next::Wait;
        }
        match stage {
            Stage::New => {
                let comes = house.kind.garrison.as_ref().is_some_and(|g| g.pickup) && house.owner == self.object(id).unwrap().owner && house.kind.motion.is_some();
                if self.object(id).unwrap().kind.arms.pack.as_ref().is_some_and(|p| !p.is_packed) {
                    self.order(id, Order { task: Task::Pack, forced: true }, false, true);
                    return Next::Again;
                }
                self.go(id, Aim::Object(holder), range);
                self.stage(id, Stage::Going);
                if comes && !on_top {
                    self.call_ship(holder, id);
                }
                Next::Wait
            }
            _ if news == Some(News::Failed) => {
                // Wait at the shore for as long as the ship is on its way.
                let coming = self.object(holder).unwrap().orders.list.iter().any(|o| o.task == Task::Pickup(id));
                if !coming {
                    self.finish(id);
                    return Next::Again;
                }
                self.go(id, Aim::Object(holder), range);
                Next::Wait
            }
            _ => Next::Wait,
        }
    }

    /// Ask a ship to come closer after it has done what the player told it to.
    fn call_ship(&mut self, ship: Id, passenger: Id) {
        let order = Order { task: Task::Pickup(passenger), forced: false };
        let list = &self.object(ship).unwrap().orders.list;
        if list.contains(&order) {
            return;
        }
        match list.front() {
            None => self.order(ship, order, true, false),
            Some(first) if !first.forced && !matches!(first.task, Task::Pickup(_)) => self.order(ship, order, false, true),
            _ => {
                let at = list.iter().skip(1).position(|o| !o.forced && !matches!(o.task, Task::Pickup(_))).map_or(list.len(), |i| i + 1);
                self.object_mut(ship).unwrap().orders.list.insert(at, order);
            }
        }
    }

    pub(crate) fn pick_up(&mut self, id: Id, passenger: Id, stage: Stage, news: Option<News>) -> Next {
        let wants = self.object(passenger).and_then(|o| o.orders.list.front()).is_some_and(|o| o.task == Task::Garrison(id));
        let range = self.object(id).and_then(|o| o.kind.garrison.as_ref()).map(|g| g.loading_range);
        let Some(range) = range.filter(|_| wants && self.can_garrison(passenger, id)) else {
            self.finish(id);
            return Next::Again;
        };
        match stage {
            Stage::New if !self.within(id, passenger, range) => {
                let (ship, person) = (self.body(id).unwrap().position, self.body(passenger).unwrap().position);
                if (ship - person).length() < WAIT_FOR && self.can_reach(passenger, id, range) {
                    // The passenger gets here without help.
                    self.stage(id, Stage::Waiting(0));
                } else {
                    self.go(id, Aim::Object(passenger), range);
                    self.stage(id, Stage::Going);
                }
            }
            Stage::Going if matches!(news, Some(News::Arrived | News::Failed)) => {
                self.body_mut(id).unwrap().stop();
                self.stage(id, Stage::Waiting(0));
            }
            _ => {}
        }
        Next::Wait
    }
}
