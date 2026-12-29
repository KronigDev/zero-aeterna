//! Fighting: who can attack whom, hits, projectiles, lasting damage, capturing, death and experience.
use crate::TURN_MS;
use crate::arms::{Attack, Effect, Form, Splash, Stance};
use crate::fixed::{Fixed, Vec2};
use crate::kind::{Kind, Shape};
use crate::motion::{Outline, distance};
use crate::obstacles::Id;
use crate::statistics::Deed;
use crate::work::Stage;
use crate::world::{Event, GAIA, World};
use std::sync::Arc;

/// Arrows of a building are spread over this many rounds.
const ROUNDS: u32 = 20;
/// Missed arrows can still hit somebody this close.
const STRAY_RADIUS: Fixed = Fixed::int(2);
/// Rank of targets without preference for buildings.
const NO_PREFERENCE: usize = 49;

/// Lasting damage that is at work.
#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Burning {
    pub name: crate::kind::Word,
    damage: crate::arms::Damage,
    interval: u64,
    next: u64,
    /// Remaining hits.
    left: u32,
    source: Source,
}

/// Arrows of buildings.
#[derive(Clone, Debug, Default, serde::Serialize, serde::Deserialize)]
pub struct Volley {
    round: u32,
    left: i32,
    /// Time of the next round, zero while there is no target.
    next: u64,
    /// Targets chosen by the player.
    pub focus: Vec<Id>,
}

/// Everything about an object that has to do with fighting.
#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Fight {
    pub stance: Stance,
    /// The stance from before somebody went up on a wall, where everybody stands their ground.
    pub former_stance: Option<Stance>,
    /// Place to return to.
    pub held: Option<Vec2>,
    pub last_strike: Option<u64>,
    pub last_heal: Option<u64>,
    pub experience: Fixed,
    pub guards: Option<Id>,
    pub guarded_by: Vec<Id>,
    pub volley: Volley,
    pub burning: Vec<Burning>,
    /// Capture points of every player, empty if it cannot be captured.
    pub points: Vec<Fixed>,
    pub idle_since: u64,
    pub cheers_until: u64,
    /// Whether animals walk or feed, until when, and the direction in which they turn.
    pub roams: bool,
    pub roams_until: u64,
    pub roam_turn: Fixed,
}

impl Fight {
    pub fn new(kind: &Kind, owner: u8, players: usize, time: u64) -> Self {
        let points = kind.capture.as_ref().map(|c| (0..players).map(|p| if p == owner as usize { c.points } else { Fixed::ZERO }).collect());
        Self {
            stance: kind.arms.behaviour.as_ref().map_or(Stance::None, |b| b.stance),
            former_stance: None,
            held: None,
            last_strike: None,
            last_heal: None,
            experience: Fixed::ZERO,
            guards: None,
            guarded_by: Vec::new(),
            volley: Volley::default(),
            burning: Vec::new(),
            points: points.unwrap_or_default(),
            idle_since: time,
            cheers_until: 0,
            roams: false,
            roams_until: 0,
            roam_turn: Fixed::ZERO,
        }
    }
}

/// Who did it.
#[derive(Clone, Copy, Debug, PartialEq, serde::Serialize, serde::Deserialize)]
pub struct Source {
    pub attacker: Id,
    pub owner: u8,
    pub form: Option<Form>,
}

/// An arrow or stone in the air.
#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Shot {
    /// Values of the shooter when it was fired.
    #[serde(with = "crate::save::kind")]
    pub kind: Arc<Kind>,
    pub source: Source,
    pub target: Id,
    pub from: Vec2,
    pub from_height: Fixed,
    pub to: Vec2,
    pub to_height: Fixed,
    pub fired: u64,
    pub hits: u64,
}

impl Shot {
    pub fn attack(&self) -> &Attack {
        self.source.form.and_then(|f| self.kind.arms.attack(f)).expect("only attacks shoot")
    }
}

