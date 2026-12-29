//! How units decide by themselves: look for enemies, answer attacks, chase, flee, guard, heal and wander.
use crate::TURN_MS;
use crate::arms::{Form, Stance};
use crate::combat::Source;
use crate::fixed::{Fixed, PI, Vec2, sin_cos};
use crate::kind::{Classes, Shape};
use crate::motion::{Aim, News, Request};
use crate::obstacles::Id;
use crate::work::{Next, Order, SECOND, Stage, Task};
use crate::world::{Event, GAIA, Object, World};
use std::sync::Arc;

/// Idle units farther away than this from the place they should hold go back.
const HOLD_RADIUS: Fixed = Fixed::int(10);
const CHEER_RADIUS: Fixed = Fixed::int(30);
const CHEER_TIME: u64 = 2_800_000;

impl Stance {
    pub fn seeks_enemies(self) -> bool {
        matches!(self, Self::Violent | Self::Aggressive | Self::Defensive | Self::Standground)
    }

    /// Answers attacks even if the player has given another order.
    fn always_answers(self) -> bool {
        self == Self::Violent
    }

    fn flees(self) -> bool {
        matches!(self, Self::Passive | Self::Skittish)
    }

    fn chases(self) -> bool {
        matches!(self, Self::Violent | Self::Aggressive)
    }

    fn holds(self) -> bool {
        matches!(self, Self::Defensive | Self::PassiveDefensive)
    }
}

/// Go somewhere and fight on the way.
#[derive(Clone, Debug, PartialEq, serde::Serialize, serde::Deserialize)]
pub struct Route {
    pub place: Vec2,
    pub capture: bool,
    /// Only attack these, never attack those.
    pub only: Option<Arc<Classes>>,
    pub except: Option<Arc<Classes>>,
    /// Enemies that are left to others.
    pub veto: Arc<[Id]>,
}

impl Route {
    /// Fight everybody on the way to a place.
    pub fn to(place: Vec2) -> Self {
        Self { place, capture: false, only: None, except: None, veto: Arc::default() }
    }
}

impl Object {
    pub fn is_animal(&self) -> bool {
        self.kind.arms.behaviour.as_ref().is_some_and(|b| b.roaming.is_some())
    }

    pub fn is_dangerous_animal(&self) -> bool {
        self.is_animal() && self.fight.stance.seeks_enemies() && !self.kind.arms.attacks.is_empty()
    }

    /// Whether others attack it by themselves; harmless animals are left alone.
    pub fn is_threat(&self) -> bool {
        self.owner != GAIA || self.kind.arms.behaviour.is_some() && (!self.is_animal() || self.is_dangerous_animal())
    }
}

impl World {
    pub fn is_healer(&self, id: Id) -> bool {
        self.object(id).is_some_and(|o| o.kind.arms.healer.is_some())
    }

    pub fn can_move(&self, id: Id) -> bool {
        self.object(id).is_some_and(|o| o.inside.is_none() && o.turret.is_none()) && self.body(id).is_some_and(|b| b.mover.is_some())
    }

    /// The object that a unit is attacking at the moment.
    pub fn current_target(&self, id: Id) -> Option<Id> {
        match self.object(id)?.orders.list.front()?.task {
            Task::Attack { target, .. } => Some(target),
            _ => None,
        }
    }

    pub fn is_fleeing(&self, id: Id) -> bool {
        self.object(id).and_then(|o| o.orders.list.front()).is_some_and(|o| matches!(o.task, Task::Flee { .. }))
    }

    fn add_order(&mut self, id: Id, task: Task) {
        self.order(id, Order { task, forced: false }, false, true);
    }

    pub(crate) fn attack_order(&self, target: Id, capture: bool, forced: bool) -> Order {
        let last = self.body(target).map_or(Vec2::ZERO, |b| b.position);
        Order { task: Task::Attack { target, capture, form: None, hunting: false, last }, forced }
    }

    fn vision(&self, id: Id) -> Fixed {
        self.object(id).map_or(Fixed::ZERO, |o| o.kind.vision)
    }

    // Looking around

    /// Distances in which a unit reacts, depending on its stance and the range of what it does.
    fn attention(&self, id: Id, ranges: (Fixed, Fixed)) -> (Fixed, Fixed) {
        let (vision, stance) = (self.vision(id), self.object(id).map_or(Stance::None, |o| o.fight.stance));
        if stance == Stance::Standground {
            (ranges.0, ranges.1.min(vision))
        } else if stance.chases() {
            (Fixed::ZERO, vision)
        } else if stance.holds() {
            (Fixed::ZERO, (ranges.1 + vision / 2).min(vision))
        } else {
            (Fixed::ZERO, Fixed::ZERO)
        }
    }

