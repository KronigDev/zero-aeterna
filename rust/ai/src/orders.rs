//! Short ways to give orders to own units and buildings.
use crate::computer::Computer;
use crate::game::Game;
use crate::place::Place;
use sim::arms::Stance;
use sim::commands::{Command, Duty, Hunt};
use sim::obstacles::Id;

impl Computer {
    fn send(&mut self, id: Id, duty: Duty, queued: bool) {
        self.orders.push(Command::Units { ids: vec![id], duty, queued, front: false, formation: None });
    }

    pub fn walk(&mut self, id: Id, place: Place) {
        self.send(id, Duty::Walk(place.exact()), false);
    }

    /// Walk until the distance to a place is between two values.
    pub fn walk_near(&mut self, g: &Game, id: Id, place: Place, min: f64, max: f64) {
        let Some(from) = g.place_of(id) else { return };
        let away = from.distance(place);
        if away >= min && away <= max {
            return;
        }
        // Somebody who stands exactly there leaves in any direction.
        let (dx, dz) = if away > 0.0 { ((from.x - place.x) / away, (from.z - place.z) / away) } else { (1.0, 0.0) };
        let reach = if away < min { min + (max - min).min(1.0) } else { max - (max - min).min(1.0) };
        self.walk(id, Place::new(place.x + dx * reach, place.z + dz * reach));
    }

    /// Walk as soon as everything else is done.
    pub fn walk_next(&mut self, id: Id, place: Place) {
        self.send(id, Duty::Walk(place.exact()), true);
    }

    /// Fight on the way to a place, but only against some classes and nobody who already has enough opponents.
    pub fn attack_walk(&mut self, id: Id, place: Place, only: &str, except: &str, veto: &[Id]) {
        let except = Some(except.trim().to_owned()).filter(|text| !text.is_empty());
        self.send(id, Duty::AttackWalk(place.exact(), Hunt { capture: true, only: Some(only.to_owned()), except, veto: veto.to_vec() }), false);
    }

    pub fn attack(&mut self, id: Id, target: Id, capture: bool) {
        self.send(id, Duty::Attack { target, capture }, false);
    }

    pub fn attack_next(&mut self, id: Id, target: Id, capture: bool) {
        self.send(id, Duty::Attack { target, capture }, true);
    }

    pub fn stop(&mut self, id: Id) {
        self.send(id, Duty::Stop, false);
    }

    pub fn gather(&mut self, id: Id, source: Id) {
        self.send(id, Duty::Gather(source), false);
    }

    pub fn deliver(&mut self, id: Id, dropsite: Id) {
        self.send(id, Duty::Return(dropsite), false);
    }

    /// With `go_on` similar building sites around follow.
    pub fn repair(&mut self, id: Id, target: Id, go_on: bool, queued: bool) {
        self.send(id, Duty::Repair { target, go_on }, queued);
    }

    pub fn garrison(&mut self, id: Id, holder: Id) {
        self.send(id, Duty::Garrison(holder), false);
    }

    pub fn garrison_next(&mut self, id: Id, holder: Id) {
        self.send(id, Duty::Garrison(holder), true);
    }

    /// Go away from a place.
    pub fn move_apart(&mut self, g: &Game, id: Id, from: Place, distance: f64) {
        if let Some(at) = g.place_of(id) {
            let away = at.distance(from);
            let (dx, dz) = if away > 0.0 { ((at.x - from.x) / away, (at.z - from.z) / away) } else { (1.0, 0.0) };
            self.walk(id, Place::new(at.x + dx * distance, at.z + dz * distance));
        }
    }

    pub fn guard(&mut self, id: Id, target: Id, queued: bool) {
        self.send(id, Duty::Guard(target), queued);
    }

    pub fn stop_guarding(&mut self, id: Id) {
        self.orders.push(Command::RemoveGuard(vec![id]));
    }

    pub fn collect(&mut self, id: Id, treasure: Id) {
        self.send(id, Duty::Treasure(treasure), false);
    }

    pub fn trade(&mut self, id: Id, target: Id, source: Id) {
        self.send(id, Duty::Trade { target, source: Some(source), route: Vec::new() }, false);
    }

    pub fn set_stance(&mut self, id: Id, stance: Stance) {
        self.orders.push(Command::Stance { ids: vec![id], stance });
    }

    pub fn unload(&mut self, holder: Id, id: Id) {
        self.orders.push(Command::Unload { holder, ids: vec![id] });
    }

    pub fn destroy(&mut self, id: Id) {
        self.orders.push(Command::Delete(vec![id]));
    }
}