/// Share of the damage that is left with this much resistance: every point takes away a tenth.
fn remaining(resistance: Fixed) -> Fixed {
    const TENTH_LESS: u64 = 3_865_470_566;
    const TENTH_MORE: u64 = 4_772_185_884;
    /// 0.9 to the power of 1/2, 1/4, 1/8 and so on.
    const ROOTS: [u64; 16] = [4_074_563_739, 4_183_314_237, 4_238_773_152, 4_266_777_714, 4_280_849_302, 4_287_902_488, 4_291_433_438, 4_293_200_004, 4_294_083_559, 4_294_525_405, 4_294_746_345, 4_294_856_819, 4_294_912_057, 4_294_939_676, 4_294_953_486, 4_294_960_391];
    let whole = resistance.floor().clamp(-20, 200);
    let step = if whole < 0 { TENTH_MORE } else { TENTH_LESS };
    let mut value = (0..whole.unsigned_abs()).fold(1u64 << 32, |v, _| ((u128::from(v) * u128::from(step)) >> 32) as u64);
    for (bit, root) in ROOTS.iter().enumerate() {
        if resistance.0 & (1 << (15 - bit)) != 0 {
            value = ((u128::from(value) * u128::from(*root)) >> 32) as u64;
        }
    }
    Fixed((value >> 16) as i32)
}

/// Seconds until something with this speed meets the moving target.
fn time_to_meet(way: Vec2, speed: Fixed, velocity: Vec2) -> Option<Fixed> {
    let dot = |a: Vec2, b: Vec2| i128::from(a.x.0) * i128::from(b.x.0) + i128::from(a.z.0) * i128::from(b.z.0);
    let a = dot(velocity, velocity) - i128::from(speed.0) * i128::from(speed.0);
    let (b, c) = (dot(way, velocity), dot(way, way));
    if c == 0 {
        return Some(Fixed::ZERO);
    }
    let inner = b * b - a * c;
    if a < 0 || b < 0 && inner >= 0 {
        let below = inner.unsigned_abs().isqrt() as i128 - b;
        return (below > 0).then(|| Fixed(((c << 16) / below).min(i128::from(i32::MAX)) as i32));
    }
    None
}

impl World {
    // Who can attack whom

    /// Whether something of this kind can be fought at all.
    fn is_target(&self, id: Id, target: Id) -> bool {
        id != target && self.object(id).is_some_and(|o| o.inside.is_none()) && self.object(target).is_some_and(|t| t.inside.is_none() && t.kind.arms.resistance.is_some())
    }

    /// How far above the ground, only for people on walls and the like.
    pub fn lifted(&self, id: Id) -> Fixed {
        self.object(id).and_then(|o| o.turret).and_then(|(holder, point)| self.object(holder)?.kind.arms.turrets.get(point).map(|t| t.place[1])).unwrap_or(Fixed::ZERO)
    }

    pub fn can_attack(&self, id: Id, target: Id, form: Option<Form>) -> bool {
        if !self.is_target(id, target) {
            return false;
        }
        let (object, victim) = (self.object(id).unwrap(), self.object(target).unwrap());
        let alive = victim.health > Fixed::ZERO && victim.kind.health.is_some();
        if form.is_none_or(|f| f == Form::Slaughter) && alive && victim.kind.is(self.words.domestic) && object.kind.arms.attack(Form::Slaughter).is_some() {
            return true;
        }
        let apart = Fixed((self.lifted(id) - self.lifted(target)).0.abs());
        object.kind.arms.attacks.iter().filter(|a| a.form != Form::Slaughter && form.is_none_or(|f| f == a.form)).any(|attack| {
            let possible = if attack.form == Form::Capture { self.can_capture(object.owner, target) } else { alive && self.is_enemy(object.owner, victim.owner) };
            possible && apart <= attack.max && !attack.restricted.matches(&victim.kind.classes)
        })
    }

    pub fn can_capture(&self, player: u8, target: Id) -> bool {
        self.object(target).is_some_and(|o| o.foundation.is_none() && o.fight.points.iter().enumerate().any(|(p, points)| *points > Fixed::ZERO && self.is_enemy(player, p as u8)))
    }

    /// The best way to attack something; `capture` prefers taking it over to destroying it.
    pub fn best_form(&self, id: Id, target: Id, capture: bool) -> Option<Form> {
        let (object, victim) = (self.object(id)?, self.object(target)?);
        if object.kind.arms.attack(Form::Slaughter).is_some() && victim.kind.is(self.words.domestic) {
            return Some(Form::Slaughter);
        }
        let forms: Vec<Form> = [Form::Melee, Form::Ranged, Form::Capture].into_iter().filter(|f| object.kind.arms.attack(*f).is_some()).collect();
        let rank = |form: Form| {
            let wanted = object.kind.arms.attack(form).unwrap().preferred.iter().any(|p| p.matches(&victim.kind.classes));
            let preference = if wanted { 2 } else { 0 } + usize::from(capture == (form == Form::Capture));
            forms.iter().position(|f| *f == form).unwrap() + if preference > 0 { preference + forms.len() } else { 0 }
        };
        forms.iter().copied().filter(|f| self.can_attack(id, target, Some(*f))).max_by_key(|f| rank(*f))
    }