    /// Whether a target is close enough to the place a defensive unit holds.
    fn in_zone(&self, id: Id, target: Id, range: Fixed) -> bool {
        let (Some(object), Some(at)) = (self.object(id), self.place_in_world(target)) else { return false };
        object.fight.held.is_none_or(|held| (at - held).length() < self.vision(id) / 2 + range)
    }

    fn in_vision(&self, id: Id, target: Id) -> bool {
        self.place_in_world(id).zip(self.place_in_world(target)).is_some_and(|(a, b)| (a - b).length() < self.vision(id))
    }

    /// The enemy a unit would attack now by itself.
    pub(crate) fn find_enemy(&self, id: Id, route: Option<&Route>) -> Option<Id> {
        let object = self.object(id)?;
        let stance = object.fight.stance;
        if !stance.seeks_enemies() {
            return None;
        }
        let place = self.place_in_world(id)?;
        let (near, far) = self.attention(id, self.attack_ranges(id)?);
        if !self.enemies_around(object.owner, place, far) {
            return None;
        }
        let owner = object.owner;
        let mut best: Option<((usize, i64, Id), Id)> = None;
        self.each_near(place, far, |other, square| {
            if !self.is_enemy(owner, other.owner) || !other.is_threat() || square < i64::from(near.0) * i64::from(near.0) || !self.can_attack(id, other.id, None) {
                return;
            }
            let fits = |classes: &Option<Arc<Classes>>| classes.as_ref().map(|c| c.matches(&other.kind.classes));
            if route.is_some_and(|r| fits(&r.only) == Some(false) || fits(&r.except) == Some(true) || r.veto.contains(&other.id)) || !self.sees(owner, other.id) {
                return;
            }
            let rank = (self.preference(id, other.id).unwrap_or(usize::MAX), square, other.id);
            if best.as_ref().is_some_and(|(b, _)| *b <= rank) {
                return;
            }
            if route.is_none() && stance.holds() {
                let range = self.best_form(id, other.id, true).and_then(|f| object.kind.arms.attack(f)).map_or(Fixed::ZERO, |a| a.max);
                if !self.in_zone(id, other.id, range) || !self.in_vision(id, other.id) {
                    return;
                }
            }
            best = Some((rank, other.id));
        });
        best.map(|b| b.1)
    }

    /// Animals that run away from everybody see others from afar.
    fn find_danger(&self, id: Id) -> Option<Id> {
        let object = self.object(id)?;
        let place = self.place_in_world(id)?;
        if object.fight.stance != Stance::Skittish || !self.enemies_around(object.owner, place, self.vision(id)) {
            return None;
        }
        self.near(place, self.vision(id), |o| o.id != id && o.owner != GAIA && self.is_enemy(object.owner, o.owner)).first().copied()
    }

    pub fn can_heal(&self, id: Id, target: Id) -> bool {
        let (Some(object), Some(patient)) = (self.object(id), self.object(target)) else { return false };
        let Some(healer) = &object.kind.arms.healer else { return false };
        id != target && patient.inside.is_none() && self.is_hurt(target) && !patient.kind.health.as_ref().is_some_and(|h| h.unhealable) && self.is_ally(object.owner, patient.owner) && healer.heals.matches(&patient.kind.classes) && !healer.ignores.matches(&patient.kind.classes)
    }

    pub(crate) fn find_patient(&self, id: Id) -> Option<Id> {
        let healer = self.object(id)?.kind.arms.healer.as_ref()?;
        let range = match self.attention(id, (Fixed::ZERO, healer.range)).1 {
            Fixed::ZERO => self.vision(id),
            range => range,
        };
        let mut best: Option<(i64, Id)> = None;
        self.each_near(self.place_in_world(id)?, range, |other, square| {
            if best.is_none_or(|b| (square, other.id) < b) && self.can_heal(id, other.id) {
                best = Some((square, other.id));
            }
        });
        best.map(|b| b.1)
    }

    /// Whether looking for a target makes sense for this object at the moment.
    fn is_attentive(&self, id: Id) -> bool {
        self.object(id).is_some_and(|o| o.inside.is_none() && o.formation.is_none() && o.kind.arms.behaviour.is_some() && (o.orders.list.is_empty() || matches!(o.orders.list.front().unwrap().task, Task::Guard(_))))
    }

    /// What everybody without orders would like to do; can be calculated for many units at the same time.
    pub(crate) fn wish(&self, id: Id) -> Option<Task> {
        if !self.is_attentive(id) {
            return None;
        }
        if self.is_healer(id) && let Some(target) = self.find_patient(id) {
            return Some(Task::Heal(target));
        }
        if let Some(target) = self.find_enemy(id, None) {
            return Some(self.attack_order(target, false, false).task);
        }
        self.find_danger(id).map(|target| self.flee_from(id, target))
    }

    fn flee_from(&self, id: Id, target: Id) -> Task {
        let apart = self.body(id).zip(self.body(target)).map_or(Fixed::ZERO, |(a, b)| (a.position - b.position).length());
        Task::Flee { target, distance: apart + self.object(id).and_then(|o| o.kind.arms.behaviour.as_ref()).map_or(Fixed::ZERO, |b| b.flee_distance) }
    }

