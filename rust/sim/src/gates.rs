//! Gates that open for friends, and the alarm bell.
use crate::fixed::Fixed;
use crate::obstacles::Id;
use crate::work::{Order, Task};
use crate::world::{Event, World};
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, VecDeque};

#[derive(Clone, Copy, Debug, Default, PartialEq, Serialize, Deserialize)]
pub struct Gate {
    pub open: bool,
    pub locked: bool,
}

impl World {
    /// Open the gate when friends come close, and close it again behind them.
    pub(crate) fn operate_gate(&mut self, id: Id) {
        let Some(object) = self.object(id).filter(|o| o.foundation.is_none()) else { return };
        let Some(range) = object.kind.arms.gate_range else { return };
        let (gate, owner) = (object.gate, object.owner);
        let wanted = !gate.locked && !self.near_object(id, range, |o| o.kind.arms.behaviour.is_some() && self.is_ally(owner, o.owner) && self.can_move(o.id)).is_empty();
        if wanted == gate.open {
            return;
        }
        if !wanted {
            // Nobody gets crushed.
            let occupied = self.near_object(id, range, |o| o.kind.motion.is_some()).into_iter().any(|u| self.apart(id, u).is_some_and(|d| d == Fixed::ZERO));
            if occupied {
                return;
            }
        }
        self.object_mut(id).unwrap().gate.open = wanted;
        self.unstand(id);
        self.stand(id);
        self.events.push(Event::Gate(id, wanted));
    }

    pub fn lock_gate(&mut self, id: Id, locked: bool) {
        let Some(object) = self.object_mut(id).filter(|o| o.kind.arms.gate_range.is_some()) else { return };
        if object.gate.locked != locked {
            object.gate.locked = locked;
            self.unstand(id);
            self.stand(id);
        }
    }

    /// Send everybody who cannot fight into the closest shelter.
    pub fn raise_alarm(&mut self, id: Id) {
        let Some(object) = self.object(id) else { return };
        let (Some((range, search, end, who)), owner) = (object.kind.arms.alarm.clone(), object.owner) else { return };
        let Some(place) = self.place_in_world(id) else { return };
        self.events.push(Event::Alarm(id, true));
        let mut reserved: BTreeMap<Id, Fixed> = BTreeMap::new();
        for unit in self.near_object(id, range, |o| o.owner == owner && o.kind.arms.behaviour.is_some() && who.matches(&o.kind.classes)) {
            let Some(size) = self.object(unit).and_then(|o| o.kind.garrison_size).map(|s| s + self.occupied(unit)) else { continue };
            let shelter = self.near_object(unit, search, |o| o.kind.garrison.is_some() && o.kind.motion.is_none() && self.is_mutual_ally(owner, o.owner)).into_iter().find(|&holder| {
                let house = self.object(holder).unwrap();
                let taken = reserved.get(&holder).copied().unwrap_or_else(|| self.occupied(holder));
                let near = end <= Fixed::ZERO || (self.body(holder).unwrap().position - place).length() <= end;
                near && self.can_garrison(unit, holder) && taken + size <= house.kind.garrison.as_ref().unwrap().max
            });
            match shelter {
                Some(holder) => {
                    let taken = self.occupied(holder);
                    *reserved.entry(holder).or_insert(taken) += size;
                    self.order(unit, Order { task: Task::Garrison(holder), forced: true }, false, false);
                }
                None => {
                    self.remember_work(unit);
                    self.halt(unit);
                }
            }
        }
    }

    pub fn end_alarm(&mut self, id: Id) {
        let Some(object) = self.object(id) else { return };
        let (Some((_, _, end, who)), owner) = (object.kind.arms.alarm.clone(), object.owner) else { return };
        self.events.push(Event::Alarm(id, false));
        for unit in self.near_object(id, end, |o| o.owner == owner && o.kind.arms.behaviour.is_some() && who.matches(&o.kind.classes)) {
            let waiting = self.object(unit).unwrap().orders.list.front().is_none_or(|o| matches!(o.task, Task::Garrison(_)));
            if waiting && !self.back_to_work(unit) {
                self.halt(unit);
            }
        }
        let mut holders = self.near_object(id, end, |o| o.kind.garrison.is_some() && o.kind.motion.is_none() && self.is_mutual_ally(owner, o.owner));
        holders.push(id);
        for holder in holders {
            for unit in self.object(holder).unwrap().garrison.clone() {
                let ours = self.object(unit).is_some_and(|o| o.owner == owner && who.matches(&o.kind.classes));
                let has_work = self.object(unit).is_some_and(|o| !o.former_work.is_empty());
                if ours && self.ungarrison(unit, false) {
                    // The rally point does not count here.
                    if !has_work || !self.back_to_work(unit) {
                        self.halt(unit);
                    }
                }
            }
        }
    }

    /// Keep in mind what somebody was working on before they are sent somewhere else.
    pub(crate) fn remember_work(&mut self, id: Id) {
        let Some(object) = self.object(id).filter(|o| o.former_work.is_empty()) else { return };
        let work = |list: &VecDeque<Order>| list.iter().position(|o| o.task.is_work()).map(|first| list.iter().skip(first).cloned().collect());
        let of_group = object.leader.and_then(|l| self.object(l)).and_then(|o| work(&o.orders.list));
        if let Some(work) = of_group.or_else(|| work(&object.orders.list)) {
            self.object_mut(id).unwrap().former_work = work;
        }
    }

    /// Go on with the former work; false if there is none or the unit cannot get out.
    pub fn back_to_work(&mut self, id: Id) -> bool {
        let Some(object) = self.object(id) else { return false };
        if object.former_work.is_empty() {
            return false;
        }
        let work = object.former_work.clone();
        if object.inside.is_some() && !self.ungarrison(id, false) || self.object(id).is_some_and(|o| o.turret.is_some()) && !self.leave_turret(id, false) {
            return false;
        }
        self.leave_formation(id);
        self.leave_work(id);
        let object = self.object_mut(id).unwrap();
        object.orders.list = work;
        object.former_work.clear();
        self.body_mut(id).unwrap().idle = false;
        true
    }
}