    /// Rank of the target among the favourites of the attacker, zero is best.
    pub fn preference(&self, id: Id, target: Id) -> Option<usize> {
        let (object, victim) = (self.object(id)?, self.object(target)?);
        object.kind.arms.attacks.iter().filter(|a| a.form != Form::Slaughter).filter_map(|a| a.preferred.iter().position(|p| p.matches(&victim.kind.classes))).min()
    }

    /// Range including the advantage of a raised position; nothing if the target is too high up.
    fn reach(&self, id: Id, target: Id, attack: &Attack) -> Option<Fixed> {
        let above = self.lifted(id) - self.lifted(target) + attack.origin;
        if above < -(attack.max / 2) {
            return None;
        }
        let square = i64::from(attack.max.0) * i64::from(attack.max.0) + 2 * i64::from(above.0) * i64::from(attack.max.0);
        Some(Fixed(square.max(0).isqrt() as i32))
    }

    pub fn attack_reaches(&self, id: Id, target: Id, form: Form) -> bool {
        let Some(attack) = self.object(id).and_then(|o| o.kind.arms.attack(form)) else { return false };
        let (Some(reach), Some(apart)) = (self.reach(id, target, attack), self.apart(id, target)) else { return false };
        apart <= reach + Fixed(6) && apart >= attack.min - Fixed(6)
    }

    /// Distances to keep on the way to a target.
    pub(crate) fn attack_distance(&self, id: Id, target: Id, form: Form) -> Option<(Fixed, Fixed)> {
        let attack = self.object(id)?.kind.arms.attack(form)?;
        if form != Form::Ranged {
            return Some((attack.min, attack.max));
        }
        let reach = self.reach(id, target, attack)?;
        Some((attack.min, if reach > attack.max { (attack.max + reach) / 2 } else { reach }))
    }

    /// Smallest and largest range of all attacks.
    pub(crate) fn attack_ranges(&self, id: Id) -> Option<(Fixed, Fixed)> {
        let attacks = self.object(id)?.kind.arms.attacks.iter().filter(|a| a.form != Form::Slaughter);
        attacks.map(|a| (a.min, a.max)).reduce(|a, b| (a.0.min(b.0), a.1.max(b.1)))
    }

    // Hits

    /// Strike or shoot once.
    pub(crate) fn strike(&mut self, id: Id, target: Id, form: Form) {
        let (Some(object), Some(body), Some(aim)) = (self.object(id), self.body(id), self.body(target)) else { return };
        let kind = object.kind.clone();
        let Some(attack) = kind.arms.attack(form) else { return };
        let source = Source { attacker: id, owner: object.owner, form: Some(form) };
        let (from, at, before) = (body.position, aim.position, aim.previous);
        self.events.push(Event::Struck(id, form));
        let Some(projectile) = &attack.projectile else {
            if let Some(splash) = &attack.splash {
                self.hit_area(splash, at, at - from, source);
            }
            self.hit(target, &attack.effect, Fixed::ONE, source, false);
            return;
        };
        // Aim at where the target will be: either where it is heading to or straight on.
        let velocity = (at - before).scaled(1000, TURN_MS as i32);
        let mut place = at;
        if let Some(time) = time_to_meet(at - from, projectile.speed, velocity) {
            let knows_way = self.random.chance((Fixed::fraction(3, 4) - time * Fixed::fraction(1000, 1333)).max(Fixed::ZERO));
            let ahead = Vec2::new(velocity.x * time, velocity.z * time);
            place = match &self.body(target).unwrap().mover {
                Some(mover) if knows_way => mover.future(at, time),
                _ => at + ahead,
            };
        }
        let spread = projectile.spread * ((place - from).length() / 100);
        let miss = Vec2::new(self.random.normal() * spread, self.random.normal() * spread);
        let to = place + miss;
        let flight = (to - from).length() / projectile.speed;
        let hits = self.time + ((i64::from(flight.0) * 1_000_000) >> 16) as u64;
        let from_height = self.height(id) + projectile.launch_height;
        let to_height = self.ground.height(to).max(self.ground.water());
        self.shots.push(Shot { kind: kind.clone(), source, target, from, from_height, to, to_height, fired: self.time, hits });
    }

    /// Height of an object above zero.
    pub fn height(&self, id: Id) -> Fixed {
        let Some(place) = self.body(id).map(|b| b.position) else { return Fixed::ZERO };
        self.ground.height(place).max(self.ground.water()) + self.lifted(id)
    }