    // Answering attacks

    /// Attack one of these or run away, as the stance says. True if something new has begun.
    pub(crate) fn respond(&mut self, id: Id, target: Id) -> bool {
        let Some(object) = self.object(id) else { return false };
        let stance = object.fight.stance;
        if stance.flees() {
            if !self.can_move(id) {
                return false;
            }
            if self.is_fleeing(id) {
                self.leave_work(id);
                self.object_mut(id).unwrap().orders.list.pop_front();
            }
            let task = self.flee_from(id, target);
            self.add_order(id, task);
            return true;
        }
        if !(stance.seeks_enemies() || stance.holds()) || !self.can_attack(id, target, None) {
            return false;
        }
        if stance.holds() {
            let range = self.best_form(id, target, true).and_then(|f| self.object(id)?.kind.arms.attack(f)).map_or(Fixed::ZERO, |a| a.max);
            if !self.in_zone(id, target, range) || !self.in_vision(id, target) {
                return false;
            }
        }
        if self.current_target(id) == Some(target) {
            return true;
        }
        let order = self.attack_order(target, false, false);
        self.order(id, order, false, true);
        true
    }

    /// Somebody was hit and may want to do something about it, and so may the guards.
    pub(crate) fn was_attacked(&mut self, id: Id, source: Source) {
        let attacker = source.attacker;
        let Some(object) = self.object(id) else { return };
        for guard in object.fight.guarded_by.clone() {
            self.protect(guard, id, attacker);
        }
        let Some(object) = self.object(id).filter(|o| o.kind.arms.behaviour.is_some() && o.inside.is_none()) else { return };
        if self.object(attacker).is_none() || !self.is_enemy(object.owner, source.owner) {
            return;
        }
        let stance = object.fight.stance;
        let free = |forced: bool| stance.always_answers() || !forced;
        let answers = match object.orders.list.front() {
            None => true,
            Some(order) => match (&order.task, object.orders.stage) {
                (Task::Pack | Task::Unpack | Task::Form { .. } | Task::Trade { .. }, _) => false,
                (Task::Flee { target, .. }, _) => attacker != *target && self.apart(id, attacker) <= self.apart(id, *target) && free(order.forced),
                // Whoever fights already only turns around for somebody else while capturing.
                (Task::Attack { target, form, .. }, Stage::Striking { .. }) => *form == Some(Form::Capture) && free(order.forced) && *target != attacker && self.best_form(id, attacker, true) != Some(Form::Capture),
                (Task::Attack { .. }, _) => source.form == Some(Form::Melee) && free(order.forced),
                _ => free(order.forced),
            },
        };
        if answers {
            self.respond(id, attacker);
        }
    }

    /// A guarded object is attacked.
    fn protect(&mut self, id: Id, guarded: Id, attacker: Id) {
        let Some(object) = self.object(id).filter(|o| o.inside.is_none()) else { return };
        for order in &object.orders.list {
            if matches!(order.task, Task::Guard(_)) {
                break;
            }
            if order.forced {
                return;
            }
        }
        let busy = match object.orders.list.front().map(|o| &o.task) {
            Some(Task::Attack { target, .. }) => *target == attacker || self.can_attack(id, attacker, None),
            Some(Task::WalkAndFight(_)) => self.can_attack(id, attacker, None),
            _ => false,
        };
        if busy {
            return;
        }
        let support = object.kind.is(self.words.support) && self.is_hurt(guarded);
        let shoots = self.object(attacker).is_some_and(|a| a.kind.arms.arrows.is_some());
        if support && self.can_heal(id, guarded) {
            self.add_order(id, Task::Heal(guarded));
        } else if (support || shoots) && self.can_repair(id, guarded) {
            self.add_order(id, Task::Repair { target: guarded, go_on: false });
        } else if !support && let Some(place) = self.place_in_world(attacker) {
            if self.is_hidden(object.owner, attacker) {
                // Look for whoever it was, instead of any search before.
                if matches!(object.orders.list.front().map(|o| &o.task), Some(Task::WalkAndFight(_))) {
                    self.leave_work(id);
                    self.object_mut(id).unwrap().orders.list.pop_front();
                }
                self.add_order(id, Task::WalkAndFight(Route::to(place)));
            } else {
                let order = self.attack_order(attacker, false, false);
                self.order(id, order, false, true);
            }
        }
    }

    // Without orders

    pub(crate) fn idle(&mut self, id: Id, wish: Option<Task>) {
        let Some(object) = self.object(id) else { return };
        if object.inside.is_some() || object.kind.arms.behaviour.is_none() {
            return;
        }
        if let Some(guarded) = object.fight.guards {
            if self.object(guarded).is_some() {
                self.add_order(id, Task::Guard(guarded));
                return;
            }
            self.stop_guarding(id);
        }
        if let Some(task) = wish {
            let still = match task {
                Task::Attack { target, .. } => self.can_attack(id, target, None),
                Task::Heal(target) => self.can_heal(id, target),
                _ => self.can_move(id),
            };
            if still {
                // Animals feel at home wherever they are.
                self.add_order(id, task);
                return;
            }
        }
        let object = self.object(id).unwrap();
        let (stance, held, animal) = (object.fight.stance, object.fight.held, object.is_animal());
        if object.leader.is_none() && self.time - object.fight.idle_since <= u64::from(TURN_MS) * 1000 && stance.holds() && let (Some(held), Some(place)) = (held, self.place_in_world(id)) && (place - held).length() > HOLD_RADIUS && self.can_move(id) {
            self.add_order(id, Task::Walk(held));
            return;
        }
        if animal && self.can_move(id) {
            self.wander(id);
        }
    }

    /// Animals walk around a little and feed in between.
    fn wander(&mut self, id: Id) {
        let object = self.object(id).unwrap();
        let Some(roaming) = object.kind.arms.behaviour.as_ref().and_then(|b| b.roaming.clone()) else { return };
        let (time, fight) = (self.time, object.fight.clone());
        let body = self.body(id).unwrap();
        let arrived = body.mover.as_ref().is_some_and(|m| m.request.is_none() || matches!(m.news, Some(News::Arrived | News::Failed)));
        if time < fight.roams_until && !(fight.roams && arrived) {
            return;
        }
        let (mut roams, mut until, mut turn) = (fight.roams, fight.roams_until, fight.roam_turn);
        if time >= until {
            roams = !roams;
            let (from, to) = if roams { roaming.walk } else { roaming.feed };
            until = time + u64::from(self.random.whole(from, to)) * 1000;
        }
        if roams {
            // Turn a bit to one side every time, sometimes change the side.
            let side = PI / 6;
            if turn == Fixed::ZERO || self.random.chance(Fixed::fraction(1, 6)) {
                turn = if self.random.chance(Fixed::ONE / 2) { side } else { -side };
            }
            let body = self.body(id).unwrap();
            let (from, angle) = (body.position, body.angle + self.random.between(turn / 2, turn * 3 / 2));
            let (sin, cos) = sin_cos(angle);
            let far = roaming.distance * self.random.between(Fixed::ONE / 2, Fixed::ONE * 3 / 2);
            let to = from + Vec2::new(sin * far, cos * far);
            self.body_mut(id).unwrap().go(Request { aim: Aim::Place(to), min: Fixed::ZERO, max: Some(Fixed::int(2)) });
        } else {
            self.body_mut(id).unwrap().stop();
        }
        let fight = &mut self.object_mut(id).unwrap().fight;
        (fight.roams, fight.roams_until, fight.roam_turn) = (roams, until, turn);
    }

    pub(crate) fn go_back(&mut self, id: Id) {
        let Some(object) = self.object(id) else { return };
        if object.fight.stance.holds() && let Some(held) = object.fight.held && self.can_move(id) {
            self.order(id, Order { task: Task::Walk(held), forced: false }, true, false);
        }
    }

    pub(crate) fn hold(&mut self, id: Id, place: Vec2) {
        if let Some(object) = self.object_mut(id) {
            object.fight.held = Some(place);
        }
    }

    pub fn set_stance_of(&mut self, id: Id, stance: Stance) {
        let place = self.place_in_world(id);
        if let Some(object) = self.object_mut(id).filter(|o| o.kind.arms.behaviour.is_some() && o.turret.is_none()) {
            object.fight.stance = stance;
            object.fight.held = place.or(object.fight.held);
        }
    }

    pub(crate) fn run(&mut self, id: Id, runs: bool) {
        if let Some(mover) = self.body_mut(id).and_then(|b| b.mover.as_mut()) {
            mover.multiplier = if runs { mover.run_multiplier } else { Fixed::ONE };
        }
    }

    // Attacking

    fn gives_up(&self, id: Id, target: Id, forced: bool, range: Fixed) -> bool {
        let object = self.object(id).unwrap();
        if self.is_hidden(object.owner, target) {
            return true;
        }
        if forced || self.threatens_guarded(id, target) {
            return false;
        }
        let stance = object.fight.stance;
        stance.holds() && !self.in_zone(id, target, range) || stance != Stance::Violent && !self.in_vision(id, target)
    }

    /// Whether the target could attack whom this unit guards.
    fn threatens_guarded(&self, id: Id, target: Id) -> bool {
        let Some(guarded) = self.object(id).and_then(|o| o.fight.guards) else { return false };
        self.object(target).is_some_and(|t| t.kind.arms.attacks.iter().any(|a| self.attack_reaches(target, guarded, a.form)))
    }