    /// Let everything land that reaches its goal in this turn.
    pub(crate) fn land_shots(&mut self) {
        let time = self.time;
        let (landing, flying) = std::mem::take(&mut self.shots).into_iter().partition(|s| s.hits <= time);
        self.shots = flying;
        for shot in landing {
            let attack = shot.attack();
            if let Some(splash) = &attack.splash {
                self.hit_area(splash, shot.to, shot.to - shot.from, shot.source);
            }
            let late = Fixed::fraction(((time - shot.hits) / 1000) as i32, TURN_MS as i32).min(Fixed::ONE);
            let mut struck = self.touches(shot.target, shot.to, late) && self.hit(shot.target, &attack.effect, Fixed::ONE, shot.source, false);
            if !struck {
                let friends = attack.projectile.as_ref().is_some_and(|p| p.hits_friends);
                for other in self.around(shot.to, STRAY_RADIUS, |o| friends || self.is_enemy(shot.source.owner, o.owner)) {
                    if self.touches(other, shot.to, late) && self.hit(other, &attack.effect, Fixed::ONE, shot.source, false) {
                        struck = true;
                        break;
                    }
                }
            }
            self.events.push(Event::Landed { from: shot.source.attacker, place: shot.to, struck });
        }
    }

    /// Whether a point is inside the footprint of an object; `late` goes back within the last turn.
    fn touches(&self, id: Id, point: Vec2, late: Fixed) -> bool {
        let (Some(body), Some(object)) = (self.body(id), self.object(id).filter(|o| o.inside.is_none())) else { return false };
        let back = body.previous - body.position;
        let away = point - body.position - Vec2::new(back.x * late, back.z * late);
        match object.kind.footprint {
            Some(Shape::Circle(radius)) => away.length() < radius,
            Some(Shape::Square(width, depth)) => {
                let away = away.rotated(-body.angle);
                Fixed(away.x.0.abs()) < width / 2 && Fixed(away.z.0.abs()) < depth / 2
            }
            None => false,
        }
    }

    /// Objects that reach into a circle, closest first.
    pub fn around(&self, place: Vec2, radius: Fixed, wanted: impl Fn(&crate::world::Object) -> bool) -> Vec<Id> {
        let mut found: Vec<(Fixed, Id)> = self.near(place, radius + Fixed::int(40), |o| o.kind.arms.resistance.is_some() && wanted(o)).into_iter().filter_map(|id| Some((self.away_from(id, place)?, id))).filter(|(d, _)| *d <= radius).collect();
        found.sort_unstable();
        found.into_iter().map(|(_, id)| id).collect()
    }

    /// Distance from the outline of an object to a point.
    pub(crate) fn away_from(&self, id: Id, place: Vec2) -> Option<Fixed> {
        self.body(id).map(|b| distance(b.outline, b.position, Outline::Round(Fixed::ZERO), place))
    }

    /// Damage to everybody around a place, less the farther they are away.
    pub(crate) fn hit_area(&mut self, splash: &Splash, place: Vec2, direction: Vec2, source: Source) {
        for id in self.around(place, splash.range, |o| splash.hits_friends || self.is_enemy(source.owner, o.owner)) {
            let (Some(apart), Some(at)) = (self.away_from(id, place), self.body(id).map(|b| b.position)) else { continue };
            let falloff = |d: Fixed, most: Fixed| Fixed::ONE - (d / most) * (d / most);
            let factor = if splash.linear {
                let way = if at == place { Vec2::ZERO } else { (at - place).with_length(apart) };
                let ahead = if direction == Vec2::ZERO { Vec2::ZERO } else { direction.with_length(Fixed::ONE) };
                let along = way.dot(ahead);
                let across = Fixed((way.x * ahead.z - way.z * ahead.x).0.abs());
                let width = splash.range / 5;
                if along >= Fixed::ZERO && across < width { falloff(along, splash.range) * falloff(across, width) } else { Fixed::ZERO }
            } else {
                falloff(apart, splash.range)
            };
            self.hit(id, &splash.effect, factor.max(Fixed::ZERO), source, false);
        }
    }