    fn chases(&self, id: Id, target: Id, forced: bool) -> bool {
        self.can_move(id) && (forced || self.object(id).unwrap().fight.stance.chases() || self.threatens_guarded(id, target))
    }

    /// The current order without its details.
    fn attack_task(&mut self, id: Id) -> Option<(&mut Option<Form>, &mut Vec2)> {
        match &mut self.object_mut(id)?.orders.list.front_mut()?.task {
            Task::Attack { form, last, .. } => Some((form, last)),
            _ => None,
        }
    }

    fn remember_place(&mut self, id: Id, target: Id) {
        let Some(place) = self.body(target).map(|b| b.position) else { return };
        if let Some((_, last)) = self.attack_task(id) {
            *last = place;
        }
        // Hunters come back to where the animal was if they lose it.
        if let Some(Task::Gather { target: prey, last, .. }) = self.object_mut(id).and_then(|o| o.orders.list.get_mut(1)).map(|o| &mut o.task) && *prey == target {
            *last = place;
        }
    }

    fn approach(&mut self, id: Id, target: Id, form: Form) -> bool {
        let Some((min, max)) = self.attack_distance(id, target, form).filter(|_| self.can_move(id) && !self.is_hidden(self.object(id).unwrap().owner, target)) else { return false };
        self.body_mut(id).unwrap().go(Request { aim: Aim::Object(target), min, max: Some(max) });
        true
    }

    pub(crate) fn attack(&mut self, id: Id, order: &Order, stage: Stage, news: Option<News>) -> Next {
        let Task::Attack { target, capture, form, hunting, last } = order.task else { return Next::Wait };
        let time = self.time;
        match stage {
            Stage::Tracking { mut check, chasing } => {
                let form = form.unwrap_or(Form::Melee);
                if self.object(target).is_none() || !self.can_attack(id, target, Some(form)) {
                    return self.next_target(id, false);
                }
                if time >= check {
                    let range = self.object(id).and_then(|o| o.kind.arms.attack(form)).map_or(Fixed::ZERO, |a| a.max);
                    if self.gives_up(id, target, order.forced, range) {
                        self.finish(id);
                        self.go_back(id);
                        return Next::Again;
                    }
                    self.remember_place(id, target);
                    check = time + SECOND;
                    if chasing {
                        self.run(id, self.is_fleeing(target));
                    }
                    self.stage(id, Stage::Tracking { check, chasing });
                }
                if self.attack_reaches(id, target, form) {
                    if self.object(id).unwrap().kind.arms.pack.as_ref().is_some_and(|p| p.is_packed) {
                        self.order(id, Order { task: Task::Unpack, forced: true }, false, true);
                        return Next::Again;
                    }
                    return self.start_striking(id, target, form);
                }
                match news {
                    Some(News::Failed) if self.object(id).unwrap().orders.list.len() > 1 => {
                        self.finish(id);
                        Next::Again
                    }
                    Some(News::Failed) if !order.forced => self.next_target(id, false),
                    Some(News::Failed) => {
                        // Nobody gets there: at least go where the target was last seen.
                        self.finish(id);
                        self.order(id, Order { task: Task::WalkAndFight(Route { capture, ..Route::to(last) }), forced: false }, true, false);
                        Next::Again
                    }
                    Some(News::Arrived) if !self.approach(id, target, form) => {
                        self.finish(id);
                        Next::Again
                    }
                    _ => Next::Wait,
                }
            }
            Stage::Striking { mut next, mut check } => {
                let form = form.unwrap_or(Form::Melee);
                let every = |world: &World| world.object(id).and_then(|o| o.kind.arms.attack(form)).map_or(SECOND, |a| u64::from(a.repeat) * 1000);
                loop {
                    if !self.can_attack(id, target, Some(form)) {
                        let fell = form != Form::Slaughter && self.object(target).is_none();
                        return self.next_target(id, fell);
                    }
                    if check.min(next) > time {
                        break;
                    }
                    let repeat = every(self);
                    if next <= time {
                        self.face(id, target);
                        self.object_mut(id).unwrap().fight.last_strike = Some(next);
                        if self.object(id).unwrap().kind.arms.arrows.is_none() {
                            self.strike(id, target, form);
                        }
                        // The unit may have died by its own strike or changed its plans.
                        let unchanged = self.object(id).is_some_and(|o| o.orders.list.front() == Some(order) && matches!(o.orders.stage, Stage::Striking { .. }));
                        if !unchanged {
                            return Next::Again;
                        }
                        if self.can_attack(id, target, Some(form)) && self.attack_reaches(id, target, form) && self.preference(id, target).is_none() && !order.forced && form != Form::Slaughter {
                            // Look whether there is something better by now.
                            return self.next_target(id, false);
                        }
                        next += repeat;
                    } else {
                        check += repeat / repeat.div_ceil(SECOND).max(1);
                    }
                    if self.can_attack(id, target, Some(form)) && !self.attack_reaches(id, target, form) {
                        if !self.chases(id, target, order.forced) {
                            return self.next_target(id, false);
                        }
                        // Catapults have to be packed before they can follow, and unpacked again afterwards.
                        if self.must_pack(id) {
                            return Next::Again;
                        }
                        if !self.approach(id, target, form) {
                            self.finish(id);
                            return Next::Again;
                        }
                        self.run(id, self.is_fleeing(target));
                        self.stage(id, Stage::Tracking { check: time + SECOND, chasing: true });
                        return Next::Wait;
                    }
                }
                self.stage(id, Stage::Striking { next, check });
                Next::Wait
            }
            _ => {
                let Some(form) = self.best_form(id, target, capture).filter(|_| self.object(id).is_some_and(|o| o.inside.is_none())) else {
                    self.finish(id);
                    return Next::Again;
                };
                *self.attack_task(id).unwrap().0 = Some(form);
                self.remember_place(id, target);
                let object = self.object(id).unwrap();
                let (pack, stays) = (object.kind.arms.pack.clone(), object.fight.stance == Stance::Standground && !order.forced && !hunting);
                if self.attack_reaches(id, target, form) {
                    if pack.is_some_and(|p| p.is_packed) {
                        self.order(id, Order { task: Task::Unpack, forced: true }, false, true);
                        return Next::Again;
                    }
                    return self.start_striking(id, target, form);
                }
                if stays || !self.can_move(id) {
                    self.finish(id);
                    return Next::Again;
                }
                if self.must_pack(id) {
                    return Next::Again;
                }
                if !self.approach(id, target, form) {
                    self.finish(id);
                    return Next::Again;
                }
                self.stage(id, Stage::Tracking { check: time + SECOND, chasing: false });
                Next::Wait
            }
        }
    }

    fn start_striking(&mut self, id: Id, target: Id, form: Form) -> Next {
        let object = self.object(id).unwrap();
        let attack = object.kind.arms.attack(form).unwrap();
        let (prepare, repeat) = (u64::from(attack.prepare) * 1000, u64::from(attack.repeat) * 1000);
        // Changing the target does not make anybody faster.
        let next = (self.time + prepare).max(object.fight.last_strike.map_or(0, |l| l + repeat));
        // Whether the target is still close enough is checked between two strikes. When somebody has to wait longer for
        // the first one the checks move with it, or those who chase would never get to strike.
        let wait = next - self.time;
        let every = (repeat / repeat.div_ceil(SECOND).max(1)).max(2);
        let mut check = prepare + (wait - prepare) % (every / 2);
        if (wait - check).is_multiple_of(every) {
            check += every / 2;
        }
        let body = self.body_mut(id).unwrap();
        body.stop();
        self.face(id, target);
        self.stage(id, Stage::Striking { next, check: self.time + check });
        Next::Wait
    }

    /// The target is gone: go on with other orders or find somebody else.
    fn next_target(&mut self, id: Id, won: bool) -> Next {
        let marching = |world: &World| match world.object(id).and_then(|o| o.orders.list.front()).map(|o| &o.task) {
            Some(Task::WalkAndFight(route) | Task::Patrol(route)) => Some(route.clone()),
            _ => None,
        };
        if self.finish(id) {
            if let Some(route) = marching(self) {
                self.engage(id, &route);
            }
            return Next::Again;
        }
        if let Some(target) = self.find_enemy(id, None) {
            let order = self.attack_order(target, false, false);
            self.order(id, order, false, true);
            return Next::Again;
        }
        self.go_back(id);
        if won && let Some(place) = self.place_in_world(id) && self.object(id).is_some_and(|o| !o.is_animal()) {
            let (owner, until) = (self.object(id).unwrap().owner, self.time + CHEER_TIME);
            for other in self.near(place, CHEER_RADIUS, |o| o.owner == owner && o.orders.list.is_empty() && !o.is_animal() && o.kind.arms.behaviour.is_some()) {
                self.object_mut(other).unwrap().fight.cheers_until = until;
            }
        }
        Next::Again
    }

    /// Attack somebody on the way; false if nobody is there.
    fn engage(&mut self, id: Id, route: &Route) -> bool {
        if let Some(target) = self.find_enemy(id, Some(route)) {
            let order = self.attack_order(target, route.capture, false);
            self.order(id, order, false, true);
            return true;
        }
        if self.is_healer(id) && let Some(target) = self.find_patient(id) {
            self.add_order(id, Task::Heal(target));
            return true;
        }
        false
    }

    fn must_pack(&mut self, id: Id) -> bool {
        let unpacked = self.object(id).unwrap().kind.arms.pack.as_ref().is_some_and(|p| !p.is_packed);
        if unpacked {
            self.order(id, Order { task: Task::Pack, forced: true }, false, true);
        }
        unpacked
    }