    /// Everything a hit does to somebody; false if it has no effect.
    pub(crate) fn hit(&mut self, target: Id, effect: &Effect, factor: Fixed, source: Source, lasting: bool) -> bool {
        let Some(object) = self.object(target).filter(|o| !o.invulnerable) else { return false };
        let kind = object.kind.clone();
        let none = crate::arms::Resistance::default();
        let is_site = object.foundation.is_some();
        let resistance = if is_site { &kind.arms.site_resistance } else { kind.arms.resistance.as_ref().unwrap_or(&none) };
        let factor = effect.bonuses.iter().filter(|(classes, _)| classes.is_empty() || classes.matches(&kind.classes)).fold(factor, |f, (_, bonus)| f * *bonus);
        let (mut damage, mut captured) = (Fixed::ZERO, Fixed::ZERO);
        let mut works = false;
        // Capturing depends on the health before the hit.
        if effect.capture > Fixed::ZERO && !object.fight.points.is_empty() && self.can_capture(source.owner, target) {
            let share = kind.health.as_ref().map_or(Fixed::ONE, |h| object.health / h.max);
            let amount = effect.capture * remaining(resistance.capture) / (Fixed::fraction(1, 10) + share * 9 / 10) * factor;
            captured = self.take_points(target, amount, source.owner);
            works = true;
        }
        let total = effect.damage.iter().zip(&resistance.damage).filter(|(d, _)| **d > Fixed::ZERO).fold(Fixed::ZERO, |sum, (d, r)| sum + *d * remaining(*r)) * factor;
        if effect.damage.iter().any(|d| *d > Fixed::ZERO) && kind.health.is_some() {
            damage = self.hurt(target, total, source);
            works = true;
        }
        if self.object(target).is_some_and(|o| o.kind.health.is_some()) {
            for status in &effect.statuses {
                let (chance, longer) = resistance.statuses.iter().find(|s| s.0 == status.name).map_or((Fixed::ZERO, Fixed::ONE), |s| (s.1, s.2));
                works = true;
                if chance > Fixed::ZERO && self.random.chance(chance) {
                    continue;
                }
                let duration = (u64::from(status.duration) * longer.0.max(0) as u64) >> 16;
                let interval = u64::from(status.interval.max(1));
                let burning = Burning { name: status.name, damage: status.damage, interval: interval * 1000, next: self.time, left: duration.div_ceil(interval) as u32 + 1, source };
                self.object_mut(target).unwrap().fight.burning.push(burning);
            }
        }
        if !works {
            return false;
        }
        if damage > Fixed::ZERO && !lasting && !is_site && let Some(health) = &kind.health {
            self.learn_from(source.attacker, Fixed::int(kind.experience.floor()).mul_div(damage, health.max));
        }
        if !lasting && self.object(target).is_some() {
            self.events.push(Event::Attacked { target, attacker: source.attacker, by: source.owner, damage, captured });
            self.was_attacked(target, source);
        }
        true
    }

    /// Let something happen to an object from outside, for triggers and tests.
    pub fn strike_with(&mut self, target: Id, effect: &Effect, source: Source) -> bool {
        self.hit(target, effect, Fixed::ONE, source, false)
    }

    /// Take away health; returns how much was really lost.
    pub(crate) fn hurt(&mut self, id: Id, amount: Fixed, source: Source) -> Fixed {
        let Some(object) = self.object_mut(id).filter(|o| o.health > Fixed::ZERO) else { return Fixed::ZERO };
        let lost = amount.min(object.health).max(Fixed::ZERO);
        object.health -= lost;
        if object.health == Fixed::ZERO {
            self.loot(id, source);
            self.die(id, Some(source));
        } else if lost > Fixed::ZERO {
            self.check_shelter(id);
        }
        lost
    }

    /// Add health; returns how much was really gained.
    pub(crate) fn mend(&mut self, id: Id, amount: Fixed) -> Fixed {
        let Some(object) = self.object_mut(id) else { return Fixed::ZERO };
        let Some(health) = &object.kind.health else { return Fixed::ZERO };
        let gained = amount.min(health.max - object.health).max(Fixed::ZERO);
        if object.health == Fixed::ZERO || object.foundation.is_some() {
            return Fixed::ZERO;
        }
        object.health += gained;
        gained
    }

    pub fn is_hurt(&self, id: Id) -> bool {
        self.object(id).is_some_and(|o| o.health > Fixed::ZERO && o.kind.health.as_ref().is_some_and(|h| o.health < h.max))
    }