    pub(crate) fn march(&mut self, id: Id, order: &Order, stage: Stage, news: Option<News>) -> Next {
        let (route, patrols) = match &order.task {
            Task::WalkAndFight(route) => (route, false),
            Task::Patrol(route) => (route, true),
            _ => return Next::Wait,
        };
        let time = self.time;
        match stage {
            Stage::Waiting(until) => {
                // Survey the area at a waypoint.
                if self.engage(id, route) {
                    return Next::Again;
                }
                if time >= until {
                    self.finish(id);
                    return Next::Again;
                }
                Next::Wait
            }
            Stage::Tracking { check, .. } => {
                if time >= check {
                    if self.engage(id, route) {
                        return Next::Again;
                    }
                    self.stage(id, Stage::Tracking { check: time + SECOND, chasing: false });
                }
                let place = self.body(id).unwrap().position;
                let close = matches!(news, Some(News::Obstructed | News::VeryObstructed)) && (place - route.place).length() <= Fixed::int(12);
                if !(close || matches!(news, Some(News::Arrived | News::Failed))) {
                    return Next::Wait;
                }
                if patrols {
                    let object = self.object_mut(id).unwrap();
                    let wait = object.kind.arms.behaviour.as_ref().map_or(0, |b| u64::from(b.patrol_wait) * 1000);
                    if object.orders.list.len() == 1 {
                        // Go back to the start afterwards, and so on.
                        let start = object.orders.patrol_start.unwrap_or(place);
                        object.orders.list.push_back(Order { task: Task::Patrol(Route { place: start, ..route.clone() }), forced: true });
                    }
                    object.orders.list.push_back(order.clone());
                    self.body_mut(id).unwrap().stop();
                    self.stage(id, Stage::Waiting(time + wait));
                    return Next::Wait;
                }
                self.finish(id);
                Next::Again
            }
            _ => {
                if !self.can_move(id) {
                    self.finish(id);
                    return Next::Again;
                }
                if self.must_pack(id) {
                    return Next::Again;
                }
                self.hold(id, route.place);
                let place = self.body(id).unwrap().position;
                if patrols {
                    self.object_mut(id).unwrap().orders.patrol_start.get_or_insert(place);
                }
                self.go(id, Aim::Place(route.place), Fixed::ZERO);
                self.stage(id, Stage::Tracking { check: time, chasing: false });
                Next::Wait
            }
        }
    }

    // Fleeing

    pub(crate) fn flee(&mut self, id: Id, target: Id, distance: Fixed, stage: Stage, news: Option<News>) -> Next {
        if stage == Stage::New {
            if !self.can_move(id) || self.object(target).is_none() {
                self.finish(id);
                return Next::Again;
            }
            self.body_mut(id).unwrap().go(Request { aim: Aim::Object(target), min: distance, max: None });
            self.run(id, true);
            self.stage(id, Stage::Going);
            self.events.push(Event::Panics(id));
            return Next::Wait;
        }
        if matches!(news, Some(News::Arrived | News::Failed)) {
            self.finish(id);
            return Next::Again;
        }
        Next::Wait
    }

    // Guarding

    pub fn can_guard(&self, id: Id, target: Id) -> bool {
        let (Some(object), Some(other)) = (self.object(id), self.object(target)) else { return false };
        id != target && object.kind.arms.behaviour.as_ref().is_some_and(|b| b.can_guard) && other.kind.health.is_some() && self.is_mutual_ally(object.owner, other.owner)
    }

    fn guard_range(&self, target: Id) -> Fixed {
        let more = match self.footprint(target) {
            Some(Shape::Square(width, depth)) => Vec2::new(width, depth).length() * 2 / 3,
            Some(Shape::Circle(radius)) => radius * 3 / 2,
            None => Fixed::ZERO,
        };
        more + Fixed::int(8)
    }

    pub(crate) fn stop_guarding(&mut self, id: Id) {
        let Some(guarded) = self.object_mut(id).and_then(|o| o.fight.guards.take()) else { return };
        if let Some(object) = self.object_mut(guarded) {
            object.fight.guarded_by.retain(|g| *g != id);
        }
    }