    /// The killer takes what the victim was worth and what it carried.
    fn loot(&mut self, id: Id, source: Source) {
        let Some(victim) = self.object(id) else { return };
        let mut won = victim.kind.loot.map(|l| Fixed::int(l.floor()));
        let (carried, goods, loser, kind) = (victim.carrying, victim.trade.goods, victim.owner, victim.kind.clone());
        // There is nothing to get from a building that is not finished.
        if victim.foundation.is_some() {
            return;
        }
        let owner = self.object(source.attacker).map_or(source.owner, |o| o.owner);
        self.note(owner, Deed::Killed, &kind);
        self.note(loser, Deed::Lost, &kind);
        let Some(looter) = self.object(source.attacker).and_then(|o| o.kind.arms.looter) else { return };
        for i in 0..4 {
            won[i] = won[i] * looter.factor[i] + looter.extra[i];
        }
        if let Some((good, amount)) = carried {
            won[good.resource as usize] += amount;
        }
        if let Some((resource, gain)) = goods {
            won[resource as usize] += Fixed::int(gain.trader + gain.first + gain.second);
        }
        self.players[owner as usize].receive(&won);
        won.iter().for_each(|w| self.players[owner as usize].statistics.loot += *w);
    }

    /// Somebody died or a building fell.
    pub(crate) fn die(&mut self, id: Id, source: Option<Source>) {
        let Some(object) = self.object_mut(id) else { return };
        object.health = Fixed::ZERO;
        let (kind, owner, outside, site) = (object.kind.clone(), object.owner, object.inside.is_none(), object.foundation.is_some());
        let Some((place, angle)) = self.body(id).map(|b| (b.position, b.angle)) else { return };
        if outside {
            if let Some(splash) = kind.arms.on_death.as_ref().filter(|_| !site) {
                self.hit_area(splash, place, Vec2::ZERO, Source { attacker: id, owner, form: None });
            }
            self.events.push(Event::Died { id, kind: kind.clone(), owner, place, angle, by: source.map(|s| s.owner), site });
        }
        // The body of a hunted animal is a resource. It stays the same object, so that hunters know what to gather.
        if outside && kind.supply.as_ref().is_some_and(|s| s.kill_first) {
            self.transform(id, &format!("resource|{}", kind.name));
        } else {
            self.remove(id);
        }
    }

    // Capturing

    /// Move capture points of enemies to a player; returns how many.
    pub(crate) fn take_points(&mut self, id: Id, amount: Fixed, player: u8) -> Fixed {
        let Some(object) = self.object(id) else { return Fixed::ZERO };
        let Some(most) = object.kind.capture.as_ref().map(|c| c.points) else { return Fixed::ZERO };
        let mut points = object.fight.points.clone();
        let enemies: Vec<usize> = (0..points.len()).filter(|p| self.is_enemy(player, *p as u8)).collect();
        let mut left = amount;
        loop {
            // Everybody who still has some loses the same.
            let holders = enemies.iter().filter(|p| points[**p] > Fixed::ZERO).count() as i32;
            if holders == 0 || left < Fixed::fraction(1, 1000) {
                break;
            }
            let share = (left / holders).max(Fixed(1));
            for &p in &enemies {
                let lost = share.min(points[p]).min(left);
                points[p] -= lost;
                left -= lost;
            }
        }
        let sum = points.iter().fold(Fixed::ZERO, |s, p| s + *p);
        let taken = most - sum;
        points[player as usize] += taken;
        self.object_mut(id).unwrap().fight.points = points;
        self.check_owner(id);
        taken
    }

    /// Whoever has the most points gets the building once its owner has none left.
    pub(crate) fn check_owner(&mut self, id: Id) {
        let Some(object) = self.object(id) else { return };
        if object.fight.points.is_empty() || object.fight.points[object.owner as usize] > Fixed::ZERO {
            return;
        }
        let mut best = 0;
        for (p, points) in object.fight.points.iter().enumerate() {
            if *points > object.fight.points[best] {
                best = p;
            }
        }
        let (old, kind) = (object.owner, object.kind.clone());
        self.note(old, Deed::Lost, &kind);
        self.note(best as u8, Deed::Captured, &kind);
        self.set_owner(id, best as u8);
        self.events.push(Event::Captured { id, kind, from: old, to: best as u8 });
    }

    // Experience

    /// Experience for a unit; with enough of it, it becomes a better one.
    pub(crate) fn learn_from(&mut self, id: Id, amount: Fixed) {
        let Some(object) = self.object_mut(id) else { return };
        if object.kind.arms.promotion.is_none() {
            return;
        }
        object.fight.experience += amount;
        let (mut left, owner, start) = (object.fight.experience, object.owner, object.kind.clone());
        let mut kind = start.clone();
        while let Some(promotion) = &kind.arms.promotion && left >= promotion.experience {
            left -= promotion.experience;
            let Ok(next) = self.kinds.of(&promotion.kind, owner, &[]) else { break };
            kind = next;
        }
        if kind.name != start.name {
            self.object_mut(id).unwrap().fight.experience = left;
            self.transform(id, &kind.name);
            self.events.push(Event::Promoted(id));
        }
    }

    /// What a unit becomes at once because its next rank needs no experience.
    pub(crate) fn promoted(&mut self, kind: Arc<Kind>, owner: u8) -> Arc<Kind> {
        let mut kind = kind;
        while let Some(promotion) = &kind.arms.promotion && promotion.experience <= Fixed::ZERO {
            let Ok(next) = self.kinds.of(&promotion.kind, owner, &[]) else { break };
            kind = next;
        }
        kind
    }

    // What happens all the time

    /// Fire, poison and arrows.
    pub(crate) fn suffer(&mut self, id: Id) {
        let mut burning = match self.object_mut(id) {
            Some(object) if !object.fight.burning.is_empty() => std::mem::take(&mut object.fight.burning),
            _ => return,
        };
        for fire in &mut burning {
            while fire.left > 0 && fire.next <= self.time {
                fire.next += fire.interval;
                fire.left -= 1;
                let effect = Effect { damage: fire.damage, ..Effect::default() };
                self.hit(id, &effect, Fixed::ONE, fire.source, true);
            }
        }
        burning.retain(|f| f.left > 0);
        if let Some(object) = self.object_mut(id) {
            burning.append(&mut object.fight.burning);
            object.fight.burning = burning;
        }
    }

    /// Recovery and everything else that is counted per second.
    pub(crate) fn every_second(&mut self, id: Id) {
        let Some(object) = self.object(id) else { return };
        if object.foundation.is_some() {
            return;
        }
        let (kind, owner) = (object.kind.clone(), object.owner);
        if let Some(health) = &kind.health && (health.regeneration != Fixed::ZERO || health.idle_regeneration != Fixed::ZERO) {
            let idle = object.orders.list.is_empty() && kind.arms.behaviour.is_some();
            let change = health.regeneration + if idle { health.idle_regeneration } else { Fixed::ZERO };
            if change > Fixed::ZERO {
                self.mend(id, change);
            } else if change < Fixed::ZERO {
                self.hurt(id, -change, Source { attacker: 0, owner: GAIA, form: None });
            }
        }
        let Some(object) = self.object(id) else { return };
        if let Some(garrison) = &kind.garrison && garrison.heal > Fixed::ZERO {
            for guest in object.garrison.clone() {
                if self.object(guest).is_some_and(|g| g.kind.health.as_ref().is_some_and(|h| !h.unhealable)) {
                    self.mend(guest, garrison.heal);
                }
            }
        }
        if let Some(promotion) = &kind.arms.promotion && promotion.trickle > Fixed::ZERO {
            self.learn_from(id, promotion.trickle);
        }
        if let Some(capture) = &kind.capture {
            self.decay(id);
            let Some(object) = self.object(id).filter(|o| o.owner == owner) else { return };
            let guests = object.garrison.iter().filter_map(|g| self.object(*g)?.kind.arms.attack(Form::Capture)).fold(Fixed::ZERO, |sum, a| sum + a.effect.capture);
            let recovery = capture.regeneration + guests * capture.garrison_regeneration;
            if recovery > Fixed::ZERO && object.fight.points[owner as usize] < capture.points {
                self.take_points(id, recovery, owner);
            } else if recovery < Fixed::ZERO {
                self.take_points(id, -recovery, GAIA);
            }
        }
    }

    pub fn arrows(&self, id: Id) -> i32 {
        let Some(object) = self.object(id) else { return 0 };
        let Some(arrows) = &object.kind.arms.arrows else { return 0 };
        let soldiers = object.garrison.iter().filter(|g| self.object(**g).is_some_and(|o| arrows.soldiers.matches(&o.kind.classes))).count() as i32;
        let count = arrows.default + (arrows.per_soldier * soldiers).round();
        arrows.most.map_or(count, |most| count.min(most))
    }