    pub(crate) fn guard(&mut self, id: Id, target: Id, stage: Stage, news: Option<News>, wish: Option<Task>) -> Next {
        let time = self.time;
        if !self.can_guard(id, target) {
            self.stop_guarding(id);
            self.finish(id);
            return Next::Again;
        }
        let range = self.guard_range(target);
        let near = self.within(id, target, range);
        let escort = |world: &mut World| {
            world.go(id, Aim::Object(target), range);
            world.stage(id, Stage::Tracking { check: time, chasing: false });
        };
        match stage {
            Stage::Tracking { check, .. } => {
                if time >= check {
                    // Keep pace with whom is escorted.
                    let speed = self.body(target).and_then(|b| b.mover.as_ref()).map_or(Fixed::ZERO, |m| m.mean_speed);
                    let close = self.within(id, target, range * 3);
                    if let Some(mover) = self.body_mut(id).unwrap().mover.as_mut() {
                        mover.multiplier = if close && speed > Fixed::ZERO { (speed / mover.walk_speed).min(Fixed::ONE) } else { Fixed::ONE };
                    }
                    let place = self.body(target).unwrap().position;
                    self.hold(id, place);
                    self.stage(id, Stage::Tracking { check: time + SECOND, chasing: false });
                }
                if near || news == Some(News::Failed) {
                    self.body_mut(id).unwrap().stop();
                    self.run(id, false);
                    let place = self.body(id).unwrap().position;
                    self.hold(id, place);
                    self.stage(id, Stage::Waiting(time + SECOND));
                }
                Next::Wait
            }
            Stage::Waiting(until) => {
                if let Some(task @ Task::Attack { target: enemy, .. }) = wish && self.can_attack(id, enemy, None) {
                    self.add_order(id, task);
                    return Next::Again;
                }
                if time < until {
                    return Next::Wait;
                }
                if !near && self.can_move(id) {
                    escort(self);
                    return Next::Wait;
                }
                self.stage(id, Stage::Waiting(time + SECOND));
                if self.can_heal(id, target) {
                    self.add_order(id, Task::Heal(target));
                    return Next::Again;
                }
                if self.is_hurt(target) && self.can_repair(id, target) {
                    self.add_order(id, Task::Repair { target, go_on: false });
                    return Next::Again;
                }
                Next::Wait
            }
            _ => {
                if self.object(id).unwrap().fight.guards != Some(target) {
                    self.stop_guarding(id);
                    self.object_mut(id).unwrap().fight.guards = Some(target);
                    self.object_mut(target).unwrap().fight.guarded_by.push(id);
                }
                if near {
                    self.stage(id, Stage::Waiting(time + SECOND));
                } else if self.can_move(id) {
                    escort(self);
                } else {
                    self.finish(id);
                    return Next::Again;
                }
                Next::Wait
            }
        }
    }

    // Healing

    pub(crate) fn heal(&mut self, id: Id, target: Id, forced: bool, stage: Stage, news: Option<News>) -> Next {
        let time = self.time;
        let Some(healer) = self.object(id).and_then(|o| o.kind.arms.healer.clone()) else {
            self.finish(id);
            return Next::Again;
        };
        if !self.can_heal(id, target) {
            return self.next_patient(id);
        }
        let near = self.within(id, target, healer.range);
        match stage {
            Stage::Striking { mut next, .. } => {
                while next <= time {
                    if !near {
                        if self.chases(id, target, forced) {
                            self.go(id, Aim::Object(target), healer.range);
                            self.stage(id, Stage::Tracking { check: time + SECOND, chasing: true });
                            return Next::Wait;
                        }
                        return self.next_patient(id);
                    }
                    self.face(id, target);
                    let gained = self.mend(target, healer.health);
                    let patient = self.object(target).unwrap().kind.clone();
                    self.object_mut(id).unwrap().fight.last_heal = Some(next);
                    self.events.push(Event::Healed(id, target));
                    let most = patient.health.as_ref().map_or(Fixed::ONE, |h| h.max);
                    self.learn_from(id, Fixed::int(patient.experience.floor()).mul_div(gained, most));
                    if !self.is_hurt(target) {
                        return self.next_patient(id);
                    }
                    next += u64::from(healer.interval) * 1000;
                }
                self.stage(id, Stage::Striking { next, check: 0 });
                Next::Wait
            }
            _ if near => {
                self.body_mut(id).unwrap().stop();
                self.face(id, target);
                let ready = self.object(id).unwrap().fight.last_heal.map_or(0, |l| l + u64::from(healer.interval) * 1000);
                self.stage(id, Stage::Striking { next: (time + SECOND).max(ready), check: 0 });
                Next::Wait
            }
            Stage::Tracking { check, chasing } => {
                if news == Some(News::Failed) || time >= check && self.gives_up(id, target, forced, healer.range) {
                    return self.next_patient(id);
                }
                if time >= check {
                    self.stage(id, Stage::Tracking { check: time + SECOND, chasing });
                }
                Next::Wait
            }
            _ => {
                if !self.can_move(id) || self.object(id).unwrap().fight.stance == Stance::Standground && !forced {
                    self.finish(id);
                    return Next::Again;
                }
                self.go(id, Aim::Object(target), healer.range);
                self.stage(id, Stage::Tracking { check: time + SECOND, chasing: false });
                Next::Wait
            }
        }
    }

    fn next_patient(&mut self, id: Id) -> Next {
        if self.finish(id) {
            return Next::Again;
        }
        if let Some(target) = self.find_patient(id) {
            self.add_order(id, Task::Heal(target));
        } else {
            self.go_back(id);
        }
        Next::Again
    }
}