    /// Buildings and ships shoot at everybody who comes close.
    pub(crate) fn shoot(&mut self, id: Id) {
        let Some(object) = self.object(id) else { return };
        if object.kind.arms.arrows.is_none() || object.foundation.is_some() || object.inside.is_some() {
            return;
        }
        let Some(attack) = object.kind.arms.attack(Form::Ranged) else { return };
        let (owner, prepare, repeat, next) = (object.owner, u64::from(attack.prepare) * 1000, u64::from(attack.repeat) * 1000, object.fight.volley.next);
        if next > self.time {
            return;
        }
        let targets = self.arrow_targets(id);
        let (time, most) = (self.time, self.arrows(id));
        // What a ship attacks takes the place of everything the player chose before.
        let attacked = self.shelled(id).filter(|t| targets.contains(t) && self.object(*t).is_some_and(|o| o.is_threat()));
        let volley = &mut self.object_mut(id).unwrap().fight.volley;
        if targets.is_empty() {
            volley.next = 0;
            return;
        }
        if next == 0 {
            volley.next = time + prepare;
            return;
        }
        if let Some(target) = attacked {
            volley.focus = vec![target];
        }
        while let volley = &mut self.object_mut(id).unwrap().fight.volley && volley.next <= time {
            volley.next += (repeat / u64::from(ROUNDS)).max(1);
            if volley.round >= ROUNDS {
                volley.round = 0;
            }
            if volley.round == 0 {
                volley.left = most;
            }
            // A fifth of all arrows in every round until they are used up.
            let mut now = if volley.round == ROUNDS - 1 { volley.left } else { ((most + ROUNDS as i32 / 4 - 1) / (ROUNDS as i32 / 4)).min(volley.left) };
            volley.round += 1;
            // Only at those the player has chosen for as long as one of them can be hit.
            let mut focus = std::mem::take(&mut volley.focus);
            let list = if focus.is_empty() { &targets } else { &focus };
            let mut out_of_reach = 0;
            while now > 0 && let Some(&target) = list.get(out_of_reach) {
                if self.is_hidden(owner, target) || !self.can_attack(id, target, Some(Form::Ranged)) || !self.attack_reaches(id, target, Form::Ranged) {
                    out_of_reach += 1;
                    continue;
                }
                self.strike(id, target, Form::Ranged);
                now -= 1;
                self.object_mut(id).unwrap().fight.volley.left -= 1;
            }
            focus.drain(..out_of_reach.min(focus.len()));
            self.object_mut(id).unwrap().fight.volley.focus = focus;
        }
    }

    /// What a ship is attacking right now.
    fn shelled(&self, id: Id) -> Option<Id> {
        self.current_target(id).filter(|_| matches!(self.object(id).unwrap().orders.stage, Stage::Striking { .. }))
    }

    /// Everything in range, the best first. What the player has seen and remembers is shot at as well.
    pub(crate) fn arrow_targets(&self, id: Id) -> Vec<Id> {
        let object = self.object(id).unwrap();
        let (Some(attack), Some(place)) = (object.kind.arms.attack(Form::Ranged), self.place_in_world(id)) else { return Vec::new() };
        let raised = Fixed((i64::from(attack.max.0) * i64::from(attack.max.0) + 2 * i64::from(attack.origin.0.max(0)) * i64::from(attack.max.0)).isqrt() as i32);
        let radius = raised + Fixed::int(40);
        let (owner, shelled) = (object.owner, self.shelled(id));
        if shelled.is_none() && !self.enemies_around(owner, place, radius) {
            return Vec::new();
        }
        let possible = |o: &crate::world::Object| self.is_enemy(owner, o.owner) && (o.is_threat() || Some(o.id) == shelled) && o.kind.arms.resistance.is_some();
        let mut found: Vec<(usize, usize, Id)> = self.near(place, radius, possible).into_iter().enumerate().filter(|(_, t)| self.can_attack(id, *t, None) && self.attack_reaches(id, *t, Form::Ranged)).map(|(nth, t)| (self.preference(id, t).unwrap_or(NO_PREFERENCE), nth, t)).collect();
        found.sort_unstable();
        found.into_iter().map(|(_, _, t)| t).collect()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn resistance_takes_a_tenth_per_point() {
        for (points, share) in [(0.0, 1.0), (1.0, 0.9), (5.0, 0.59049), (2.5, 0.768_433), (50.0, 0.005_153_8), (-1.0, 1.111_111)] {
            let value = remaining(Fixed((points * 65536.0) as i32)).to_f32();
            assert!((value - share).abs() < 0.0001, "{points}: {value}");
        }
    }

    #[test]
    fn arrows_meet_moving_targets() {
        let v = |x: i32, z: i32| Vec2::new(Fixed::int(x), Fixed::int(z));
        assert_eq!(time_to_meet(v(100, 0), Fixed::int(50), Vec2::ZERO), Some(Fixed::int(2)));
        // Running away with half the speed doubles the time.
        assert_eq!(time_to_meet(v(100, 0), Fixed::int(50), v(25, 0)), Some(Fixed::int(4)));
        assert_eq!(time_to_meet(v(100, 0), Fixed::int(10), v(25, 0)), None);
    }
}
